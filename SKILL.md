---
name: image-to-3d-cad
description: Convert AI-generated 3D meshes (Hunyuan3D, Tripo3D, Meshy .glb/.obj) into watertight, multi-part, 3D-printable functional CAD assemblies using trimesh, manifold3d, and headless Blender Cycles. Use whenever turning sculptural/museum/organic .glb meshes into tolerance-fitted multi-part STLs/3MFs with stepped lips, internal cavities, vents, stub cleanup, and Stage 4 QA.
---
# Image-to-3D to Printable Functional CAD Workflow

Turn high-detail sculptural meshes (e.g., Hunyuan3D `.glb` generated from a 2D carving/reference sheet) into watertight, zero-interference, 3D-printable multi-part CAD assemblies.

## 1. Paths, Parameters & Environment

- **User-Specified Paths**: No input or output file paths are hardcoded by this skill. Accept any user-specified input mesh (`.glb`, `.obj`, `.stl`), output directory (local workspace or Google Drive `DevBox/`), and target dimensions; when omitted, default to the current working directory.
- **Dependencies**: Python (`trimesh`, `manifold3d`, `numpy` — see `requirements.txt`) and `blender` (`4.x`) for headless Cycles rendering. Keep Python virtualenvs on local disk (e.g., `/home/antigravity/.cad_venv`), never on Google Drive FUSE mounts.
- **Generic CLI Runner**: For standard 2-part splits with optional stepped lips, use `scripts/mesh_to_cad.py` with `--input`, `--output-dir`, `--height-mm`, `--z-split-mm`, `--y-up`, and `--clearance-mm`.

## 2. End-to-End Pipeline

1. **Reference & 2D Carving Sheet**:
   - Research authentic proportions and cultural/structural details first.
   - Generate a clean front/back 2D carving sheet (`1:1` / orthographic-friendly, minimal clutter) before 3D generation.
   - **Rule**: Avoid faking complex reliefs/creatures with primitive CAD cones, and avoid low-res CPU `TripoSR` for fine reliefs—use SOTA Image-to-3D (`Hunyuan3D-2` / `Tripo3D` / `Meshy`) to obtain a high-poly `.glb` (`~1M–1.5M` faces).
2. **Canonical Orientation & Scaling (`Y-up / m` -> `Z-up / mm`)**:
   - Load `.glb` via `trimesh`, inspect components (`split(only_watertight=False)`).
   - Rotate `Y-up` to `Z-up` (`+90°` around X), scale uniformly to target height in `mm`, translate `min_z = 0.0`, merge duplicate vertices, and isolate the largest watertight main body (`comp 0`) to drop floating islands.
3. **Artifact & Leader-Line Stub Cleanup**:
   - Remove floating 2D callout sticks/bars via outer annular boolean cutters (`make_annulus`) and targeted local radial trimmers (`make_local_radial_trimmer`) for any remaining `1–3 mm` stubs along rims.
4. **Functional CAD Engineering (`manifold3d`)**:
   - Split along canonical `Z_split` (`lower_box` / `upper_box` intersection `^`).
   - Hollow internal cavities (e.g., ash bowl + smoke dome) while preserving minimum wall thickness (`>= 2.0 mm` FDM / `>= 1.2 mm` SLA).
   - Add stepped interlocking `子母口` lip: male lip on Part 1, female skirt cut on Part 2 with **`0.35 mm` radial clearance** and **`0.5 mm` axial clearance**.
   - Drill functional radial air-intake holes (`Ø3.4 mm`) and angled concealed smoke/drain vents (`Ø3.2 mm`).
   - Keep only the largest connected body of each part (`split` -> `splits[0]`).
5. **Stage 4 Automated QA**:
   - Verify `is_watertight == True`, `is_winding_consistent == True`, `body_count == 1`, `degenerate_faces == 0`, `min_z == 0.0`, and `intersection_volume_mm3 == 0.0`.
   - Export `.stl` per part + multi-part `.3mf` + `qa.json`.
6. **Headless Visual Verification (`Blender 4.x Cycles`)**:
   - Render assembled studio view + exploded view using `CYCLES` on `CPU` (`scene.cycles.use_denoising = False` if built without OpenImageDenoiser).
   - Inspect rendered PNGs with `view_file` before delivery and honestly report any remaining surface blemishes.
