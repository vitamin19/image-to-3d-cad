"""Generic CLI pipeline: AI-generated .glb/.obj/.stl mesh -> watertight 2-part CAD assembly."""

import argparse
import json
import math
from pathlib import Path
import numpy as np
import trimesh
import manifold3d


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


def load_main_mesh(path: Path, target_height_mm: float, y_up_input: bool) -> trimesh.Trimesh:
    loaded = trimesh.load(str(path), force="mesh")
    if isinstance(loaded, trimesh.Scene):
        loaded = trimesh.util.concatenate(list(loaded.geometry.values()))

    mesh = loaded.copy()
    if y_up_input:
        mesh.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2.0, [1, 0, 0]))

    bounds = mesh.bounds
    cx = (bounds[0][0] + bounds[1][0]) / 2.0
    cy = (bounds[0][1] + bounds[1][1]) / 2.0
    mesh.apply_translation([-cx, -cy, -bounds[0][2]])

    current_h = mesh.bounds[1][2] - mesh.bounds[0][2]
    if current_h <= 0:
        raise ValueError("Input mesh has zero height.")
    mesh.apply_scale(target_height_mm / current_h)
    mesh.merge_vertices()

    splits = sorted(mesh.split(only_watertight=False), key=lambda x: len(x.faces), reverse=True)
    return splits[0]


