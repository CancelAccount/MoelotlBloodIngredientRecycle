# 血煞炉 · 红焰（PSD 精修 + 1.7 动态辉光 Shader）

> **当前流程（2026-12-16 起）**：游戏贴图只保留用户 Photoshop 精修后的无外发光剪影；外发光不再烘进 PNG，而是由 RimWorld 1.7 的 GLSL `ShaderDef` **每个片元实时做邻域 alpha 扩散**并叠加时间驱动的呼吸/闪烁。

## 当前生效文件

| 文件 | 说明 |
|---|---|
| `1.7/Textures/Moelotl_Glow/MoelotlBloodStove_Glow_Red.png` | **接入贴图**：512×512 RGBA straight-alpha。RGB 全画布恒为深血红 `#C5020C`，alpha=PSD 的焰形遮罩；**无任何外发光** |
| `1.7/Shaders/MoelotlBloodFlameGlow.frag.glsl` | 1.7 GLSL 450 动态辉光片元 shader（7 圈 × 8 方向邻域 alpha 扩散 + 呼吸/闪烁） |
| `1.7/Defs/ShaderDefs/MoelotlBloodFlameGlow.xml` | `ShaderDef`：`Mote.vert.glsl` + 自定义片元，`blendMode=Additive`、`depthWrite=false`、`renderQueue=3151` |
| `1.7/Defs/ShaderTypeDefs/MoelotlBloodFlameGlow.xml` | `ShaderTypeDef`：`shaderPath=Map/MoelotlBloodFlameGlow`（末段 = ShaderDef defName） |
| `1.7/Source/.../AlchemyStove/Patch_AlchemyStoveGlow.cs` | 用 `ShaderTypeDef` 构造 `Graphic_Single`；每帧写 `_GameSeconds`；缺失时回退 `MoteGlow` / 原版火焰 |
| `ArtSource/BloodStoveGlow/MoelotlBloodStove_Glow_Red_no_glow.psd` | **美术主源**：用户 Photoshop 精修版（文件名沿用初稿；单层 + disabled OuterGlow，透明底） |
| `ArtSource/BloodStoveGlow/export_psd.py` | 从 PSD 合并预览导出 straight-alpha 无发光贴图（RGB 常量化 + alpha 遮罩） |
| `ArtSource/BloodStoveGlow/preview_shader_glow.py` | 按 shader 同一组参数做 CPU 预览（不是游戏渲染器） |
| `ArtSource/BloodStoveGlow/previews/` | 无发光剪影 / alpha mask / shader 模拟预览 |

## 美术源（PSD）现状

- 用户已在 Photoshop 中重绘成更复杂的旋卷焰形，主体色 **`#C5020C` (197, 2, 12)**；`OuterGlow` 图层样式已被用户**关闭**（`has_effects=False`，合并不含光晕）。PSD 的图层名仍是初稿时的 `FLAME - pure #FF2C20 (no glow)`，仅名字陈旧；实际像素色以 PSD 为准。`Alpha 1` 是额外 alpha 通道，不影响导出。
- PSD 的透明像素 RGB 是白色 (255,255,255,0)，**不能直接丢弃 alpha 转 RGB**。`export_psd.py` 从 PSD 合并预览取 alpha，RGB 全画布统一填主体色，得到干净的无光晕 straight-alpha 贴图（当前 alpha：0..255，非零 44,621 像素，包围盒 80,71–437,416，四边 alpha=0）。

## 动态辉光 Shader 参数

- 逻辑等效于 shader 中 `MaterialUniforms`（详见 [MoelotlBloodFlameGlow.frag.glsl](E:/steam/steamapps/common/RimWorld/Mods/MoelotlBloodIngredientRecycle/1.7/Shaders/MoelotlBloodFlameGlow.frag.glsl)）：

| uniform / 常量 | 值 | 含义 |
|---|---|---|
| `_GlowColor` | `(1, 0, 0, 1)` 纯红 | 光晕颜色（对齐用户此前 PSD OuterGlow 的纯红） |
| `_GlowStrength` | `1.35` | 光晕总强度（2026-12-16 由 1.0 提高，配合外圈加宽，光晕更厚） |
| `_GlowRadius` | `1.0` | 半径缩放 |
| `_GlowFlicker` | `0.15` | 闪烁幅度（±15% 以内） |
| `_GameSeconds` | `Time.time`，C# 每帧写入 | 动态时间源 |
| 采样环半径（512 texel） | `3, 7, 12, 20, 32, 46, 62` | 7 圈 × 8 方向（相邻环半格错相），共 56 次邻域 alpha 采样 |
| 环权重 | `0.045, 0.100, 0.150, 0.170, 0.170, 0.160, 0.140` | 2026-12-16 由 5 圈（最外 28 texel）改为 7 圈，压低内圈、加长外圈以加厚外发光，对齐萌螈本体炉火光晕的扩散宽度 |

