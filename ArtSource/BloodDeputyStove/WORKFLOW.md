# 血煞炉 · 三渲二美术工作流（Working Notes）

> 资产：萌螈族 · 血煞炉 `MoelotlBloodDeputyStove`
> 工作区：`E:\steam\steamapps\common\RimWorld\Mods\MoelotlBloodIngredientRecycle`
> 最近自动产出：**v3.20（2026-12-16）**；当前交付状态见 §6（含版本迭代与手工微调历史）。

---

## 1. 一分钟版

1. 改场景/造型 → 编辑 `ArtSource\BloodDeputyStove\build_blood_stove.py`
2. 渲染 → 写 `ArtSource\BloodDeputyStove\render_request.txt`，调用 dsh-blender-studio 的 `run_headless`（或直接 Blender CLI）
3. 看图 → `renders\game_1024.png`、`view_top_1024.png` 等；必须看实际图，不听日志
4. 定稿 → 跑 `finalize_textures.py`（1024 → 512 主图 + 黑白 mask + 染色预览）
5. 审查板 → 跑 `compose_review_sheet.py`
6. 体检 → 插件 `inspect_scene` 应报 **QC-3D 100/100 Grade A**；最后删 `render_request.txt` 与 `__pycache__` / `*.blend1` 等临时文件

> 目录内 `README.md` 是资产与版本历史的说明；本文件是**操作工作流**与踩坑记录。

---

## 2. 文件与职责

| 路径 | 作用 |
|---|---|
| `1.7\Textures\Moelotl_Buildings\MoelotlBloodDeputyStove_north.png` | 游戏用主图，512×512 RGBA |
| `1.7\Textures\Moelotl_Buildings\MoelotlBloodDeputyStove_northm.png` | `CutoutComplex` 黑白染色遮罩，512×512 RGBA（**`_northm`，不是 `_north_m`**） |
| `ArtSource\BloodDeputyStove\build_blood_stove.py` | 全部程序化建模、材质、灯光、四机位、渲染和材质 pass 源码；也是插件工程 customScript 的 `runpy` 目标 |
| `ArtSource\BloodDeputyStove\finalize_textures.py` | 1024 渲染 → 加粗外轮廓 → 裁切缩放为 512 主图 + 黑白 mask + 染色预览 |
| `ArtSource\BloodDeputyStove\compose_review_sheet.py` | 2400×1250 三视图审查板；色板、版本脚注、遮罩说明 |
| `ArtSource\BloodDeputyStove\BloodDeputyStove.blend` | 最近一次出的可编辑场景（v3.20，304 对象）；脚本目录内的源工程 |
| `ArtSource\BloodDeputyStove.blend` | 同一 `.blend` 的**顶层交付副本**（v3.20，263,070 bytes、SHA-256 `36EACA15BE559B9B41CE1CBD456788ED4E94596AD7CD7BC53D8360C77CE835CC`），便于直接打开；每次重存工程后需重新复制 |
| `ArtSource\BloodDeputyStove\renders\game_1024.png` | 主图源（38° 游戏机位，带 Freestyle 墨线） |
| `renders\game_outlined_1024.png` | 加粗外轮廓后、裁切前的主图 |
| `renders\view_front_1024.png` / `view_side_1024.png` / `view_top_1024.png` | 正/侧/俯视 1024 正交渲染 |
| `renders\mask_1024.png` / `mask_top_1024.png` | 材质 pass（中间数据：R=旧 gloss 数据已不使用，**G=tint**） |
| `renders\mask_gray_visual.png` | 最终黑白遮罩的灰度可视化（`mask_R/G_visual.png` 为兼容同图） |
| `renders\preview_stuff_tints.png` | 四建材（Marble/Sandstone/Granite/Slate）染色预览 |
| `renders\BloodFiendFurnace_three_views.png` / `.screenshots\...` | 审查板，两处同内容 |
| `Spec\00-总览.md` / `01-血煞炉.md` / `02-美术资产清单.md` | 规格、设计依据与逐版本 changelog |

---

## 3. 环境与入口

- Blender：`E:\steam\steamapps\common\Blender\blender.exe`（5.3.1）
- Python：`C:\Users\Administrator\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe`（Pillow + numpy）
- dsh-blender-studio 工程：**血煞炉 · Blood Fiend Furnace**
  - 工程 ID：`4acf5e58-bfde-45bb-b4fa-ce6b9c587281`
  - customScript：`runpy.run_path` loader → 指向 `build_blood_stove.py`

