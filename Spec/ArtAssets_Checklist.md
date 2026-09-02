# 美术资产清单（贴图绘制任务）

> 本模组当前 **全部 4 处贴图均借用依赖模组**（萌螈本体 / 派系扩展），需逐一替换为独立贴图。
> 统一规格：透明背景 PNG。
> 绘制完成后只改 XML 的 `<texPath>` 即可生效，**无需重新编译**。

---

## 1. 血煞炉建筑—— 需 2 张图（主图 + mask）

| 项目 | 内容 |
|---|---|
| 引用位置 | `1.6/Defs/ThingDef_Building/MoelotlBloodDeputyStove.xml` graphicData |
| 当前借用 | `Axolotl_Buildings/DeputyStove_Neolithic/DeputyStove_Neolithic`（萌螈本体·返魂炉） |
| 建议路径 | `1.6/Textures/Moelotl_Buildings/MoelotlBloodDeputyStove.png`（主图） |
| 数量 | 主图 1 张（512×512）+ mask 1 张（512×512） |
| shader | `CutoutComplex`（已在 def 配置）—— 支持**局部随材料染色** |

### 主图绘制要点

以返魂炉造型为基础做**血色系差异**：中央睚眦纹、饰以血手等、多尖刺等锐利凶残意象。

**关键**：需要随材料变色的区域（炉身石料）画成**白色/浅灰**（因为会被 stuff 颜色整体乘色）；希望固定不变的细节（血纹、火光、装饰）画实际颜色。

### mask 绘制要点（`MoelotlBloodDeputyStove_north_m.png`）

⚠️ **命名必须是 `_north_m` 后缀**：`Graphic_Multi` 只查找 `xxx_north_m/_east_m/_south_m/_west_m`，**不回退无后缀 `_m`**（与 `Graphic_Single` 不同）。

mask 通道约定（CutoutComplex）：

| 通道 | 含义 | 血煞炉用法 |
|---|---|---|
| **R** | 高光/光泽强度 | 需要反光亮的区域涂白 |
| **G** | **材料染色遮罩** | 想随材料变色的区域涂**白**；固定不变色的区域涂**黑** |
| B | 未使用 | 随意 |

即：mask 的 G 通道 = 主图「白色区域」的映射，两者必须**逐像素对应**。

---

## 2. 红色火焰特效

| 项目 | 内容 |
|---|---|
| 引用位置 | 代码 `Patch_AlchemyStoveGlow.cs`（Harmony prefix 替换主炉 `DrawStoveGlow` 绘制） |
| 触发条件 | 主炉已连接血煞炉（`GetBloodStoveCount > 0`）时，主炉燃烧火焰显示为红色 |
| 建议路径 | `1.6/Textures/Moelotl_Glow/MoelotlBloodStove_Glow_Red.png` |
| 数量 | 1 张（512×512） |
| 参考原图 | `Axolotl_Buildings/AlchemyStove_Neolithic/AlchemyStove_Neolithic_Glow`（萌螈主炉火焰，白黄色） |

### 绘制要点

- 造型：火焰标志/炉火图标，与萌螈原版火焰轮廓一致或风格相近（画在 512×512 画布中央）。
- 颜色：**红色系火焰**（亮红→暗红渐变，内焰近白/橙红亦可，整体红色调）。
- shader 为 `MoteGlow`（自发光），贴图颜色即显示颜色，**不需要画阴影**。
- 绘制尺寸 `(1.5, 1.5)`，绘制点在主炉上方高空（`y+10`），无需考虑地面透视。

---

## 3. 腐蚀肉糜

| 项目 | 内容 |
|---|---|
| 引用位置 | `1.6/Defs/ThingDef/MoelotlCorruptedMeatPaste.xml` L36 |
| 当前借用 | `AFE_Item/Axolotl_BloodIngredient`（派系扩展·腐蚀肉块） |
| 建议路径 | `1.6/Textures/Moelotl_Item/MoelotlCorruptedMeatPaste_0.png` / `_1` / `_2` |
| 数量 | 1 张（256×256）；可选 3 张（`_0` ~ `_2`） |
| 绘制要点 | 糊状肉糜团，暗红偏紫、带黏液光泽 |

