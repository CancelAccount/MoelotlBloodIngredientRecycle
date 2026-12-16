# 血雾 Fleck · 程序化动态噪声 Shader

血煞炉装填时由 `JobDriver_FillBloodDeputyStove` 调 `FleckMaker.Static(... Moelotl_CorruptedFuelMist)` 抛出的血红雾团。之前借用 `AFE_Item/Axolotl_BloodIngredient`，2026-12-16 起改成 **RimWorld 1.7 GLSL 自定义 ShaderDef `MoelotlBloodMist`**，雾团的形状/颜色/翻涌全部实时计算，没有动画帧贴图。

## 文件

| 文件 | 说明 |
|---|---|
| `1.7/Shaders/MoelotlBloodMist.frag.glsl` | 程序化血雾片元：径向遮罩 × 3 层 FBM 域扭曲湍流 + 时间演化 |
| `1.7/Defs/ShaderDefs/MoelotlBloodMist.xml` | `ShaderDef`：`Mote.vert.glsl` + 本片元，`transparent=true`、`depthWrite=false`、`renderQueue=3150`（与内置 `TransparentPostLight` 同档） |
| `1.7/Defs/ShaderTypeDefs/MoelotlBloodMist.xml` | `ShaderTypeDef`：`shaderPath=Map/MoelotlBloodMist`（末段=ShaderDef defName） |
| `1.7/Defs/FleckDef/MoelotlCorruptedFuel.xml` | `Moelotl_CorruptedFuelMist`：`texPath=Moelotl_Fleck/MoelotlBloodMist`、`shaderType=MoelotlBloodMist`；保留 `renderInstanced=true`、`solidTime=0`、`fadeOutTime=0.5` |
| `1.7/Textures/Moelotl_Fleck/MoelotlBloodMist.png` | **只是 256×256 径向软遮罩**：RGB 全画布恒 `#7E0C18` (126,12,24)，alpha=(1-r)^1.15（椭圆 rx=0.93, ry=0.87）；无噪声、无动画帧。也可作为 `TransparentPostLight` 静态兜底 |
| `ArtSource/BloodMist/build_mask.py` | 生成上述 256×256 径向遮罩（Pillow+numpy） |
| `ArtSource/BloodMist/preview_mist_shader.py` | 按 GLSL 同一公式做 CPU 预览（含 Fleck 0.5s 淡出近似），非游戏渲染器 |
| `ArtSource/BloodMist/previews/` | `mist_shader_hero_512.png`、`mist_shader_phases_1024.png`（0/0.15/0.30/0.45s）、`mist_shader_on_light_1024.png` |
| `.screenshots/MoelotlBloodMist_preview.png` | 512 主预览（age≈0.04s） |

## Shader 计算

- `tex = texture(_MainTex, uv)`；`mask = tex.a`（`uv = vUv * _MainTex_ST.zw + _MainTex_ST.xy`，与 `TransparentPostLight.frag.glsl` 相同的 ST 变换；顶点用 `Mote.vert.glsl`）。
- 颜色输入 `tex.rgb` 是恒定暗血红 `#7E0C18`，alpha 是径向衰减；Fleck 层不烘任何噪声或时间。
- **3 层值噪声 FBM（每层 4 octave）**：
  - `wa = fbm(q*3.0 + (1.7, -t*0.20)) - 0.5`
  - `wb = fbm(q*3.2 + (-4.1, 9.3 - t*0.30)) - 0.5`
  - `warped = (q.x*4.8 + wa*1.2, q.y*4.8 + wb*1.2 - t*0.40)`，`n = fbm(warped)`；`wisp = fbm((q.x*8.5+13.7+t*0.35, q.y*8.5+4.2-t*0.55))`
  - `q` 是以画布中心为原点的 UV 先按 `0.22*t` 旋转，再 `q.y -= 0.10*t` 上移；t = `_GameSeconds`。
- **湍流/密度**：`turb = clamp(1 - |n-0.48|*3.3, 0, 1)`；`density = mask*(0.15+0.85*turb)*(0.70+0.30*wisp)`；`alpha = clamp(density*1.2, 0, 0.95)`。浓处更实、暗口袋更透、边缘平滑归零。
- **颜色**：`hi = smoothstep(0.22, 0.80, 1 - turb*0.5)`；`rgb = clamp(tex.rgb*(0.55+0.90*hi) + (0.06,0.015,0.015)*hi, 0, 1)`。
- **淡出**：`outColor = clamp(vec4(rgb,alpha) * tint * vColor, 0,1)`。`vColor.a` 随 Fleck `fadeOutTime=0.5` 衰减，必须乘；否则会硬切。`tint` 在 `#ifdef INSTANCED` 里取 `vInstColor`，否则取 `u._Color`（`renderInstanced=true`，与内置 `TransparentPostLight` 同款 `InstanceTransforms.glsl`/`InstanceColors.glsl` include）。
- **时间**：`_GameSeconds` 来自引擎 `Shader.SetGlobalFloat(ShaderPropertyIDs.GameSeconds, TicksGame.TicksToSeconds())`（已从 Assembly-CSharp `TickManager` 反编译确认）；与内置 `MoteGlowFlicker` 同源全局 uniform，不需要 C# 每帧写。游戏暂停时 Fleck 的淡出/时间也随游戏时钟暂停。
- 混合：ShaderDef 的 `<transparent>true</transparent>` → `BlendState.Alpha`（SrcAlpha / OneMinusSrcAlpha），`depthWrite=false`，`renderQueue=3150`，与原来的 `TransparentPostLight` 同一 alpha 混合家族；不会被场景光再染色。

## 校验（2026-12-16）

- Waylith `ShaderSourceLoader.CreateMaterialLayout("MoelotlBloodMist.frag.glsl")`：`HasErrors=False`，`UniformSize=48`；uniform：`_Color:Vector4=default`、`_MainTex_ST:TextureST=default`、`_GameSeconds:Float`；texture slot：`_MainTex`。
- `StageInterfaceErrors("Mote.vert.glsl", "MoelotlBloodMist.frag.glsl")`：0 个错误。
- `RuntimeShaderCompiler.Compile(GLSL, Fragment)`：**成功生成 10308 byte SPIR-V**；`#define INSTANCED 1` 分支另测 **10344 byte**，均无错误。
- `dotnet build -c Release`（模组 C#）仍 0 警告 0 错误。
- CPU 模拟预览（`preview_mist_shader.py`）显示：alpha 最大约 0.83（age=0.04 乘 fade 后），随时间淡出；颜色暗血红→密集处鲜红。
- **尚未进入游戏实机截图验证**。

## 重新生成

```powershell
python ArtSource\BloodMist\build_mask.py        # 生成 256x256 径向遮罩
python ArtSource\BloodMist\preview_mist_shader.py  # 生成同名 shader 参数的 CPU 预览
```

`build_mask.py` 只覆盖 256×256 遮罩 PNG；`preview_mist_shader.py` 只写预览。改观感先调 `1.7/Shaders/MoelotlBloodMist.frag.glsl`（噪声尺度、`turb` 系数、密度/alpha、颜色），并同步 `preview_mist_shader.py` 的常数再看预览。