### 3.1 dsh-blender-studio 流程（常用）

```powershell
Set-Content -Path 'ArtSource\BloodDeputyStove\render_request.txt' `
  -Value 'game front side top mask masktop' -Encoding ascii -NoNewline
```

然后调用 `blender_script(action="run_headless", id="4acf5e58-bfde-45bb-b4fa-ce6b9c587281", wait=true)`。
脚本 `main()` 读 `render_request.txt` 的列表：`game / front / side / top / mask / masktop`，渲染对应文件。

**成功后务必删除 `render_request.txt`**。否则插件后续的 `preview_still` / `contact_sheet` 也会再次走全量渲染。

```powershell
Remove-Item 'ArtSource\BloodDeputyStove\render_request.txt' -ErrorAction SilentlyContinue
```

没有 request 文件时：`run_headless` / `inspect_scene` / `preview_still` 只构建内存场景与 QC，**不会覆盖工作区贴图**。

**容易漏的一步（v3.20 踩坑）**：`run_headless` / `inspect_scene` 更新的是场景数据与 `project.json → sceneSummary`，**不会生成新的“预览”成品**；插件 UI 的预览图来自已有的 still artifact。若最后没有调用 `blender_render(action="preview_still", id=..., qualityTier="studio", wait=true)`，就会出现“对象/面数已是新版本，但预览还是上一版”的假象（2026-12-16 v3.19/v3.20 后就漏了，10:52 补跑 `preview_still` 生成 `21a26529-…` 后才刷新；旧图是 v3.18 的 `d1dcc770-…`）。**每次改完务必补跑 `preview_still` 并确认 `project.json → artifacts[0].created` 是当前时间。**

### 3.2 直接 Blender CLI（等价）

```powershell
$py = 'C:\Users\Administrator\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe'
& 'E:\steam\steamapps\common\Blender\blender.exe' -b --factory-startup `
  -P ArtSource\BloodDeputyStove\build_blood_stove.py -- game front side top mask masktop
& $py ArtSource\BloodDeputyStove\finalize_textures.py
& $py ArtSource\BloodDeputyStove\compose_review_sheet.py
```

- CLI 走 `--` 后面的视角列表，不读也不写 `render_request.txt`。
- **每次改完源必须跑 `finalize_textures.py`**；只跑 `build_blood_stove.py` 只更新 `renders\*_1024.png`，游戏用 512 主图/mask/preview 还是旧的。
- `compose_review_sheet.py` 只重排审查板；不会改主图/mask。

### 3.3 最后体检

- `blender_project(action="inspect_scene", id=..., wait=true)`
- 2026-12-16 v3.20 基准：**304 对象 / 77 网格 / 8,191 面 / 灯光 1 / 相机 4 / 材质 13 / QC-3D 100/100 Grade A**。

---

## 4. 美术与渲染约定

### 4.1 风格
- 三渲二：EEVEE `Diffuse → ShaderToRGB → ColorRamp(CONSTANT)` 三阶硬色带 + Emission；Freestyle 墨线（silhouette/border/contour/crease）。
- 外轮廓在 `finalize_textures.py` 里用主图 alpha 膨胀 16px@1024（约 8px@512）再加粗。
- 四个正交机位都在 `COS` 字典里：`game` 0°/38°、`front` 0°/0°、`side` 90°/0°、`top` 0°/89°；`TARGET=(0,0,0.97)`；ortho 3.60。

### 4.2 打光（v3.9 起）
- **只有一盏正上方 Sun `LGT_Top`**：方向 `(0,0,-1)`、energy 2.0、`use_shadow=False`、angle 1°。
- 世界底光：中性近白 `(1.0,0.985,0.965) × 0.40`，无方向。
- **没有** key/fill/rim 三盏灯；可用时关闭 `SCENE.eevee.use_shadows` / `use_raytracing` / `use_gtao`；不烘焙侧向投影，避免和 RimWorld 自己的光照冲突。

