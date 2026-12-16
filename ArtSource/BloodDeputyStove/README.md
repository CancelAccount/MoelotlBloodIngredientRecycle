# 血煞炉美术源 · Blood Fiend Furnace Art Source

状态：✅ **v3.20 修订（2026-12-16）**

- **v3.20**：**修正嘴唇对牙的遮挡关系** — 新增镜头最前的 `YaziLip` 环形嘴唇（`BLOOD_DARK`，`add_ring_plate` 前面带孔挤出，内缘沿 `mouth_pts` 向内 0.014，`y=Y2−0.006` 厚 0.032），把上下牙根的根部压在嘴唇后面：牙只从嘴唇内孔露出，不再盖在嘴唇轮廓上。面数 7,687→8,191，对象 303→304（+`YaziLip` 网格），网格 76→77，灯 1、材质 13，QC-3D 100/100 Grade A。
- **v3.19**：**嘴部调整** — 删除 `YaziNostril_1` / `YaziNostril_-1` 两个鼻孔；上下牙列改由 `mouth_pts` 嘴部轮廓**程序化生成**：每侧上排 4 枚、下排 4 枚（左右镜像共 16 枚），牙根沿轮廓上/下边界落位，牙尖沿边界的内法线方向、长度按局部嘴高缩放（嘴角的牙变小，无重牙）。替换原 14 枚手写三角（含下方中央重复的 2 个对象）。对象 303→303（−2 鼻孔、+2 牙；网格 76 不变）、面数 7,725→7,687、灯 1、材质 13，QC-3D 100/100 Grade A。
- **v3.18**：**描边可见度修复** — v3.17 的墨色底衬只大 `0.0035` 且仅低 `0.004`，俯视时其大半被主线条/表面吞掉，部分边只剩抗锯齿虚边；现将整组炉沿纹样抬到 `zline=Z_RIM1+0.030`，底衬改为 `radius+0.0065`、低 `0.008`，主线条上表面仍比底衬高约 0.0015（不遮挡可染主体），四侧描边现在完整约 1.8px。同时纠正左/右两侧饕餮纹的朝向（原先 v+ 朝内、 horns 压到 PitCollar 顶部产生残影；现统一朝外）。主图+mask、染色预览重输出；对象 303、面 7,725、灯 1、材质 13、QC-3D 100/100 Grade A 不变。
- **v3.17**：**顶部纹样描边补全** — Freestyle 对极细弯管轮廓有断线；为四边饕餮纹 84 条、云雷纹 24 条（共 108 条）曲线各加一条 `CAVITY` 墨色底衬 `RimTaotieInk_*` / `RimCloudThunderInk_*`（半径 +0.0035、`zline−0.004`，略低于染色主线条），使每条线有连续清晰的黑边。主线条仍为 `M_Carved_Tintable`、可随 stuff 染色；墨色底衬是固定色，因此在 mask 中顶部饕餮纹/云雷纹也恢复完整清晰。对象 195→303（网格 76 不变），面数 7,725、灯 1、材质 13 不变；可染覆盖 44.9%→40.0%、固定 52.2%；QC-3D 100/100 Grade A。主图+mask、染色预览、审查板已重出。
- **v3.16**：**遮罩精度修复** — `finalize_textures.py` 不再把 1024 材质 pass 的染色区域乘以主图亮度门控 `ink_gate`（该门控把炉沿饕餮纹/云雷纹的 tint 切成碎片，并让固定色兽面的轮廓锯齿化）。黑白 `_northm.png` 现在直接取 1024 材质 pass 的 G（tint）通道→512 抗锯齿缩放：炉沿回纹/云雷纹整片完整白色、边界平滑；白色可染区 41.4%→44.9%，固定 51.4%。正面兽面/口内/牙齿是**固定色材质**，因此在 mask 中本来就是一块完整黑色区域（只表示“不随 stuff 染色”，不是艺术细节的复制）。对象 195 / 面 7,725 / 灯 1 / 材质 13 不变，QC-3D 100/100 Grade A。
- **v3.15**：**遮罩纠正为黑白灰度** — 复核本机 RimWorld 1.7 `Data/Core/Shaders/Map/CutoutComplex.frag.glsl`：`mask.R` 乘 `_Color`（有 stuff 时为建材色）、`mask.G` 乘 `_ColorTwo`（本建筑未设，默认白），shader **没有光泽通道**；此前“R=光泽、G=染色”的记述有误。`finalize_textures.py` 现在输出纯黑白灰度的 `_northm.png`：白（R=G=B）＝可随 stuff 染色（石料/爪/饕餮纹/云雷纹），黑＝固定色，A＝与主图同轮廓（MaskGate 用 alpha 门控）；单一灰度即可，不需要红绿分色。对象 195 / 面 7,725 / 灯 1 / 材质 13 不变，QC-3D 100/100 Grade A。
- **v3.14**：**修复爪子染色遮罩** — 兽足单组件三棱锥爪的材质由固定骨色 `BONE` 改为可染色石料 `STONE`（`M_Stone_Tintable`，`tint=1.0`，mask G=白）；6 枚 `FootClaw_*` 现在随 stuff 材料色变化；`renders/preview_stuff_tints.png` 已重输出验证四建材染色。对象 195、面 7,725、灯 1、材质 13 不变，QC-3D 100/100 Grade A。
- **v3.13**：**兽足爪改为单组件三棱锥** — 不再使用「深铁爪基 + 骨色爪尖」两个组合；每趾只保留 1 个 `FootClaw_*` 对象，为一个整体**骨色三棱锥**（`add_pyramid_claw(..., sides=3)`：3 个三角侧面 + 1 个三角底面 = 4 面；顶部尖点 + 底边水平）。每只前足 3 枚、共 **6 枚** 单组件爪；移除 6 枚 `FootClawTip_*`。对象 201→195（网格 82→76），面数 7,785→7,725，灯 1、材质 13 不变，QC-3D 100/100 Grade A。
- **v3.12**：**爪尖露出修复** — 六棱锥爪基/爪尖绕爪轴向滚转 30°（环起点 90°→120°），截面变为平顶平底，底边/底面水平；并把铁基座长度 `.30→.18`（骨尖仍 `.16`），使爪基与爪尖约各占一半可见长度，骨色爪尖不再被铁爪基遮住。对象 201、灯 1、材质 13、总面数 7,785 均不变，QC-3D 100/100 Grade A。
- **v3.11**：**四棱锥改六棱锥** — 按反馈，四棱锥的侧线会被直接渲染看到；`add_pyramid_claw` 改为六边形截面（`sides=6`，6 个三角侧面 + 正六边形底面，每枚 7 面，12 枚共 84 面），保留硬棱分面与尖锋、爪宽略收窄。面数 7,761→7,785，对象 201 / 灯 1 / 材质 13 不变，QC-3D 100/100 Grade A。
- **v3.10**：**兽足爪由圆锥改四棱锥** — 新增 `add_pyramid_claw`（菱形截面四棱锥：4 个三角侧面 + 底面）；前足 6 枚 `FootClaw_*` 深铁爪与 6 枚 `FootClawTip_*` 骨色爪尖全部由旧 `add_cone` 圆锥改为四棱锥（12 个锥，各 5 面，共 60 面），以硬折棱线/分面高光强调锋利。旧 `add_cone` 已移除。对象 201 / 灯 1 / 材质 13 不变，面数 7,839→7,761，QC-3D 100/100 Grade A。
- **v3.9**：**打光改为正上方垂直、无投影** — 删除 `LGT_Key` / `LGT_Fill` / `LGT_Rim` 三盏斜向灯，只保留单盏 `LGT_Top`（direction `(0,0,-1)`、energy 2.0、angle 1°、`use_shadow=False`）；世界底光改为中性近白 `(1.0,0.985,0.965) × 0.40`（无方向）；并关闭可用的 EEVEE `use_gtao` / `use_shadows` / `use_raytracing`，避免烘焙侧向阴影与环世界光照系统冲突。为在平打光下保持纹样可读，炉沿**饕餮纹 + 云雷纹改用可染色刻石 `M_Carved_Tintable`**（与 `M_Carved_Stone` 同三阶色，但 `tint=1.0`、mask G=白，仍随 stuff 材料色，不是固定红）。灯 3→1，对象 203→201，材质 12→13。
- **v3.8**：**按用户新参考图（兽面纹拓片）重绘加密饕餮纹** — 以方折回旋、厚重卷曲为要点：额头菱形冠、鼻梁脊与菱形鼻、大方折双线内卷角、重眉、方目圆瞳、耳侧卷、腮部回卷、三角獠牙、下爪回卷、鼻侧小涡旋；单枚 21 条曲线 + 2 枚圆瞳（四枚共 92 个 `RimTaotie_*` 对象）。云雷纹整体略外移（中心 0.300/0.530/0.760 → 0.318/0.548/0.778）为更宽的兽面让位；饕餮纹与云雷纹全部仍用可染色石料 `STONE`。
- **v3.7**：**纠正云雷纹位置 + 饕餮纹改材料色** — 撤回 v3.6 放在正面石面的云雷纹柱、竖框及 `build_cloud_thunder_friezes`；改为在**四边饕餮纹的左右两侧**各排 3 组方形回旋雷纹（`RimCloudThunder_<tag>_<L|R>_<0..2>`，每边 6 组、全炉 24 条）。**饕餮纹（线条与圆瞳）以及云雷纹全部改用可染色石料 `STONE`**（mask G=白，随 stuff 颜色），不再使用固定红色 `RUNE`。
- **v3.6**（已由 v3.7 纠正）：曾把云雷纹加在正面兽面左右石面；正确位置是四边饕餮纹的两侧。
- **v3.5**：**四边 `RimRune` 改为饕餮纹** — 每边一枚对称兽面纹，由鼻梁中轴、菱形鼻、六边形大眼+圆瞳、眉线、C 形卷角、下颌卷线与三角獠牙组成（`RimTaotie_*` 曲线/圆点，仍用 `M_Rune_BloodGlow` 发光红）。按确认“正面兽像不留眼睛，饕餮纹保留”，**仅炉沿纹样带眼睛，中央石雕兽面仍无眼**。**`BloodCrack` 全部删除**（两侧共 8 条血裂纹对象已移除）。
- **v3.4**：**水面降低** — 水面顶面从 `Z_RIM1−0.014`（1.806）降到 `Z_RIM1−0.062`（1.758，降低 0.048）；`PitCollar` 内壁同步下延至 `PIT_BOTTOM=Z_RIM1−0.130`（1.69），`PitFloor` 随之降低，八边形水面仍与内壁贴合。**牙齿修复** — 上下共 14 枚尖牙从 0.02 厚的挤压三棱柱改为 `add_flat_plate` 单面三角贴片（法线朝 −Y，无厚度、无顶面），俯视/任意角度都不再露出三棱柱顶面。
- **v3.3**：取消明显的线性光带；`M_Pool_Water` 改为**低对比平滑斜向渐变**（`#22040a → #31050d → #400611 → #520917 → #64101d`）+ **极淡的径向光晕**（中心略偏左上，`#9c1a2b`，最大混合 38%，无边界），水面 mask 光泽 R 同步从 0.34 降至 0.22。无光带、无椭圆、无气泡/浮渣/流纹/动画。
- **v3.2**：取消水面上的**椭圆高光**（`ellipse_mask` 与两条椭圆反光、小椭圆亮斑全部删除）；`M_Pool_Water` 只保留平滑斜向渐变 + 一条线性斜向柔和反光带（v3.3 已再取消该明显光带）。
- **v3.1**：按用户要求，兽面**眼睛全部移除** — `YaziEyeSocket` / `YaziEyeGlow` / `YaziPupil` / `YaziEyeGlint` 已从脚本生成逻辑中删除，不再恢复（仅保留眉角、额心血玉、鼻、獠牙与嘴）。
- **v3**：中央池子改为**血色静态水面** — 与 `PitCollar` 内壁同形的**八边形**平面（`PIT_INNER_HW/CUT = 1.035/0.292`，外扩 3 mm 压入内壁防缝），`M_Pool_Water` 材质节点做平滑斜向渐变（`#2c040a → #470611 → #5d0816 → #7a0d1d → #961326`）与两处柔和静态高光（`#ff7772` / `#ff8a82`）；已删除所有流动色块、流纹、浮渣、血泡，不再有内部墨线圈。水面无动画。
- **v2**：去除「血煞」铭牌；去除四角及四边全部尖刺、左右血手；炉口环宽 `0.62 → 0.36`（外沿 1.62→1.58，内孔 1.00→1.22），炉口高度 `0.32 → 0.26`；兽面圆环 / 眉角 / 须改哑光刻石 `M_Carved_Stone`（去青铜金属光泽），眼改橙光、口内改血红；脚爪尖改骨色；中部改深红血池
- 保留：睚眦石雕圆徽与獠牙、四边饕餮纹（按薄环缩小）、四角血珠与前沿小铁钉、侧面血泪印、底座兽足；`BloodCrack` 已删除