def main():
    parser = argparse.ArgumentParser(description="Convert AI-generated mesh to 2-part watertight CAD assembly.")
    parser.add_argument("--input", required=True, help="Path to input .glb/.obj/.stl mesh")
    parser.add_argument("--output-dir", default=".", help="Directory for exported .stl, .3mf, and qa.json")
    parser.add_argument("--config", default=None, help="Optional JSON template config path (see templates/)")
    parser.add_argument("--name", default=None, help="Base name for output files")
    parser.add_argument("--height-mm", type=float, default=None, help="Target total height in mm")
    parser.add_argument("--z-split-mm", type=float, default=None, help="Split plane Z height in mm")
    parser.add_argument("--y-up", action="store_true", help="Rotate input +90 deg around X (glTF Y-up -> Z-up)")
    parser.add_argument("--lip-r-in", type=float, default=None, help="Male stepped lip inner radius (0 disables lip)")
    parser.add_argument("--lip-r-out", type=float, default=None, help="Male stepped lip outer radius")
    parser.add_argument("--lip-height-mm", type=float, default=None, help="Stepped lip engagement height in mm")
    parser.add_argument("--clearance-mm", type=float, default=None, help="Radial clearance for stepped lip in mm")
    args = parser.parse_args()

    cfg = {}
    if args.config:
        cfg = json.loads(Path(args.config).read_text(encoding="utf-8"))

    name = args.name or cfg.get("name", "model")
    height_mm = args.height_mm if args.height_mm is not None else float(cfg.get("height_mm", 200.0))
    z_split_mm = args.z_split_mm if args.z_split_mm is not None else float(cfg.get("z_split_mm", 120.0))
    y_up = args.y_up or bool(cfg.get("y_up", False))
    lip_r_in = args.lip_r_in if args.lip_r_in is not None else float(cfg.get("lip_r_in_mm", 0.0))
    lip_r_out = args.lip_r_out if args.lip_r_out is not None else float(cfg.get("lip_r_out_mm", 0.0))
    lip_height_mm = args.lip_height_mm if args.lip_height_mm is not None else float(cfg.get("lip_height_mm", 5.0))
    clearance_mm = args.clearance_mm if args.clearance_mm is not None else float(cfg.get("clearance_radial_mm", 0.35))

    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    main_comp = load_main_mesh(Path(args.input), height_mm, y_up_input=y_up)
    man = to_manifold(main_comp)

    xy_span = max(float(main_comp.extents[0]), float(main_comp.extents[1])) * 1.5 + 20.0
    bot_cut = trimesh.creation.box(extents=[xy_span, xy_span, 20.0])
    bot_cut.apply_translation([0, 0, -10.0])
    man = man - to_manifold(bot_cut)

    lower_box = trimesh.creation.box(extents=[xy_span, xy_span, z_split_mm + 2.0])
    lower_box.apply_translation([0, 0, (z_split_mm - 2.0) / 2.0])
    upper_box = trimesh.creation.box(extents=[xy_span, xy_span, height_mm + 20.0])
    upper_box.apply_translation([0, 0, z_split_mm + (height_mm + 20.0) / 2.0])

    man_p1 = man ^ to_manifold(lower_box)
    man_p2 = man ^ to_manifold(upper_box)

    # Optional cylindrical cavities defined in template config
    for cav in cfg.get("cavities", []):
        c_h = float(cav["z1_mm"]) - float(cav["z0_mm"])
        if c_h <= 0 or float(cav["radius_mm"]) <= 0:
            continue
        cyl = trimesh.creation.cylinder(radius=float(cav["radius_mm"]), height=c_h, sections=64)
        cyl.apply_translation([0, 0, (float(cav["z0_mm"]) + float(cav["z1_mm"])) / 2.0])
        target = cav.get("part", "part1")
        if target == "part1":
            man_p1 = man_p1 - to_manifold(cyl)
        elif target == "part2":
            man_p2 = man_p2 - to_manifold(cyl)

    # Optional stepped lip
    if lip_r_out > lip_r_in > 0:
        male_lip = make_annulus(lip_r_in, lip_r_out, z_split_mm - 4.0, z_split_mm + lip_height_mm)
        man_p1 = man_p1 + to_manifold(male_lip)

        female_cut = trimesh.creation.cylinder(
            radius=lip_r_out + clearance_mm,
            height=lip_height_mm + 2.5,
            sections=64,
        )
        female_cut.apply_translation([0, 0, z_split_mm + (lip_height_mm + 0.5) / 2.0 - 1.0])
        man_p2 = man_p2 - to_manifold(female_cut)

    # Optional radial holes
    for hole in cfg.get("radial_holes", []):
        count = int(hole.get("count", 6))
        r_hole = float(hole.get("diameter_mm", 3.2)) / 2.0
        z_pos = float(hole["z_mm"])
        length = float(hole.get("length_mm", 40.0))
        r_offset = float(hole.get("r_offset_mm", 40.0))
        target = hole.get("part", "part1")
        for i in range(count):
            cyl = trimesh.creation.cylinder(radius=r_hole, height=length, sections=20)
            cyl.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2.0, [0, 1, 0]))
            cyl.apply_translation([r_offset, 0.0, z_pos])
            cyl.apply_transform(trimesh.transformations.rotation_matrix(math.radians(i * (360.0 / count)), [0, 0, 1]))
            if target == "part1":
                man_p1 = man_p1 - to_manifold(cyl)
            elif target == "part2":
                man_p2 = man_p2 - to_manifold(cyl)

    # Optional center vertical hole (e.g., drainage or LED cable pass-through)
    for vhole in cfg.get("vertical_holes", []):
        r_hole = float(vhole.get("diameter_mm", 10.0)) / 2.0
        z0 = float(vhole.get("z0_mm", -1.0))
        z1 = float(vhole.get("z1_mm", 30.0))
        cyl = trimesh.creation.cylinder(radius=r_hole, height=z1 - z0, sections=32)
        cyl.apply_translation([0.0, 0.0, (z0 + z1) / 2.0])
        target = vhole.get("part", "part1")
        if target == "part1":
            man_p1 = man_p1 - to_manifold(cyl)
        elif target == "part2":
            man_p2 = man_p2 - to_manifold(cyl)

    m1 = sorted(from_manifold(man_p1).split(only_watertight=False), key=lambda x: len(x.faces), reverse=True)[0]
    m2 = sorted(from_manifold(man_p2).split(only_watertight=False), key=lambda x: len(x.faces), reverse=True)[0]

    p1_name = f"{name}_part1"
    p2_name = f"{name}_part2"
    m1.export(str(out_dir / f"{p1_name}.stl"))
    m2.export(str(out_dir / f"{p2_name}.stl"))
    trimesh.Scene({p1_name: m1, p2_name: m2}).export(str(out_dir / f"{name}.3mf"))

    qa1 = check_mesh_qa(m1, p1_name, expect_min_z_zero=True)
    qa2 = check_mesh_qa(m2, p2_name, expect_min_z_zero=False)
    inter_vol = float((to_manifold(m1) ^ to_manifold(m2)).volume())

    qa_report = {
        "overall_pass": bool(qa1["pass"] and qa2["pass"] and inter_vol < 1e-2),
        "assembly": {
            "intersection_volume_mm3": round(inter_vol, 5),
            "lip_clearance_radial_mm": clearance_mm if lip_r_out > 0 else 0.0,
            "z_split_mm": z_split_mm,
        },
        "parts": [qa1, qa2],
    }
    (out_dir / "qa.json").write_text(json.dumps(qa_report, indent=2), encoding="utf-8")
    print(json.dumps(qa_report, indent=2))


if __name__ == "__main__":
    main()
