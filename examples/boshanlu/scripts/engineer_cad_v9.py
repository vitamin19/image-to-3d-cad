import json
import math
from pathlib import Path
import numpy as np
import trimesh
import manifold3d

HERE = Path(__file__).resolve().parent
V8_DIR = HERE.parent / "v8_hunyuan"


def to_manifold(m: trimesh.Trimesh) -> manifold3d.Manifold:
    if m.volume < 0:
        m = m.copy()
        m.invert()
    return manifold3d.Manifold(
        mesh=manifold3d.Mesh(
            vert_properties=np.asarray(m.vertices, dtype=np.float32),
            tri_verts=np.asarray(m.faces, dtype=np.uint32),
        )
    )


def from_manifold(man: manifold3d.Manifold) -> trimesh.Trimesh:
    om = man.to_mesh()
    m = trimesh.Trimesh(vertices=om.vert_properties[:, :3], faces=om.tri_verts, process=True)
    m.update_faces(m.nondegenerate_faces())
    m.remove_unreferenced_vertices()
    return m


def make_annulus(r_in: float, r_out: float, z0: float, z1: float, sections: int = 64) -> trimesh.Trimesh:
    outer = trimesh.creation.cylinder(radius=r_out, height=z1 - z0, sections=sections)
    outer.apply_translation([0, 0, (z0 + z1) / 2.0])
    inner = trimesh.creation.cylinder(radius=r_in, height=(z1 - z0) + 2.0, sections=sections)
    inner.apply_translation([0, 0, (z0 + z1) / 2.0])
    return from_manifold(to_manifold(outer) - to_manifold(inner))


def make_local_radial_trimmer(cx: float, cy: float, r_trim: float, z0: float, z1: float, width: float = 14.0) -> trimesh.Trimesh:
    """Create a box positioned radially outside r_trim along the direction of (cx, cy)."""
    angle = math.atan2(cy, cx)
    depth = 16.0
    box = trimesh.creation.box(extents=[depth, width, z1 - z0])
    box.apply_translation([r_trim + depth / 2.0, 0.0, (z0 + z1) / 2.0])
    box.apply_transform(trimesh.transformations.rotation_matrix(angle, [0, 0, 1]))
    return box


def check_mesh_qa(mesh: trimesh.Trimesh, name: str, expect_min_z_zero: bool = False) -> dict:
    areas = mesh.area_faces
    degenerate = int(np.sum(areas < 1e-11))
    splits = mesh.split(only_watertight=False)
    bbox = mesh.bounds
    extents = mesh.extents

    face_z = mesh.triangles_center[:, 2]
    nz = mesh.face_normals[:, 2]
    non_bed = face_z > (bbox[0][2] + 0.5)
    overhang_mask = non_bed & (nz < -0.7071)
    overhang_pct = float(np.sum(areas[overhang_mask]) / max(np.sum(areas), 1e-9) * 100.0)

    return {
        "name": name,
        "faces": int(len(mesh.faces)),
        "is_watertight": bool(mesh.is_watertight),
        "is_winding_consistent": bool(mesh.is_winding_consistent),
        "volume_mm3": round(float(mesh.volume), 2),
        "body_count": int(len(splits)),
        "degenerate_faces": degenerate,
        "bbox_min_mm": [round(float(v), 3) for v in bbox[0]],
        "bbox_max_mm": [round(float(v), 3) for v in bbox[1]],
        "extents_mm": [round(float(v), 3) for v in extents],
        "overhang_gt45_area_pct": round(overhang_pct, 2),
        "pass": bool(
            mesh.is_watertight
            and mesh.is_winding_consistent
            and mesh.volume > 0
            and len(splits) == 1
            and degenerate == 0
            and (not expect_min_z_zero or abs(bbox[0][2]) < 0.05)
        ),
    }