## 1. 已交付的贴图

| 文件（相对模组根） | 规格 | 说明 |
|---|---|---|
| `1.7/Textures/Moelotl_Buildings/MoelotlBloodDeputyStove_north.png` | 512×512 RGBA | 游戏用主图。三渲二 3D 渲染 + Freestyle 墨线 + 后处理外轮廓（16px@1024→约 8px@512） |
| `1.7/Textures/Moelotl_Buildings/MoelotlBloodDeputyStove_northm.png` | 512×512 RGBA | `CutoutComplex` **黑白灰度**染色 mask：白（R=G=B）=随 stuff 材料色，黑=固定色，A=与主图同轮廓 |

### 为什么是 `_north` / `_northm`（不是 `_north_m`）

本机 RimWorld `1.7.5028` 的 `Assembly-CSharp.dll` 中，`Verse.Graphic_Multi.Init` 反编译结果：

```csharp
array[0] = ContentFinder<Texture2D>.Get(req.path + "_north", reportFailure: false);
...
string text = (maskPath.NullOrEmpty() ? path : maskPath);
string text2 = (maskPath.NullOrEmpty() ? "m" : string.Empty);
array2[0] = ContentFinder<Texture2D>.Get(text + "_north" + text2, reportFailure: false);
```

即：主图查找 `path_north.png`；mask 在 `maskPath` 为空时查找 `path_northm.png`（**north 与 m 之间没有下划线**，也不会回退到无方向的 `_m`）。上游 `GrindingTable_northm.png` 也是此约定。