### 4.3 可染色与固定色
- 可染材料：`STONE` / `M_Stone_Tintable`（tint=1.0，主体石料、爪）、`CARVED_TINT` / `M_Carved_Tintable`（tint=1.0，炉沿饕餮纹、云雷纹，同为刻石三阶色）。
- 固定色：`BONE`、`BLOOD`、`BLOOD_DARK`、`IRON`、`CARVED`、`RUNE`、`POOL_*`、`CAVITY` 等（tint=0）。
- 每个材质调用 `make_toon(..., tint=1.0)` 或 `tint=0.0`，同时写进 `MAT_PASS[name]=(gloss, tint)` 供材质 pass 使用。
- **可染石料主图必须保持近中性灰白**：`#f7f3ec / #c9c5c1 / #8f8c90`，否则 stuff 颜色乘上去会发脏。

### 4.4 遮罩（CutoutComplex，按本机 1.7 shader 实证）
`E:\steam\steamapps\common\RimWorld\Data\Core\Shaders\Map\CutoutComplex.frag.glsl`：

```glsl
colPower = texture(_MaskTex, uv);
colPower.rg *= clamp(mask.a * 255.0, 0.0, 1.0);         // MaskGate
f *= colPower.r * (_Color * vColor) + (1.0 - colPower.r);
f *= colPower.g * _ColorTwo + (1.0 - colPower.g);
```

- **R**：乘 `_Color`，有 stuff 时 = 建材色（stuff colour）。`R=白` → 随 stuff 变色。
- **G**：乘 `_ColorTwo`；本建筑 def **没有设置 colorTwo**（默认白）→ G 实际无可见效果。
- **没有光泽/高光通道**（旧文档中“R=光泽、G=染色”是错误的，v3.15 已订正）。
- 因此可以只用**黑白灰度图**：`R=G=B=白` 表示随材料染色，黑表示固定色。`B` 随意，本项目同灰度；`A` 与主图轮廓一致（MaskGate 会用 alpha 门控）。
- 当前最终 mask 的生成：`finalize_textures.py` 直接取 1024 材质 pass 的 **G 通道** → 512 抗锯齿缩放 → 写入 `R=G=B`。**不要再用主图亮度做 `ink_gate`**（v3.16 已移除）：它会把细纹剪碎，使顶部纹样残缺、兽面边缘毛糙。
- 正面兽面/口腔/牙齿/刻石是固定色材质 → mask 里是一块完整黑色轮廓，这是正确语义（不随 stuff 染色），不是丢细节。想让某处可染，要先把它换成 tint=1.0 的材料，而不是在 mask 里手涂。

### 4.5 炉沿纹样与描边（v3.17–v3.18 的坑）
- 四边每边一枚 `RimTaotie_*` 饕餮纹；左右各 3 组 `RimCloudThunder_<tag>_<L|R>_<i>` 云雷纹。
- taotie 的朝向：`taotie(0, -C, π, 180)` 前、`(0, +C, 0, 0)` 后、`(+C, 0, -π/2, -90)` 右、`(-C, 0, π/2, 90)` 左；**v+ 必须一律朝外**（v3.18 修正左右原先反向、压到 PitCollar 产生残影的问题）。
- Freestyle 在极细弯管上会断线 → 每条曲线加一条 `CAVITY` 墨色底衬（`RimTaotieInk_*` / `RimCloudThunderInk_*`，`zline − 0.008`），半径比主线条 **+0.0065**。
- 主线条可染（`M_Carved_Tintable`）；墨色底衬固定色（mask 里成黑线）。**底衬只低 0.004 / 大 0.0035 时不够**：俯视被主线条与表面吃掉，只露出不到 1px 的灰边 → 必须用当前参数。v3.18 把整个纹样的 `zline` 抬到 `Z_RIM1 + 0.030`；主线条顶面仍比底衬高约 0.0015，保证可染主体不被盖住。
- 改完必须放大 `view_top_1024.png` 顶部纹样+左右侧面检查：四侧描边应连续（约 1.8px@1024），左右 taotie 不应有灰色重影、也不应越到内壁。
- 这些墨色底衬也是 **mask 顶部纹路清晰完整** 的来源（底衬固定色→ mask 黑线）。新增 108 条曲线对象（84 taotie + 24 cloud），对象 195→303，网格 76 / 灯 1 / 材质 13 不变（v3.18 时面数 7,725；v3.19 嘴部改造后为 7,687）。