def main():
    print("Loading 1.43M-face main component...")
    m_raw = trimesh.load(str(V8_DIR / "oriented_297mm.stl"))
    splits = sorted(m_raw.split(only_watertight=False), key=lambda x: len(x.faces), reverse=True)
    main_comp = splits[0]
    man = to_manifold(main_comp)

    # 1. Remove stray callout leader sticks via outer annular cutters
    man = man - to_manifold(make_annulus(68.5, 110.0, 150.0, 193.0))
    man = man - to_manifold(make_annulus(44.0, 110.0, 26.0, 68.0))

    # 1b. Trim the 3 tiny remaining right-side stubs flush to the bowl/tray surface
    man = man - to_manifold(make_local_radial_trimmer(63.5, -25.7, r_trim=64.6, z0=170.0, z1=178.5, width=14.0))
    man = man - to_manifold(make_local_radial_trimmer(47.2, -49.5, r_trim=66.1, z0=185.5, z1=193.5, width=14.0))
    man = man - to_manifold(make_local_radial_trimmer(48.9, 63.6, r_trim=74.5, z0=22.5, z1=27.0, width=16.0))

    # Flatten bottom strictly at Z=0.0
    bot_cut = trimesh.creation.box(extents=[220.0, 220.0, 20.0])
    bot_cut.apply_translation([0, 0, -10.0])
    man = man - to_manifold(bot_cut)

    # 2. Split at Z_split = 194.0 mm
    z_split = 194.0
    lower_box = trimesh.creation.box(extents=[220.0, 220.0, z_split + 2.0])
    lower_box.apply_translation([0, 0, (z_split - 2.0) / 2.0])
    upper_box = trimesh.creation.box(extents=[220.0, 220.0, 120.0])
    upper_box.apply_translation([0, 0, z_split + 60.0])

    man_p1 = man ^ to_manifold(lower_box)
    man_p2 = man ^ to_manifold(upper_box)

    # 3. Hollow Part 1 Bowl Ash Cavity & add Male Stepped Lip (Z=194..199.5mm, R=57..60.5mm)
    c_top = trimesh.creation.cylinder(radius=57.0, height=26.0, sections=64)
    c_top.apply_translation([0, 0, 182.0])
    c_bot = trimesh.creation.cone(radius=57.0, height=26.0, sections=64)
    c_bot.apply_transform(trimesh.transformations.rotation_matrix(np.pi, [1, 0, 0]))
    c_bot.apply_translation([0, 0, 169.0])
    man_p1 = man_p1 - to_manifold(c_top) - to_manifold(c_bot)

    male_lip = make_annulus(57.0, 60.5, 189.0, 199.5, sections=64)
    man_p1 = man_p1 + to_manifold(male_lip)

    # 6 radial air-intake holes at Z=167mm (Dia 3.4mm)
    for i in range(6):
        cyl = trimesh.creation.cylinder(radius=1.7, height=40.0, sections=20)
        cyl.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2.0, [0, 1, 0]))
        cyl.apply_translation([56.0, 0.0, 167.0])
        cyl.apply_transform(trimesh.transformations.rotation_matrix(math.radians(i * 60.0), [0, 0, 1]))
        man_p1 = man_p1 - to_manifold(cyl)

    # 4. Hollow Part 2 Mountain Lid & Female Stepped Lip (0.35mm radial clearance -> R=60.85mm)
    lid_skirt_cut = trimesh.creation.cylinder(radius=60.85, height=8.0, sections=64)
    lid_skirt_cut.apply_translation([0, 0, 196.0])
    lid_dome_cut = trimesh.creation.cone(radius=55.0, height=68.0, sections=64)
    lid_dome_cut.apply_translation([0, 0, 199.5])
    man_p2 = man_p2 - to_manifold(lid_skirt_cut) - to_manifold(lid_dome_cut)

    # 12 concealed smoke vent holes (Dia 3.2mm)
    for i in range(6):
        cyl = trimesh.creation.cylinder(radius=1.6, height=48.0, sections=20)
        cyl.apply_transform(trimesh.transformations.rotation_matrix(math.radians(60.0), [0, 1, 0]))
        cyl.apply_translation([42.0, 0.0, 222.0])
        cyl.apply_transform(trimesh.transformations.rotation_matrix(math.radians(i * 60.0 + 30.0), [0, 0, 1]))
        man_p2 = man_p2 - to_manifold(cyl)
    for i in range(6):
        cyl = trimesh.creation.cylinder(radius=1.6, height=42.0, sections=20)
        cyl.apply_transform(trimesh.transformations.rotation_matrix(math.radians(55.0), [0, 1, 0]))
        cyl.apply_translation([24.0, 0.0, 252.0])
        cyl.apply_transform(trimesh.transformations.rotation_matrix(math.radians(i * 60.0), [0, 0, 1]))
        man_p2 = man_p2 - to_manifold(cyl)

    m1 = from_manifold(man_p1)
    m1 = sorted(m1.split(only_watertight=False), key=lambda x: len(x.faces), reverse=True)[0]
    m2 = from_manifold(man_p2)
    m2 = sorted(m2.split(only_watertight=False), key=lambda x: len(x.faces), reverse=True)[0]

    m1.export(str(HERE / "part1_base_bowl_v9.stl"))
    m2.export(str(HERE / "part2_mountain_lid_v9.stl"))

    qa1 = check_mesh_qa(m1, "part1_base_bowl_v9", expect_min_z_zero=True)
    qa2 = check_mesh_qa(m2, "part2_mountain_lid_v9", expect_min_z_zero=False)
    inter_vol = float((to_manifold(m1) ^ to_manifold(m2)).volume())

    trimesh.Scene({"part1_base_bowl_v9": m1, "part2_mountain_lid_v9": m2}).export(str(HERE / "boshanlu_v9.3mf"))

    qa_report = {
        "overall_pass": bool(qa1["pass"] and qa2["pass"] and inter_vol < 1e-2),
        "assembly": {
            "intersection_volume_mm3": round(inter_vol, 5),
            "lip_clearance_radial_mm": 0.35,
            "z_split_mm": z_split,
        },
        "parts": [qa1, qa2],
    }
    (HERE / "qa.json").write_text(json.dumps(qa_report, indent=2), encoding="utf-8")
    print(json.dumps(qa_report, indent=2))


if __name__ == "__main__":
    main()
