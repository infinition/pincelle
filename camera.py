"""Overhead image test. Feed only RGB and camera calibration to the detector."""

import base64
import json
import sys

import mujoco as mj
import numpy as np

from sim import SIZES, run, start


def detect(pixels, normalized=True):
    h, w, _ = pixels.shape
    red, green, blue = pixels.astype(float).transpose(2, 0, 1)
    mask = (red > 55) & (red > 1.8 * green) & (red > 1.8 * blue)
    if normalized:
        mask |= (blue > 55) & (blue > 1.8 * green) & (blue > 1.8 * red)
    y, x = np.nonzero(mask)
    if len(x) < 12:
        return None
    scale = 400 / h
    xy = [180 + (x.mean() + 0.5 - w / 2) * scale, (h / 2 - y.mean() - 0.5) * scale]
    rgb = pixels[mask].mean(axis=0) / 255
    if normalized:
        rgb /= rgb.max()
    return xy, rgb.tolist()


def image(rr, model, d, label, hide_arm=False):
    options = mj.MjvOption()
    options.geomgroup[3] = 0
    options.geomgroup[2] = int(not hide_arm)
    options.sitegroup[3] = 0
    model.geom("sphere").rgba[:3] = {"red": [1, 0.02, 0.02], "blue": [0.02, 0.12, 1]}[
        label
    ]
    rr.update_scene(d, camera="overhead", scene_option=options)
    return rr.render()


EMPTY = ([0.0, 0.0], [0.0, 0.0, 0.0])


def capture(size, r, p, color, normalized):
    model, d = start(size, r, p)
    with mj.Renderer(model, 320, 320) as rr:
        pixels = image(rr, model, d, color)
        rgba = np.dstack((pixels, np.full(pixels.shape[:2], 255, dtype=np.uint8)))
        return detect(pixels, normalized) or EMPTY, base64.b64encode(
            rgba.tobytes()
        ).decode("ascii")


def camera_test():
    from validate import CODE, SEED, save, scenes

    for seed, normalized, name in [
        (SEED, False, "camera.csv"),
        (937244, True, "camera_holdout.csv"),
    ]:
        rows = []
        cases = list(scenes(seed))
        for size in SIZES:
            model, _ = start(size, 0.218, 0)
            with mj.Renderer(model, 320, 320) as rr:
                for i, s, r, p in cases:
                    if s != size:
                        continue
                    _, d = start(size, r, p)
                    row = {"i": i, "size": size, "r": r, "p": p}
                    for label in ("red", "blue"):
                        pixels = image(rr, model, d, label)
                        result = detect(pixels, normalized)
                        a = run(
                            size,
                            r,
                            p,
                            code=CODE,
                            observation=result or EMPTY,
                            record=False,
                        )
                        row[label + "_seen"] = int(result is not None)
                        if label == "red":
                            row["error_mm"] = (
                                round(
                                    float(
                                        np.linalg.norm(result[0] - 1000 * d.qpos[6:8])
                                    ),
                                    3,
                                )
                                if result
                                else ""
                            )
                            row["red_lift"] = int(a["success"])
                            if normalized:
                                raw = detect(pixels, False)
                                row["raw_lift"] = int(
                                    run(
                                        size,
                                        r,
                                        p,
                                        code=CODE,
                                        observation=raw or EMPTY,
                                        record=False,
                                    )["success"]
                                )
                                row["ideal_lift"] = int(
                                    run(size, r, p, code=CODE, record=False)["success"]
                                )
                        else:
                            row["blue_quiet"] = int(not a["engaged"])
                    rows.append(row)
        save(sorted(rows, key=lambda a: a["i"]), name)
        print(
            name,
            {
                k: sum(r[k] for r in rows)
                for k in rows[0]
                if "_" in k and k != "error_mm"
            },
        )


def occlusion_control():
    """Only alter the camera. The arm is still present in the physics world."""
    from validate import CODE, save, scenes

    rows = []
    for size in SIZES:
        m, _ = start(size, 0.218, 0)
        with mj.Renderer(m, 320, 320) as rr:
            for i, s, r, p in scenes(937244):
                if s != size:
                    continue
                _, d = start(size, r, p)
                result = detect(image(rr, m, d, "red", hide_arm=True))
                a = run(
                    size, r, p, code=CODE, observation=result or EMPTY, record=False
                )
                rows.append(
                    {
                        "i": i,
                        "size": size,
                        "r": r,
                        "p": p,
                        "visible": int(result is not None),
                        "lift": int(a["success"]),
                    }
                )
    save(sorted(rows, key=lambda a: a["i"]), "occlusion.csv")
    print(sum(r["lift"] for r in rows))


if __name__ == "__main__":
    if "--capture" in sys.argv:
        print(json.dumps(capture(*json.load(sys.stdin))))
    elif "--occlusion" in sys.argv:
        occlusion_control()
    else:
        camera_test()
