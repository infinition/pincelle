"""Rebuild the concave clearance of the SO-101 jaws without modifying the source STL."""

import xml.etree.ElementTree as ET
from functools import lru_cache

import numpy as np
from scipy.spatial import ConvexHull

from sim import MODEL, world


@lru_cache(maxsize=1)
def split_robot():
    xml = ET.parse(MODEL / "so101_new_calib.xml")
    base = world()
    # Split each jaw in its local frame. Keep the visual meshes and inertias.
    # A single convex hull joins the tip directly to the motor housing.
    for body, axis, split in [
        ("gripper", 2, -0.042),
        ("moving_jaw_so101_v1", 1, -0.03),
    ]:
        node = xml.find(f'.//body[@name="{body}"]')
        geom = next(
            g
            for g in node.findall("geom")
            if g.get("class") == "collision" and "sts3215" not in g.get("mesh")
        )
        mesh = base.mesh(geom.get("mesh"))
        index = next(
            i
            for i in np.where(base.geom_group == 3)[0]
            if base.geom_dataid[i] == mesh.id
        )
        start = base.mesh_vertadr[mesh.id]
        vertices = base.mesh_vert[start : start + base.mesh_vertnum[mesh.id]]
        import mujoco as mj

        rotation = np.empty(9)
        mj.mju_quat2Mat(rotation, base.geom_quat[index])
        points = vertices @ rotation.reshape((3, 3)).T + base.geom_pos[index]
        node.remove(geom)
        for label, region in [
            ("tip", points[:, axis] < split),
            ("housing", points[:, axis] >= split),
        ]:
            v = points[region]
            hull = v[ConvexHull(v).vertices]
            name = body + "_" + label
            ET.SubElement(
                xml.find("asset"),
                "mesh",
                name=name,
                vertex=" ".join(f"{x:.8f}" for x in hull.flat),
            )
            ET.SubElement(
                node,
                "geom",
                {"name": name, "class": "collision", "type": "mesh", "mesh": name},
            )
    root = xml.getroot()
    root.find("compiler").set("meshdir", str(MODEL / "assets"))
    return ET.tostring(root, encoding="unicode")