### 4.6 关键几何决定（不可回退）
- **眼睛**：正面石雕兽面**无眼**（用户删的，绝不恢复）；只有炉沿饕餮纹的“纹样眼”可以保留。
- **已删除**：`YaziEye*`、血煞铭牌、四角/四边尖刺、左右血手、`BRONZE`、石面 `BloodCrack`（0 对象）。
- **炉沿纹样**：饕餮纹+云雷纹，用可染刻石 `M_Carved_Tintable`；不要换回固定红 `RUNE`。
- **水面**：与 `PitCollar` 内壁同形的八边形水盘（`PIT_INNER_HW=1.035`、`PIT_INNER_CUT=0.292`，外扩 3mm 防缝）；顶面 `POOL_WATER_TOP=Z_RIM1−0.062=1.758`（比旧 1.806 低 0.048）；低对比渐变 + 极淡径向光晕，**无椭圆、无线性光带、无气泡/流纹/动画**；`M_Pool_Water` 是节点材质，不靠贴图。
- **牙齿（v3.19）**：`YaziNostril_1` / `YaziNostril_-1` **两个鼻孔已删除**（嘴部不再有黑色鼻孔）。上下牙列共 16 枚（每侧上 4、下 4，左右镜像），改由 `mouth_pts` 轮廓**程序化生成**：`contour_teeth()` 让牙根两端落在上/下嘴缘，牙尖 = 牙根中点 + 边界内法线 ×（局部嘴高 × 长度系数）；嘴角牙齿自然缩小。均为 `add_flat_plate` **单面三角贴片**（法线 −Y、无厚度/无顶面，俯视不见三棱柱顶面）。要调牙，改 `contour_teeth` 的 x 区间 / 长度系数（当前上 `[.022-.105], [.117-.208], [.220-.312], [.322-.371]`，下 `[.012-.095], [.107-.188], [.199-.282], [.293-.352]`），不要恢复散乱手写三角或 `YaziNostril`。
- **嘴唇遮挡（v3.20）**：新增 `YaziLip` 环（`BLOOD_DARK`，`add_ring_plate` 前向带孔挤出 + bevel 0.004，内缘用 `inset_polygon(mouth_pts, 0.014)`），放在 `y=Y2−0.006`、厚 `0.032`——**在最前的上下牙（Y2+0.006 / +0.012）之前**。牙根被环的内缘切掉并由嘴唇盖住，牙只从唇内孔露出；不要再把牙的 front y 提前到嘴唇之前。改唇厚/露牙量调 `inset_polygon(...,0.014)`（越大露牙越少）与 `Y2−0.006`（更负=更前）。相关函数：`add_ring_plate()`、`inset_polygon()`、`YaziLip`。
- **兽足爪**：每趾只 1 个 `FootClaw_*` 单组件**三棱锥**（`add_pyramid_claw(sides=3)`，4 面：3 侧面+底面；顶部尖点、底边水平、硬棱分面）；材质 `STONE`（R=G 白，随 stuff 变色）；6 枚共 24 面，**无 `FootClawTip_*`**。三棱锥的 ring 起点 90° 是刻意保留的顶点朝上/底边水平姿态。
- **打光**：单盏正上方 Sun，无投影；不要加回斜向 key/fill/rim。
- **模型统计基准**：304 对象 / 77 网格 / 8,191 面 / 灯 1 / 相机 4 / 材质 13（v3.19 时为 303 / 76 / 7,687；v3.20 增加 `YaziLip` 环）。

---

## 5. 脚本执行细节（`finalize_textures.py`）

1. `SRC_SPRITE = renders/game_1024.png`、`SRC_PASS = renders/mask_1024.png`。
2. 主图 alpha 外扩 16px@1024 描边（墨色 #1c0a10）→ 裁切 `crop box (94,95..1090,1091) side 996` → 缩到 512 → 写 `MoelotlBloodDeputyStove_north.png`。
3. 材质 pass 的两通道：`channel_resized(0)`（旧 gloss，**不再写入最终 mask**）、`channel_resized(1)`（tint）。
4. **v3.16+**：`tint_ch = g_ch`（不乘主图亮度门控，不阈值化到二值，保留抗锯齿灰度）；`mask_arr` 的 `R=G=B=tint_ch`，`A=sprite alpha`。
5. 同时在 `renders/` 写：`mask_gray_visual.png`（以及同图的 `mask_G_visual` / `mask_R_visual`）、`preview_stuff_tints.png`、`preview_512_dark.png`、`game_outlined_1024.png`。
6. 日志核对（v3.20）：`sprite alpha bbox (15,6,497,506)`；opaque 像素里 mask 白 39.3% / 黑 52.4%；mask alpha == 主图 alpha；mask `R=G=B`。
7. 随后跑 `compose_review_sheet.py` 重出审查板（2400×1250）并覆盖 `.screenshots\BloodFiendFurnace_three_views.png`。