本建筑 `rotatable=false`，`Graphic_Multi` 在 `_south/_east/_west` 缺失时会自动回退到 north，所以只需要 `_north.png` + `_northm.png` 两张。

- **主图**：石料部分为近中性灰白的三阶色带，可被 RimWorld 用 stuff 颜色染色；血釉、焦铁、骨牙、刻石、血水为固有色。
- **mask（v3.15 起）**：纯黑白灰度图（R=G=B）——石料、爪、饕餮纹、云雷纹为白（随 stuff 材料色），血釉/焦铁/骨牙/刻石/血水等固定色为黑；`R` 是 CutoutComplex 的主染色通道（`_Color`），`G` 是副染色（`_ColorTwo`，本建筑未设=默认白），没有光泽通道。v3.16 起不再用主图亮度切墨线（`ink_gate` 已移除）：染色区域直接来自材质 pass，Freestyle 墨线随主图保留；仅外轮廓与透明区为黑，A 与主图轮廓一致。

## 2. 目录

```
ArtSource/BloodDeputyStove/
├─ build_blood_stove.py          # Blender 5.3.1 程序化建模 + 材质/灯光/4 机位 + mask pass；也是插件工程的 customScript
├─ BloodDeputyStove.blend        # 可编辑工程（含 304 对象、77 网格，8,191 面；灯光 1；材质 13）
├─ finalize_textures.py          # 1024 渲染 → 512 主图/mask（粗外轮廓、像素对齐、染色预览）
├─ compose_review_sheet.py       # 三视图 + 色板展示板
├─ renders/
│  ├─ game_1024.png              # 游戏视角（38° 俯视），透明背景，Freestyle 墨线
│  ├─ game_outlined_1024.png     # 加粗外轮廓后的主图源
│  ├─ view_front_1024.png        # 正视图（0° 正交）
│  ├─ view_side_1024.png         # 侧视图（90° 正交）
│  ├─ view_top_1024.png          # 俯视图（89° 正交）
│  ├─ mask_1024.png              # 中间材质数据 pass（G=tint；最终 mask 不取旧 gloss 数据）
│  ├─ mask_gray_visual.png         # 最终黑白遮罩的灰度可视化（mask_R/G_visual 为兼容同图）
│  ├─ preview_stuff_tints.png    # marble / sandstone / granite / slate 染色预览
│  ├─ preview_512_dark.png
│  └─ BloodFiendFurnace_three_views.png   # 2400×1250 展示板 v3（同 .screenshots/）
```

