# image-to-3d-cad · AI Sculpted Mesh to 3D-Printable Functional CAD Skill

> **Universal AI-to-CAD Engineering Workflow Skill**: Convert high-detail sculptural meshes (`.glb` / `.obj`) from **Hunyuan3D / Tripo3D / Meshy** into **watertight, zero-interference, tolerance-fitted, multi-part 3D-printable CAD assemblies** (`.3mf` / `.stl`) using `trimesh`, `manifold3d`, and headless `Blender Cycles` verification.

[English](#english) | [中文说明](#中文说明)

---

<a id="english"></a>
## English

### 1. What Problem Does This Skill Solve?

Pure parametric CAD tools (`build123d`, `FreeCAD`, `OpenSCAD`) excel at mechanical tolerances, threads, and snap-fits, but cannot realistically sculpt organic reliefs such as dragons, waves, figures, or mountain ridges. Conversely, SOTA Image-to-3D meshes (`.glb`) capture rich sculptural detail but are **not directly ready for 3D printing or functional assembly** due to:

1. **Unit & Axis Mismatch**: glTF/GLB defaults to `Y-up + meters (m)`, whereas CAD and 3D printing require `Z-up + millimeters (mm)`.
2. **Non-Manifold Artifacts & Floating Islands**: Meshes often contain detached islands, uneven bases, or residual callout leader-line stubs carried over from 2D reference sheets.
3. **Missing Functional Engineering**: Solid single-body meshes lack internal cavities, multi-part splitting, interlocking stepped lips (`0.35 mm` clearance), and air/smoke/drain vents.
4. **No Automated QA**: No verification of `is_watertight`, `0` degenerate faces, or `0.0 mm³` assembly interference.

This skill ([SKILL.md](SKILL.md)) standardizes the complete **6-step engineering pipeline** so any AI-generated sculptural mesh can be reliably turned into a manufacturable product.

### 2. Quick Start & Generic CLI Runner

Install Python dependencies in a local virtual environment (plus `blender` 4.x if rendering previews):

```bash
pip install -r requirements.txt
```

Run the generic parameterized pipeline (`scripts/mesh_to_cad.py`) on any `.glb` / `.obj` / `.stl` mesh—input/output paths and dimensions are fully user-specified:

```bash
python scripts/mesh_to_cad.py \
  --input path/to/your_model.glb \
  --output-dir ./out \
  --name my_part \
  --height-mm 200 \
  --z-split-mm 120 \
  --y-up \
  --lip-r-in 45 --lip-r-out 48.5 --clearance-mm 0.35
```

### 3. Universal 6-Step Workflow

1. **Reference Research & 2D Carving Sheet First**
   - Define target dimensions, split plane, and functional requirements. Generate clean front/back 2D carving sheets before 3D generation, then reconstruct a high-poly `.glb` (`~1M–1.5M` faces) via SOTA Image-to-3D (`Hunyuan3D-2`, `Tripo3D`, or `Meshy`) — avoid faking complex reliefs with primitive CAD cones or low-res CPU `TripoSR`.
2. **Canonical Orientation & Main Body Isolation (`Y-up / m` → `Z-up / mm`)**
   - Rotate `+90°` around X (`Z-up`), scale uniformly to target height in `mm`, align `min_z = 0.0 mm`, merge duplicate vertices, and keep only the largest watertight component (`comp 0`) to drop floating islands.
3. **Artifact & Leader-Line Stub Cleanup**
   - Apply outer annular boolean cutters (`make_annulus`) and targeted local radial trimmers (`make_local_radial_trimmer`) to shear off residual 2D callout stubs flush with the surface.
4. **Functional CAD Engineering (`manifold3d`)**
   - Split along `Z_split` into separate parts; hollow internal cavities while maintaining safe wall thickness (FDM `>= 2.0 mm`, SLA `>= 1.2 mm`); add a stepped interlocking lip (`0.35 mm` radial clearance, `0.5 mm` axial clearance); drill functional radial intake/vent holes.
5. **Stage 4 Automated Geometry QA**
   - Assert `is_watertight == True`, `is_winding_consistent == True`, `body_count == 1`, `degenerate_faces == 0`, `min_z == 0.0`, and `intersection_volume_mm3 == 0.0`. Export per-part `.stl`, multi-part `.3mf`, and `qa.json`.
6. **Headless Visual Verification (`Blender Cycles`)**
   - Render studio assembled views, exploded views, and cross-sections via headless `Blender Cycles` (CPU) to visually verify surface fidelity and tolerances before delivery.

### 4. Repository Structure

```text
image-to-3d-cad/
├── SKILL.md                          # Reusable Agent Skill definition
├── README.md                         # Bilingual documentation (EN / ZH)
├── LICENSE                           # MIT License
├── requirements.txt                  # Python dependencies (trimesh, manifold3d, numpy)
├── scripts/
│   └── mesh_to_cad.py                # Generic CLI-parameterized CAD pipeline
└── examples/
    └── boshanlu/                     # Case Study: Western Han Gold-Inlaid Boshanlu
        ├── cad/
        │   ├── boshanlu_v9.3mf       # Assembled 2-part 3MF (ready for slicing)
        │   ├── part1_base_bowl_v9.stl
        │   ├── part2_mountain_lid_v9.stl
        │   └── qa.json               # Stage 4 automated QA report
        ├── scripts/
        │   ├── engineer_cad_v9.py    # Boshanlu-specific CAD engineering script
        │   └── render_v9.py          # Headless Blender Cycles render script
        └── docs/images/              # 2D carving sheet, Cycles renders, section view
```

- **Install as an Agent Skill**: Copy [SKILL.md](SKILL.md) into your Agent skills directory (e.g., `~/.gemini/antigravity/skills/image-to-3d-cad/SKILL.md`).

### 5. Case Study: Western Han Boshanlu (博山炉)

Modeled after the Western Han Gold-Inlaid Bronze Boshanlu from the Mancheng Han Tomb (customized with a `1.5x` elongated dragon stem, `297.0 mm` total height):

| 2D Carving Sheet | Assembled Render (v9) | Exploded View (v9) | Cross-Section (`Y=0`) |
| :---: | :---: | :---: | :---: |
| ![Carving Sheet](examples/boshanlu/docs/images/carving_design_sheet.jpg) | ![Studio Render](examples/boshanlu/docs/images/v9_studio_render.png) | ![Exploded View](examples/boshanlu/docs/images/v9_exploded_render.png) | ![Section View](examples/boshanlu/docs/images/v8_section.png) |

- **Engineering Highlights** ([engineer_cad_v9.py](examples/boshanlu/scripts/engineer_cad_v9.py) & [qa.json](examples/boshanlu/cad/qa.json)):
  - Split at `Z = 194.0 mm` into **Part 1 (Wave Tray + 3-Dragon Stem + Bowl)** and **Part 2 (Mountain & Immortal Lid)**.
  - Hollowed ash & smoke chambers, `5.5 mm` stepped lip (`0.35 mm` radial clearance), 6 radial `Ø3.4 mm` air intakes, and 12 concealed `Ø3.2 mm` mountain-valley smoke vents.
  - QA Verified (`overall_pass: true`, `intersection_volume_mm3: 0.0`):
    - `part1_base_bowl_v9.stl`: `882,134` faces | `611,549.31 mm³` | `watertight: true` | `0` degenerate faces
    - `part2_mountain_lid_v9.stl`: `559,304` faces | `298,658.89 mm³` | `watertight: true` | `0` degenerate faces

---

<a id="中文说明"></a>
## 中文说明

### 一、 这个 Skill 解决什么问题？

纯参数化 CAD（如 `build123d` / `FreeCAD` / `OpenSCAD`）擅长精密机械配合，但无法雕琢龙鳞、神兽、人物、山峦等复杂有机浮雕；而 AI 图像转 3D 模型（`.glb`）虽然外观细节丰富，却普遍存在以下工程痛点，**无法直接 3D 打印或装配**：

1. **坐标系与单位不统一**：glTF 默认 `Y-up + 米 (m)`，而 3D 打印与 CAD 规范要求 `Z-up + 毫米 (mm)`。
2. **非流形与漂浮杂件**：模型常附带漂浮小岛、底座不平、或由 2D 参考图带入的标注引线残刺。
3. **缺少功能结构**：实心一块，无法拆件、无内腔掏空、无子母口装配公差、无透气/出烟/排液孔道。
4. **缺少工业级质检**：无法保证 `is_watertight`、`0` 退化面与多件装配 `0.0 mm³` 干涉。

本 Skill（见 [SKILL.md](SKILL.md)）将整套解决流程固化为可复用的 6 步自动化管线。

### 二、 快速开始与通用 CLI 脚本

在本地虚拟环境中安装 Python 依赖（如需无头渲染预览，另需安装 `blender` 4.x）：

```bash
pip install -r requirements.txt
```

使用通用参数化脚本 `scripts/mesh_to_cad.py` 处理任意 `.glb` / `.obj` / `.stl` 模型，输入/输出路径与尺寸参数均可自由指定：

```bash
python scripts/mesh_to_cad.py \
  --input path/to/your_model.glb \
  --output-dir ./out \
  --name my_part \
  --height-mm 200 \
  --z-split-mm 120 \
  --y-up \
  --lip-r-in 45 --lip-r-out 48.5 --clearance-mm 0.35
```

### 三、 通用 6 步工程工作流

1. **参考考据与 2D 雕刻设计图先行**
   - 明确尺寸比例、分模面与功能需求；先生成干净的正面/背面 2D 雕刻设计图，再送入 SOTA Image-to-3D（`Hunyuan3D-2` / `Tripo3D` / `Meshy`）重建百万面级 `.glb`（避免用基础几何体硬拼浮雕，也避免低精度 CPU `TripoSR`）。
2. **规范化对齐与主实体隔离（`Y-up/m` → `Z-up/mm`）**
   - 旋转对齐 `Z-up`，等比缩放至目标高度（`mm`），底面严格对齐 `Z = 0.0 mm`，分离连通分量并保留主水密实体，剔除漂浮杂件。
3. **引线残刺与瑕疵修剪**
   - 使用外围环形布尔刀体（`make_annulus`）与局部径向修剪刀体（`make_local_radial_trimmer`）清除外沿残留的引线短桩。
4. **功能化 CAD 改造（`manifold3d`）**
   - 按 `Z_split` 分模为多件；掏空内部功能腔体并保留安全壁厚（FDM `≥ 2.0 mm` / SLA `≥ 1.2 mm`）；构建台阶式子母口（推荐 **`0.35 mm` 径向间隙** + **`0.5 mm` 轴向间隙**）；钻削功能性进气/出烟/排液孔道。
5. **Stage 4 自动化几何质检**
   - 强制校验 `is_watertight == True`、`is_winding_consistent == True`、`body_count == 1`、`degenerate_faces == 0`、`intersection_volume_mm3 == 0.0`，导出分件 `.stl`、整套 `.3mf` 与 `qa.json`。
6. **Blender Cycles 无头渲染复核**
   - 渲染装配图、爆炸分解图与纵剖面图并人工/视觉复核，确认无穿模与明显表面缺陷后再交付。

### 四、 实战示例（Case Study）：西汉错金博山炉

以西汉中山靖王刘胜墓出土的**错金博山炉**为原型（定制 1.5 倍加长龙柄，总高 `297.0 mm`），完整跑通本 Skill 管线：

- **工程改造要点**（详见 [engineer_cad_v9.py](examples/boshanlu/scripts/engineer_cad_v9.py)）：
  - 在 `Z = 194.0 mm` 分模为**下体（底座 + 东海海浪承盘 + 三龙细柄 + 炉腹）**与**上盖（仙山高士猛虎炉盖）**；
  - 掏空香灰腔与聚烟腔，构建 `5.5 mm` 高子母口（`0.35 mm` 径向间隙），炉腹开 6 个 `Ø3.4 mm` 进气孔，山峦沟壑隐蔽处开 12 个 `Ø3.2 mm` 出烟微孔；
  - 剔除 2 个漂浮杂件并削平右侧引线残桩，最终通过 [qa.json](examples/boshanlu/cad/qa.json) 全项质检：
    - `part1_base_bowl_v9.stl`：`882,134` 面 ｜ `611,549.31 mm³` ｜ `watertight: true` ｜ `0` 退化面
    - `part2_mountain_lid_v9.stl`：`559,304` 面 ｜ `298,658.89 mm³` ｜ `watertight: true` ｜ `0` 退化面
    - 双件干涉体积：`0.0 mm³`（`overall_pass: true`）