> 注意：`mask_R_visual.png` / `mask_G_visual.png` 在 v3.15 起都是灰度图（不是 R/G 单独通道）；别拿旧含义看。
> `mask_1024.png` 只是中间材质 pass；最终 `_northm` 不要直接拷它。

---

## 6. 当前交付状态（2026-12-16）

- 自动产出基准：**v3.20**，QC-3D 100/100 Grade A，304 对象 / 77 网格 / 8,191 面 / 灯 1 / 相机 4 / 材质 13。
- 最终 `_north.png`：512×512 RGBA，alpha bbox `(15,6,497,506)`，205,117 bytes，SHA-256 `cea6ce077d4d49badecfd46004044eec7e6f39753706ff217d962311e9bd41cc`（v3.20 自动全量生成）。
- 最终 `_northm.png`：512×512 RGBA，黑白灰度（R=G=B），alpha == 主图轮廓，白 39.3% / 黑 52.4%，63,109 bytes，SHA-256 `c2db6373740f000f96fa75217d1c71fb6cb0c7c8c9502b789f1826932d4b3c7d`（牙/鼻孔/唇都在固定色区域，故 mask 仍与 v3.18 完全相同）。
- v3.19 画面：删除 `YaziNostril_1/-1`；牙齿由 `mouth_pts` 轮廓程序化生成 16 枚（每侧上 4 下 4）；面数 7,725→7,687。v3.20：新增前层 `YaziLip` 环（内缘内缩 0.014、`y=Y2−0.006`、厚 0.032），牙根被嘴唇遮住；对象 303→304、网格 76→77、面 7,687→8,191。
- 所有 4 个 1024 视图、mask、预览、审查板均已按 v3.20 重出。

### 历史：用户手工微调与覆盖记录
2026-12-15 17:36:52，用户曾在 v3.18 自动产出后手工微调主图（主要是在图片编辑器里补顶部云纹和爪子的缺边）。其后于 2026-12-16 正式要求改嘴部（删 `YaziNostril`、牙列贴合嘴部轮廓），v3.19 已按源文件全量重渲并用新输出覆盖主图——那次手工像素微调不在当前交付版里（旧版仅在系统临时目录做过备份，不属于工程交付）。
- 以后若再出现“用户手工微调后要求继续迭代”，先备份 `_north.png` 或把手工修改回灌进源再重渲染，避免无意覆盖。
- 若只是写文档，不必（也不应该）重跑渲染/finalize。

---

## 7. 收尾清单（每次改完都过一遍）

- [ ] 已渲染 `game / front / side / top / mask / masktop`，并实际 `read_image` 看过主图、俯视图、正视图
- [ ] 已跑 `finalize_textures.py` 并看日志：512、alpha bbox、mask 白/黑比例
- [ ] 已跑 `compose_review_sheet.py`；审查板脚注版本与当前一致且不溢出
- [ ] 插件 `inspect_scene`：QC 100/A，对象/面数/灯/材质数符合当前基准
- [ ] **补跑 `blender_render preview_still`** 生成新的预览 artifact，确认插件 UI / `project.json → artifacts[0].created` 已刷新（`run_headless` 不会自动做）
- [ ] 验证 mask：RGBA 512、`R=G=B`、alpha == 主图 alpha
- [ ] 同步更新 `README.md` 顶部版本与数字、`Spec\01-血煞炉.md` 末尾 changelog 行、`Spec\02-美术资产清单.md` 的对应行、`Spec\00-总览.md` 的版本串、`compose_review_sheet.py` 的 footer 版本
- [ ] 删除 `render_request.txt`、`__pycache__`、`BloodDeputyStove.blend1`、任何 `_tmp* / _check* / _probe*` 临时图/脚本；清空 `.screenshots\.tmp`、`_face_zoom.png` 等检查残留
- [ ] 如果主图被手工修过：**不要再瞎跑 finalize**；先按 §6 备份/回灌