**顶层交付副本**：`ArtSource\BloodDeputyStove.blend`（与 `ArtSource\BloodDeputyStove\BloodDeputyStove.blend` 同一字节的拷贝，可直接在 `ArtSource` 目录打开；SHA-256 `6018745E4BABC2BEAE22BA5ACD728A0D5AF026C0CFFEBB027A8EE044C8D08D9F`，253,650 bytes）。

## 3. 美术设计（v3）

- 造型继承返魂炉：**薄壁**八角方炉口 + 桶腹 + 底座兽足，`drawSize 3.5`、建筑尺寸 3×3。
- **兽足爪（v3.13）**：前足每只 3 枚、左右共 **6 枚单组件三棱锥爪**（`FootClaw_*`，整体可染石料 `STONE`（`M_Stone_Tintable`，随 stuff 变色）；`add_pyramid_claw(..., sides=3)`：3 个三角侧面 + 1 个三角底面，每枚 4 面；顶部尖点 + 底边水平，硬棱分面）。不再组合 `FootClawTip_*`（已移除）。
- 炉口为窄环（环宽 0.36）大开口；四边各一枚**饕餮纹**（v3.8 按参考图重绘：额头菱形冠、鼻脊、方折双线卷角、重眉、方目圆瞳、耳卷、腮部回卷、獠牙、下爪回卷、鼻侧涡旋），**使用可染色刻石 `M_Carved_Tintable`（`tint=1.0`，随 stuff 颜色，不是固定红色）**；每边饕餮纹的左右两侧各排 3 组方形回旋**云雷纹**（同为 `M_Carved_Tintable`）。四角血珠、前沿一排小铁钉；无尖刺、无血手、无铭牌。
- 中央**睚眦石雕圆徽**：哑光刻石圆环、眉角、须与副角（无金属色）；额心血玉、暗红鼻、骨牙獠牙（v3.19：**无鼻孔**；上下牙列共 16 枚，排列由 `mouth_pts` 嘴部轮廓生成，牙尖沿内法线并随局部嘴高缩放；均为 `add_flat_plate` 单面贴片，无厚度/无顶面；v3.20 起新增 `YaziLip` 环形嘴唇在 `Y2−0.006` 最前层，牙根被嘴唇遮住、只从唇内孔露出）；口内为血红内光。**眼睛已删除（用户要求，不恢复）**，眉下留空。正面石面为空（v3.6 的云雷纹柱已撤回），云雷纹只在炉沿饕餮纹两侧。
- 炉心**血色静态水面**：与炉口内壁同形的八边形水盘，顶面高度 `Z_RIM1−0.062=1.758`（较此前 1.806 降低 0.048），坑壁下延至 1.69 保持贴合；低对比平滑渐变 + 极淡的径向柔和光晕（无光带、无椭圆）；没有气泡、浮渣、流纹或任何动态。水面颜色通过 `M_Pool_Water` 节点材质实现（非贴图），墨线不会在光晕内部画圈。
- 两侧血泪印沿用；石面 **BloodCrack 已全部删除**。三阶硬色带来自 EEVEE `ShaderToRGB → ColorRamp(CONSTANT)`（三渲二），墨线来自 Freestyle；外轮廓在 `finalize_textures.py` 中加粗。
- **打光（v3.9）**：只有一盏正上方垂直 Sun `LGT_Top`（`(0,0,-1)`、energy 2.0、`use_shadow=False`）+ 中性无方向世界环境光；无 key/fill/rim、无投影；EEVEE 的 `use_gtao` / `use_shadows` / `use_raytracing` 已在可用时关闭。

