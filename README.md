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

### 2. One-Click Installers & Docker

#### Option A: One-Click Local Install
- **Linux / macOS**:
  ```bash
  ./install.sh
  ```
- **Windows (PowerShell)**:
  ```powershell
  .\install.ps1
  ```

#### Option B: Docker
```bash
docker build -t image-to-3d-cad .
docker run --rm -v "$(pwd):/work" image-to-3d-cad \
  --input /work/your_model.glb \
  --config /app/templates/incense_burner.json \
  --output-dir /work/out
```

### 3. Industry Engineering Templates (`templates/`)

Run `scripts/mesh_to_cad.py` with any built-in JSON template—input/output paths are fully user-specified:

| Template | Industry Use Case | Key Engineering Features |
| :--- | :--- | :--- |
| [`incense_burner.json`](templates/incense_burner.json) | Sculptural Incense Burners / Cultural Crafts | `280 mm` height, `0.35 mm` stepped lip, hollowed ash & smoke chambers, 6 air intakes + 6 smoke vents |
| [`hollow_figurine_lamp.json`](templates/hollow_figurine_lamp.json) | Designer Toys / Ambient Night Lights | `220 mm` height, `0.30 mm` base cap lip, hollowed body, `Ø12 mm` bottom LED/USB-C pass-through |
| [`planter_drainage.json`](templates/planter_drainage.json) | Sculptural Desktop Planters | `160 mm` height, detachable drip saucer (`0.40 mm` clearance), hollowed soil bowl, `Ø10 mm` drainage hole |
| [`jewelry_box_lid.json`](templates/jewelry_box_lid.json) | Carved Relief Jewelry / Trinket Boxes | `110 mm` height, `0.35 mm` stepped interlocking lid, hollowed lower tray + upper lid |

```bash
python scripts/mesh_to_cad.py \
  --input path/to/your_model.glb \
  --config templates/hollow_figurine_lamp.json \
  --output-dir ./out
```

### 4. Copyright & IP Notice

All scripts, installers, templates, and documentation in this repository are original works under the **MIT License** (`LICENSE`). Users are solely responsible for ensuring they hold appropriate rights or commercial licenses to any input `.glb`/`.obj` meshes they process. See [NOTICE.md](NOTICE.md) for third-party dependency licenses (`trimesh` MIT, `manifold3d` Apache-2.0, `numpy` BSD-3-Clause, external `Blender` CLI GPLv3).

### 5. Repository Structure

```text
image-to-3d-cad/
├── SKILL.md                          # Reusable Agent Skill definition
├── README.md                         # Bilingual documentation (EN / ZH)
├── LICENSE                           # MIT License
├── NOTICE.md                         # Copyright, IP & third-party license notices
├── requirements.txt                  # Python dependencies
├── install.sh / install.ps1          # One-click installers (Linux/macOS & Windows)
├── Dockerfile / .dockerignore        # Reproducible container build
├── scripts/
│   └── mesh_to_cad.py                # Generic config-driven CAD CLI pipeline
├── templates/                        # Industry templates (burner, lamp, planter, box)
└── examples/
    └── boshanlu/                     # Case Study: Western Han Gold-Inlaid Boshanlu
```

### 6. Case Study: Western Han Boshanlu (博山炉)

Modeled after the Western Han Gold-Inlaid Bronze Boshanlu from the Mancheng Han Tomb (customized with a `1.5x` elongated dragon stem, `297.0 mm` total height):

| 2D Carving Sheet | Assembled Render (v9) | Exploded View (v9) | Cross-Section (`Y=0`) |
| :---: | :---: | :---: | :---: |
| ![Carving Sheet](examples/boshanlu/docs/images/carving_design_sheet.jpg) | ![Studio Render](examples/boshanlu/docs/images/v9_studio_render.png) | ![Exploded View](examples/boshanlu/docs/images/v9_exploded_render.png) | ![Section View](examples/boshanlu/docs/images/v8_section.png) |

---

<a id="中文说明"></a>
## 中文说明