---

## 8. 常见坑速查

| 症状 | 原因 / 对策 |
|---|---|
| 改了源码但主图没变 | 只跑了 `build_blood_stove.py`；还要跑 `finalize_textures.py` |
| 插件预览图不更新，但 `inspect_scene`/sceneSummary 数字是新的 | `run_headless`/`inspect_scene` 只更新场景数据与摘要，不产生预览成品；还需 `blender_render preview_still`（见 §3.1） |
| 插件每次 preview 都很慢/把视角全重渲染 | `render_request.txt` 没删 |
| mask 顶部纹样碎裂、兽面边缘毛糙 | `ink_gate` 亮度门控所致（v3.16 已删）；不要再加回 |
| mask 里兽面是一块黑 | 它是固定色（CARVED/BONE 等），黑=不随 stuff 染色，正常；不是丢了细节 |
| 以为是红色就代表染色 | CutoutComplex：**R 管 `_Color`（stuff 色），G 管 `_ColorTwo`（本 def 白）**，没有光泽通道；黑白灰度就够用 |
| 顶部云雷纹/饕餮纹描边断续 | Freestyle 对细弯管断线；用 `CAVITY` 墨色底衬（半径 +0.0065、低 0.008、zline=Z_RIM1+0.030），并放大 `view_top_1024.png` 检查 |
| 左右侧 taotie 出现灰色重影/越界 | 侧边旋转写反（v+ 朝内）；右 `-π/2`、左 `+π/2` 让 v+ 朝外 |
| 爪不随建材变色 | 爪材质必须是 tint=1 的 `STONE`；不能是固定 `BONE`/`IRON` |
| 爪/牙顶面从俯视能看到奇怪面 | 牙是单面 `add_flat_plate`；爪是单组件三棱锥，不要恢复多组件或棱柱 |
| 水面有椭圆/亮带/流动 | 已按用户要求全部删除；只留平滑低对比渐变 + 极淡光晕，静态 |
| 打光出侧向阴影 | 只留 `LGT_Top`（(0,0,-1)、use_shadow=False）+ 中性世界底光；关 eevee shadows/raytracing |
| `finalize` 覆盖手工修改 | 先备份 `_north.png`，或把手工修改吸收回源后再生成 |

---

## 9. 版本线（便于回溯）

| 版本 | 要点 |
|---|---|
| v1–v2 | 去铭牌/尖刺/血手、薄壁、兽面改哑光刻石、去青铜 |
| v3 / v3.1 | 静态血池→八边形贴合内壁；删眼睛 |
| v3.2–v3.3 | 取消椭圆高光→取消线性光带→低对比渐变 + 极淡光晕 |
| v3.4–v3.5 | 水面降 0.048；尖牙改单面贴片；四边 RimRune→饕餮纹；BloodCrack 全删 |
| v3.6–v3.8 | 云雷纹改位到饕餮纹两侧；饕餮纹改材料色；按拓片重绘加密 |
| v3.9 | 正上方垂直单灯、无投影；炉沿纹样用可染刻石 |
| v3.13–v3.14 | 兽足爪变单组件三棱锥；材质 BONE→STONE，随材料变色 |
| v3.15–v3.16 | mask 改黑白灰度（R/G/B 同值）；移除亮度门控，精度恢复；兽面黑块为固定色语义 |
| v3.17–v3.18 | 墨色底衬补描边；抬高/加宽底衬、修正左右 taotie 朝向，四侧描边完整 |
| v3.19 | 删 `YaziNostril`；上下牙列由 `mouth_pts` 嘴轮廓程序化生成 16 枚；面数 7,725→7,687；覆盖 v3.18 后用户的手工像素微调（见 §6） |
| v3.20 | 新增最前层 `YaziLip` 环形嘴唇（内缩 0.014、`y=Y2−0.006`、厚 0.032）：牙根被唇遮住，只从内孔露出；304 对象 / 77 网格 / 8,191 面 |

> 更新本文件时：只需在 §9 加一行、§6 更新状态；**不要为了写文档去重跑 finalize**（会覆盖当前交付版）。