## 4. 重新生成

环境：Blender 5.3.1，`C:\Users\Administrator\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe`（Pillow 12 + numpy 2.3）。

```powershell
# A. 直接 Blender CLI（可只渲染某个视角/mask）
& 'E:\steam\steamapps\common\Blender\blender.exe' -b --factory-startup `
  -P ArtSource\BloodDeputyStove\build_blood_stove.py -- game front side top mask masktop
& $py ArtSource\BloodDeputyStove\finalize_textures.py
& $py ArtSource\BloodDeputyStove\compose_review_sheet.py
```

**dsh-blender-studio 插件工程**：`血煞炉 · Blood Fiend Furnace`，工程 ID `4acf5e58-bfde-45bb-b4fa-ce6b9c587281`（blank-stage / EEVEE / square / custom）。customScript 用 `runpy.run_path` 加载本目录的 `build_blood_stove.py`，因此修改源文件后直接调用 `blender_script(run_headless)` 即可重建场景并做 QC。默认不会自动渲染（供 `preview_still` / `contact_sheet` 审片）；需要重建贴图时把 `game front side top mask masktop` 写入 `ArtSource\BloodDeputyStove\render_request.txt`，再 `run_headless`，完成后再删除该请求文件。v3.20 末次插件体检：**QC-3D 100/100 Grade A · 304 对象 · 8,191 面 · 灯光 1 · 材质 13**。

三视图稿：`renders/BloodFiendFurnace_three_views.png`；染色预览：`renders/preview_stuff_tints.png`。

> 完整操作工作流、版本基准与踩坑记录见 [WORKFLOW.md](WORKFLOW.md)；其中 §6 记录了交付后用户对主图的最后一次手工微调（重跑 `finalize_textures.py` 前务必先看）。