- 时间项：`breathe = 1 + 0.045·sin(1.45t)`（半径轻微伸缩）；`pulse = 1 + 0.15·(0.60·sin(2.35t) + 0.40·sin(5.90t+1.7))`（强度不规则明暗）。只作用于焰形外的 halo（乘 `1-alpha`），焰身保持干净深血红。
- 输出 `outColor = vec4(clamp(emission,0,1), 1.0)`；切到 `Additive` 混合（`SrcAlpha/One`）时 alpha=1 等价于把 RGB 加到场景。**这是和普通透明贴图不同的点**：勿把 alpha 当透明度输出两层相乘。
- 1.7 坑：循环内必须用 `textureLod(_MainTex, uv, 0.0)` 且手动 `uv * _MainTex_ST.zw + _MainTex_ST.xy`（Waylith 默认 `flipTextureST=true`，顶点 shader 是 `Mote.vert.glsl`，与内置 MoteGlow 同一套输入）。`Mote.vert.glsl` 的 vColor 本 shader 未使用。
- 回归参考：`KiiroGumOutline.frag.glsl` 的邻域扩散/循环采样与 `ShaderDefRegistry` 注册方式。

## C# 接入与回退

- [Patch_AlchemyStoveGlow.cs](E:/steam/steamapps/common/RimWorld/Mods/MoelotlBloodIngredientRecycle/1.7/Source/MoelotlBloodIngredientRecycle/AlchemyStove/Patch_AlchemyStoveGlow.cs)：
  1. `DefDatabase<ShaderDef>.GetNamedSilentFail("MoelotlBloodFlameGlow")` + `Waylith.Rendering.ShaderRegistry.TryResolve` 确认 Waylith 已注册 GLSL 后，取同名 `ShaderTypeDef` 构造 `Graphic_Single`；`csproj` 新增 `Waylith.dll` 引用。
  2. 首次构造时 `mat.SetColor("_GlowColor", …)` 等写入 4 个 uniform；`Prefix` 每帧 `mat.SetFloat("_GameSeconds", Time.time)`。
  3. **自定义 shader 不可用** → 回退内置 `ShaderTypeDefOf.MoteGlow`（贴图为无光晕剪影，仍显示深红焰形，只是没有动态外发光；只警告一次）。
  4. **贴图缺失** → 回退原版炉火（原有行为保留）。
- 不再需要 `Patch_AlchemyStoveGlow` 里的「静态 MoteGlow + 烘焙光晕」路径：`MoteGlow` 只作为无光晕回退。

## 预览与校验

- `previews/flame_alpha_mask_512.png`：PSD 导出的 alpha 遮罩；`previews/flame_silhouette_on_black_512.png`：无发光剪影。
- `previews/shader_glow_on_scene_512.png` / `shader_glow_on_black_512.png`：`preview_shader_glow.py` 对 shader **同一组参数**的 CPU 模拟（t=0.0）；`shader_glow_phases.png`：0.0/0.9/1.8 s 三相位；`shader_glow_game_sizes.png`：96/64 px。
- 已做的静态校验（2026-12-16）：
  - `dotnet build -c Release`：**0 警告 0 错误**（Release 输出 1.7/Assemblies/MoelotlBloodIngredientRecycle.dll）。
  - 调 Waylith `ShaderSourceLoader.CreateMaterialLayout`：`HasErrors=False`，8 个 uniform（`_Color/_Color2/_MainTex_ST/_GlowColor/_GlowStrength/_GlowRadius/_GlowFlicker/_GameSeconds`）全部解析，`@default` 已识别。
  - 调 `Waylith.Rendering.RuntimeShaderCompiler.Compile(GLSL, Fragment)`：**成功生成 SPIR-V 6276 bytes**；`StageInterfaceErrors(Mote.vert.glsl, 本片元)` 为空。
  - CPU 模拟预览检查通过；**尚未进入游戏实机截图验证**（未启动 RimWorld），因此若实机光晕观感有偏差，先调 `Patch_AlchemyStoveGlow.cs` 的 `GlowColor / GlowStrength / GlowRadius / GlowFlicker` 常量或 GLSL 环权重/半径。

## 重新生成

```powershell
python ArtSource\BloodStoveGlow\export_psd.py       # 需要 Pillow + numpy + psd-tools；从当前 PSD 导出无光晕直通 alpha 贴图
python ArtSource\BloodStoveGlow\preview_shader_glow.py  # Pillow + numpy；刷新 shader 预览图
```

- `export_psd.py` 会强制检查 PSD 所有图层效果均已关闭；若你在 PS 里重新打开 OuterGlow，它会拒绝导出，请先在 PSD 中关掉。
- 改颜色/强度：优先改 `Patch_AlchemyStoveGlow.cs` 中的 `GlowColor/GlowStrength/GlowRadius/GlowFlicker`。改扩散范围/形态：改 `MoelotlBloodFlameGlow.frag.glsl` 的环半径/权重，并同步 `preview_shader_glow.py` 预览。
- PSD 轮廓本身由用户手工维护；导出贴图每改一次 PSD 重跑一次 `export_psd.py` 即可，不需要重新编译 C#（除非改 C# / shader）。

## 初稿工具（仅存档，勿对当前资产运行）

`MoelotlBloodStove_Glow_Red.svg`、`build_glow.py`、`make_psd.py` 是 2026-12-16 早前「程序化生成的 7 股焰脉树 + 烘焙三层高斯外发光 / 无光初稿 PSD」阶段的旧工具，**与当前用户精修的 PSD 轮廓、颜色、动态 shader 流程不同**。再次运行它们会覆盖当前最终贴图/PSD（`build_glow.py` 覆盖 PNG 并写旧形状+静态光晕；`make_psd.py` 覆盖 PSD）。仅保留作溯源，不要在现有资产上执行。