**技术说明**：def 用 `Graphic_StackCount`。
- 后缀同样从 `_0` 起（0 基）：`_0`=1 份、`_1`=中间量、`_2`=满堆。

---

## 4. 翻江酊

| 项目 | 内容 |
|---|---|
| 引用位置 | `1.6/Defs/ThingDef/MoelotlEmetic.xml` graphicData |
| 当前借用 | `AFE_Item/Axolotl_CrimsonBloodPill`（派系扩展·赤血丹） |
| 建议路径 | `1.6/Textures/Moelotl_Item/MoelotlEmetic_0.png` / `_1` / `_2` |
| 数量 | 3 张（256×256） |
| 绘制要点 | 容器中盛放暗紫色药液，容器数量随堆叠增加（1 份 → 中间 → 满堆） |

**技术说明**：def 已改 `Graphic_StackCount`，按堆叠数切换贴图。
- **后缀从 `_0` 起**（0 基）：`_0`=1 份、`_1`=中间量、`_2`=满堆（stackLimit），引擎按堆叠数自动切换。
- 命名规则：`Graphic_Collection` 取文件夹内所有非 mask 贴图按**字母序**作为档位，`_0 < _1 < _2` 顺序正确（与原版 Steel_0/1/2/3 同约定）。

---

## 5. 血雾特效 Fleck

| 项目 | 内容 |
|---|---|
| 引用位置 | `1.6/Defs/FleckDef/MoelotlCorruptedFuel.xml` L8 |
| defName | `Moelotl_CorruptedFuelMist` |
| 当前借用 | `AFE_Item/Axolotl_BloodIngredient`（物品图当特效，违和） |
| 建议路径 | `1.6/Textures/Moelotl_Fleck/MoelotlBloodMist.png` |
| 数量 | 1 张（256×256） |
| 绘制要点 | **柔和边缘的血红雾团**：透明度由中心向外渐隐、无硬边；不用画成具体形状，扩散感即可 |

**技术说明**：
- shader 为 `TransparentPostLight`，会被游戏光照染色，绘制时用中性红即可。
- FleckDef 配置 `solidTime=0` + `fadeOutTime=0.5`，播放 0.5 秒自动淡出，**贴图不需要自带动画帧**。

---

## 绘制完成后的替换清单

只改 XML 的 `<texPath>`，无需重新编译：

| 文件 | 行 | 改为 |
|---|---|---|
| `MoelotlBloodDeputyStove.xml` | graphicData | `Moelotl_Buildings/MoelotlBloodDeputyStove`（已改 ✓） |
| 红色火焰（代码引用） | `Patch_AlchemyStoveGlow.cs` | `Moelotl_Glow/MoelotlBloodStove_Glow_Red`（已改 ✓） |
| `MoelotlEmetic.xml` | graphicData | `Moelotl_Item/MoelotlEmetic` + `Graphic_StackCount`（已改 ✓） |
| `MoelotlCorruptedMeatPaste.xml` | L36 | `Moelotl_Item/MoelotlCorruptedMeatPaste`（StackCount） |
| `MoelotlCorruptedFuel.xml` | L8 | `Moelotl_Fleck/MoelotlBloodMist` |

> 注意：texPath 不含扩展名、不含 `Textures/` 前缀（引擎自动查找）。

---

## 建议绘制顺序

1. **红色火焰** + **血雾** —— 差异感受最直接、工作量最小
2. **血煞炉主图 + mask** —— 核心建筑辨识度（注意 mask 命名 `_north_m`、G 通道染色）
3. **腐蚀肉糜** —— 与原料形态区分
4. **翻江酊** —— 低频物品，最后处理