### 一、 这个 Skill 解决什么问题？

纯参数化 CAD（如 `build123d` / `FreeCAD` / `OpenSCAD`）擅长精密机械配合，但无法雕琢龙鳞、神兽、人物、山峦等复杂有机浮雕；而 AI 图像转 3D 模型（`.glb`）虽然外观细节丰富，却普遍存在以下工程痛点，**无法直接 3D 打印或装配**：

1. **坐标系与单位不统一**：glTF 默认 `Y-up + 米 (m)`，而 3D 打印与 CAD 规范要求 `Z-up + 毫米 (mm)`。
2. **非流形与漂浮杂件**：模型常附带漂浮小岛、底座不平、或由 2D 参考图带入的标注引线残刺。
3. **缺少功能结构**：实心一块，无法拆件、无内腔掏空、无子母口装配公差、无透气/出烟/排液孔道。
4. **缺少工业级质检**：无法保证 `is_watertight`、`0` 退化面与多件装配 `0.0 mm³` 干涉。

### 二、 开箱即用的一键安装包与 Docker

#### 方式 A：本地一键安装
- **Linux / macOS**：`./install.sh`
- **Windows (PowerShell)**：`.\install.ps1`

#### 方式 B：Docker 容器运行
```bash
docker build -t image-to-3d-cad .
docker run --rm -v "$(pwd):/work" image-to-3d-cad \
  --input /work/your_model.glb \
  --config /app/templates/incense_burner.json \
  --output-dir /work/out
```

### 三、 行业雕塑工程模板（`templates/`）

通过 `--config` 直接调用内置行业模板，输入/输出路径完全由用户指定：

| 模板文件 | 适用行业/产品 | 核心工程特征 |
| :--- | :--- | :--- |
| [`incense_burner.json`](templates/incense_burner.json) | 香炉 / 文创工艺品 | 总高 `280 mm`，`0.35 mm` 子母口，香灰腔+聚烟腔，6 进气孔 + 6 出烟孔 |
| [`hollow_figurine_lamp.json`](templates/hollow_figurine_lamp.json) | 潮玩手办 / 氛围夜灯 | 总高 `220 mm`，可拆底盖（`0.30 mm` 间隙），中空灯腔 + 底部 `Ø12 mm` 穿线孔 |
| [`planter_drainage.json`](templates/planter_drainage.json) | 雕塑花盆 / 桌面容器 | 总高 `160 mm`，可拆接水底盘（`0.40 mm` 间隙），掏空花盆腔 + `Ø10 mm` 排水孔 |
| [`jewelry_box_lid.json`](templates/jewelry_box_lid.json) | 浮雕首饰盒 / 收纳盒 | 总高 `110 mm`，`0.35 mm` 子母口盒盖，上下双腔掏空 |

### 四、 版权与合规说明

本仓库所有脚本、一键安装包、行业模板与文档均为原创作品，采用 **MIT 协议**（见 `LICENSE`）。使用者需自行确保其输入处理的 `.glb`/`.obj` 3D 模型拥有合法使用权或商业授权；第三方开源依赖许可详情见 [NOTICE.md](NOTICE.md)（`trimesh` MIT、`manifold3d` Apache-2.0、`numpy` BSD-3-Clause，外部可选 `Blender` CLI 为 GPLv3 独立进程调用）。

### 五、 实战示例（Case Study）：西汉错金博山炉

以西汉中山靖王刘胜墓出土的**错金博山炉**为原型（定制 1.5 倍加长龙柄，总高 `297.0 mm`），完整工程文件与质检报告见 [examples/boshanlu/](examples/boshanlu/)：
- `part1_base_bowl_v9.stl`：`882,134` 面 ｜ `611,549.31 mm³` ｜ `watertight: true` ｜ `0` 退化面
- `part2_mountain_lid_v9.stl`：`559,304` 面 ｜ `298,658.89 mm³` ｜ `watertight: true` ｜ `0` 退化面
- 双件干涉体积：`0.0 mm³`（`overall_pass: true`）
