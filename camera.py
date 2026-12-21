"""Overhead image test. Feed only RGB and camera calibration to the detector."""

import numpy as np
import mujoco as mj
from sim import start, run
from validate import CODE, scenes, save


def detect(pixels):
    h, w, _ = pixels.shape
    red, green, blue = pixels.astype(float).transpose(2, 0, 1)
    mask = (red > 55) & (red > 1.8 * green) & (red > 1.8 * blue)
    y, x = np.nonzero(mask)
    if len(x) < 12:
        return None
    scale = 400 / h
    xy = np.array(
        [180 + (x.mean() + 0.5 - w / 2) * scale, (h / 2 - y.mean() - 0.5) * scale]
    )
    return xy, pixels[mask].mean(axis=0) / 255


def camera_test():
    rows = []
    options = mj.MjvOption()
    options.geomgroup[3] = 0
    options.sitegroup[3] = 0
    cases = list(scenes())
    for size in (15, 18, 22):
        model, _ = start(size, 0.218, 0)
        with mj.Renderer(model, 320, 320) as rr:
            for i, s, r, p in cases:
                if s != size:
                    continue
                _, d = start(size, r, p)
                row = dict(i=i, size=size, r=r, p=p)
                for label, rgb in [("red", [1, 0.02, 0.02]), ("blue", [0.02, 0.12, 1])]:
                    model.geom("sphere").rgba[:3] = rgb
                    rr.update_scene(d, camera="overhead", scene_option=options)
                    image = rr.render()
                    result = detect(image)
                    # Missed detections have no colour drive and a neutral aim.
                    observed = (
                        ([0.0, 0.0], [0.0, 0.0, 0.0]) if result is None else result
                    )
                    a = run(size, r, p, code=CODE, observation=observed, record=False)
                    row[label + "_seen"] = int(result is not None)
                    if label == "red":
                        row["error_mm"] = (
                            round(
                                float(np.linalg.norm(observed[0] - 1000 * d.qpos[6:8])),
                                3,
                            )
                            if result is not None
                            else ""
                        )
                        row["red_lift"] = int(a["success"])
                    else:
                        row["blue_quiet"] = int(not a["engaged"])
                rows.append(row)
    save(sorted(rows, key=lambda a: a["i"]), "camera.csv")
    print(
        {
            k: sum(r[k] for r in rows)
            for k in ("red_seen", "red_lift", "blue_seen", "blue_quiet")
        }
    )


if __name__ == "__main__":
    camera_test()
