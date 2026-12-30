# image-to-3d-cad · AI 生成雕塑转可打印功能化 3D CAD 通用 Skill

> **通用 AI 3D 工程化工作流 Skill**：将 **Hunyuan3D / Tripo3D / Meshy** 等 SOTA Image-to-3D 模型生成的高细节雕塑网格（`.glb` / `.obj`），通过 `trimesh` + `manifold3d` + `Blender Cycles` 无头质检流程，转化为**水密、零干涉、带公差配合与功能孔位**的 3D 打印多件式 CAD 装配体（`.3mf` / `.stl`）。

---

## 一、 这个 Skill 解决什么问题？

纯参数化 CAD（如 `build123d` / `FreeCAD` / `OpenSCAD`）擅长精密机械配合，但无法雕琢龙鳞、神兽、人物、山峦等复杂有机浮雕；而 AI 图像转 3D 模型（`.glb`）虽然外观细节丰富，却普遍存在以下工程痛点，**无法直接 3D 打印或装配**：

1. **坐标系与单位不统一**：glTF 默认 `Y-up + 米 (m)`，而 3D 打印与 CAD 规范要求 `Z-up + 毫米 (mm)`。
2. **非流形与漂浮杂件**：模型常附带漂浮小岛、底座不平、或由 2D 参考图带入的标注引线残刺。
3. **缺少功能结构**：实心一块，无法拆件、无内腔掏空、无子母口装配公差、无透气/出烟/排液孔道。
4. **缺少工业级质检**：无法保证 `is_watertight`、`0` 退化面与多件装配 `0.0 mm³` 干涉。

本 Skill（见 [SKILL.md](SKILL.md)）将整套解决流程固化为可复用的 6 步自动化管线。

---

## 二、 通用 6 步工程工作流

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

---

## 三、 Skill 目录结构与使用方式

```text
image-to-3d-cad/
├── SKILL.md                          # 通用 Skill 定义（可直接放入 Antigravity / Agent skills 目录）
├── README.md                         # 项目说明与工作流文档
└── examples/
    └── boshanlu/                     # 实战示例：西汉错金博山炉
        ├── cad/
        │   ├── boshanlu_v9.3mf       # 两件式整套装配体（推荐直接切片）
        │   ├── part1_base_bowl_v9.stl
        │   ├── part2_mountain_lid_v9.stl
        │   └── qa.json               # Stage 4 质检报告
        ├── scripts/
        │   ├── engineer_cad_v9.py    # trimesh + manifold3d 工程化分模与质检脚本
        │   └── render_v9.py          # Blender Cycles 无头渲染脚本
        └── docs/images/              # 雕刻设计图、Cycles 渲染图与纵剖面图
```

- **作为 Agent Skill 使用**：将 [SKILL.md](SKILL.md) 放入你的 Agent skills 目录（如 `~/.gemini/antigravity/skills/image-to-3d-cad/SKILL.md`），当需要把任意 `.glb`/`.obj` 雕塑模型改造成可打印多件式 CAD 时即可自动触发。

---

## 四、 实战示例（Case Study）：西汉错金博山炉

以西汉中山靖王刘胜墓出土的**错金博山炉**为原型（定制 1.5 倍加长龙柄，总高 `297.0 mm`），完整跑通本 Skill 管线：

| 2D 雕刻设计图 | v9 整体装配渲染 | v9 爆炸分解视图 | Y=0 纵剖面结构图 |
| :---: | :---: | :---: | :---: |
| ![雕刻设计图](examples/boshanlu/docs/images/carving_design_sheet.jpg) | ![v9 装配渲染](examples/boshanlu/docs/images/v9_studio_render.png) | ![v9 爆炸视图](examples/boshanlu/docs/images/v9_exploded_render.png) | ![v8 纵剖面](examples/boshanlu/docs/images/v8_section.png) |

- **工程改造要点**（详见 [engineer_cad_v9.py](examples/boshanlu/scripts/engineer_cad_v9.py)）：
  - 在 `Z = 194.0 mm` 分模为**下体（底座 + 东海海浪承盘 + 三龙细柄 + 炉腹）**与**上盖（仙山高士猛虎炉盖）**；
  - 掏空香灰腔与聚烟腔，构建 `5.5 mm` 高子母口（`0.35 mm` 径向间隙），炉腹开 6 个 `Ø3.4 mm` 进气孔，山峦沟壑隐蔽处开 12 个 `Ø3.2 mm` 出烟微孔；
  - 剔除 2 个漂浮杂件并削平右侧引线残桩，最终通过 [qa.json](examples/boshanlu/cad/qa.json) 全项质检：
    - `part1_base_bowl_v9.stl`：`882,134` 面 ｜ `611,549.31 mm³` ｜ `watertight: true` ｜ `0` 退化面
    - `part2_mountain_lid_v9.stl`：`559,304` 面 ｜ `298,658.89 mm³` ｜ `watertight: true` ｜ `0` 退化面
    - 双件干涉体积：`0.0 mm³`（`overall_pass: true`）
