# 功能 2 技术方案：血煞炉（独立血炉建筑）

> 对应 About.xml 功能描述："为通天鼎添加燃料：对炼制夜叉珍珠和赤血丹有所助益，但若是正道丹药则会增加炸炉风险。"

> **修订记录（评审后）**
> 1. 邪道丹药只豁免血炉带来的 `riskyPercent` 风险项；摆放错误仍按原版炸炉判定（该炸照炸）。
> 2. MTB 公式分母为**当前已连接炉总数**（`ConnectedDESTs.Count`），不是固定 8。
> 3. About.xml 不新增 Harmony 依赖：依赖链已保证 0Harmony 运行时可用，csproj 仅做编译期引用。
> 4. 同步修正：装填销毁对象、存储设置、MTB 补丁形式（Prefix）、MayRequire 防护、直接烧尸数值锚点等评审问题。

## 1. 背景与目标

通天鼎炼丹体系中，燃料由**返魂炉（副炉）**承担：装入尸体获得"燃料点数"（`RefineFuelCount`，容量 10），主炉每 60 tick 抽取副炉点数转为炼丹进度。主炉自身无燃料概念。

本功能以**独立建筑"血煞炉"**承载血煞燃料，与普通返魂炉并存、互斥，玩家按需选择建筑即可，所见即所得：

1. 新增**血煞炉**建筑，可装填以下物品获得燃料点数：
   - **腐蚀肉块**（`Axolotl_BloodIngredient`，派系扩展，0.5 点/块）——由邪修侵蚀尸体转化而来
   - **僵尸扩展阴气材料**（阴沉木 0.1、虫血 0.5、紫/白/绿/毛/飞僵尾 1~10 点，见定价表）
   - 腐蚀肉糜**不作燃料**（保留食用/喂僵尸/喂噬树用途，避免搬运工抢占库存）
2. 血煞燃料效果：**加快所有丹药的炼制速度；正道丹药追加血炉占比带来的炸炉风险；炼制邪道丹药（赤血丹、夜叉珍珠）豁免该血炉风险项（摆放错误仍按原版判定）**
3. 全部数值可配置，无硬编码；存档安全；三平台兼容（纯 XML/DLL/PNG）

## 2. 方案选型

| 候选方案 | 结论 | 理由 |
|---|---|---|
| A. 主炉挂原版 CompRefuelable + 补丁手动消耗 | 否决 | 自造第二套燃料体系，与副炉点数体系割裂；主炉 XML 侵入大 |
| B. 副炉无条件兼容肉糜（改存储过滤） | 否决 | 搬运工会抢光肉糜库存；需 patch 两处存储过滤且旧存档不生效 |
| C. 副炉开关切换形态 + 自定义 comp | 否决 | 需 patch 萌螈三个私有装填方法（含高危 `AddFule(Thing)` 强转）；引入开关状态机、切换 job、倒空逻辑、"点数池"份额记账，复杂度高 |
| **D. 独立血煞炉建筑（继承副炉）** | **采用** | 机制补丁 5→3（另有 1 个 UI 提示补丁）；删掉全部高危补丁与开关状态机；池概念消失；建筑本身即区分度 |

**选 D 的核心理由**（已逐点查证源码）：

- 主炉对副炉的识别全程用 `is/as Building_DeputyStove_Neolithic`（[GetDestOnPosition L392](file:///e:/steam/steamapps/workshop/content/294100/3292351432/1.6/Source/Axolotl/Building/Stove/Stove_Neolithic/AlchemyStove/Building_AlchemyStove_Neolithic.cs#L392)、`IsSafeForIncidents`、`UpdateAlstProgressAndConsumeConnectDestFuel`）——**子类自动满足 `is` 判断**，无需改动这些方法
- 副炉 `public Building_DeputyStove_Neolithic()` 无参构造函数（[L45](file:///e:/steam/steamapps/workshop/content/294100/3292351432/1.6/Source/Axolotl/Building/Stove/Stove_Neolithic/DeputyStove/Building_DeputyStove_Neolithic.cs#L45)）——**可被继承**
- 手动连接交互：`ConnectedALST` public set + `OrderForceTarget`（[L503-508](file:///e:/steam/steamapps/workshop/content/294100/3292351432/1.6/Source/Axolotl/Building/Stove/Stove_Neolithic/DeputyStove/Building_DeputyStove_Neolithic.cs#L503)）、`ValidateTarget` 只查 7.9 距离——**血炉继承后玩家照常手选主炉**
- 唯一硬障碍：主炉维护 `ConnectedDESTs` 列表的扫描用 `AllBuildingsColonistOfDef(ConnectDESTBuildingDef)`，而 `connectDESTDef` 是**单值** XML 字段——**补 1 个 Postfix 补扫血炉 def 即可**

## 3. 总体架构

```
                血煞炉装填物（统一定价表）
   ┌──────────┬──────────────────────────┐
   腐蚀肉块      僵尸阴气材料
   0.5点/块     阴沉木0.1~飞僵尾10
   stackLimit10 各自stackLimit
   ▲来源：邪修侵蚀尸体
        └────────┴──────┬────────┘
                         ▼
   ┌───────────────────────────────────────────────┐
   │  血煞炉 Building_BloodDeputyStove（我们的子类） │
   │   继承 Building_DeputyStove_Neolithic          │
   │   ├─ RefineFuelCount 原版燃料点数(容量10)      │
   │   │   装填走自有 WorkGiver/JobDriver（无补丁）  │
   │   └─ ConnectedALST  链接主炉（继承，玩家手选）  │
   └──────────────────┬────────────────────────────┘
                      │ 主炉每60tick抽取
   ┌──────────────────▼────────────────────────────┐
   │  通天鼎 Building_AlchemyStove_Neolithic       │
   │  ├─ GetConnectedDest Postfix 补扫血炉入列     │
   │  ├─ n_blood>0: 效率乘区(1+n_blood×0.125)     │
   │  │   燃料抽取/进度累加/UI天数估算 三处同步    │
   │  ├─ n_blood>0: 正道丹药炸炉MTB公式恶化        │
   │  │   mtb = 135 − 45×错误数/炉总数 − 45×riskyPercent │
   │  │   （仅正道追加血炉风险；邪道只豁免血炉风险项，   │
   │  │    摆放错误仍按原版；无血炉完全放行原版）          │
   │  └─ 选中主炉时 DrawAlchemyPointDestConnectLine │
   │     Postfix 补画血炉连接辅助线                │
   └───────────────────────────────────────────────┘

   正邪判定: 丹药ThingDef 挂 CompProperties_PillAlignment(标记comp)
```

**核心机制**：血煞炉与普通副炉共享 `RefineFuelCount` 燃料点数体系，但**血煞炉只装血煞材料（腐蚀肉块）与阴气材料**，因此 `RefineFuelCount > 0` 即天然等价"血煞燃料生效"——彻底消除旧方案"同炉混燃料需记份额"的池概念。`IsDestCanConnect` 要求燃料 > 0（[L236](file:///e:/steam/steamapps/workshop/content/294100/3292351432/1.6/Source/Axolotl/Building/Stove/Stove_Neolithic/AlchemyStove/Building_AlchemyStove_Neolithic.cs#L236)），故 `ConnectedDESTs` 里的血煞炉必然已点燃血煞燃料。

## 4. 详细设计

### 4.1 丹药阵营标记（邪道豁免血炉风险项的判定基础）

**为什么必须用 comp 标记而非现有字段**：夜叉珍珠无 `ThingCompProperties_UseAxolotlEnergyThing`（走僵尸 mod 的 `CompTargetEffect_Yaksha`），靠 `giveHediffDef` 判邪道会漏掉它；defName 硬编码集合则脆弱且不可扩展。

**类设计**（`Source/MoelotlBloodIngredientRecycle/AlchemyStove/Pill/`）：

```
CompProperties_PillAlignment : CompProperties
├─ bool isEvilPill          // true=邪道
└─ 构造器指定 compClass = CompPillAlignment

CompPillAlignment : ThingComp   // 空壳，无逻辑（compClass 必须可实例化）
```

**XML 挂载**（`Patches/MoelotlCorruptedMeatPaste_PillAlignment.xml`）：

| 丹药 | defName | isEvilPill | 条件 |
|---|---|---|---|
| 灵气丹 | Axolotl_LotlqiPellet | false | 无（本体必装） |
| 回脉丹 | Axolotl_ReversalMeridianPill | false | 无 |
| 赤血丹 | Axolotl_CrimsonBloodPill | true | `MayRequire="HenTaiLoliTeam.Axolotl.FactionExpand"` |
| 夜叉珍珠 | Axolotl_YakshaPearl | true | `MayRequire="fxz.moelotlzombie.update"` |

- Patch 方式：`PatchOperationAdd` 到各丹药 `comps` 节点
- `MayRequire` 挂在 comp `li` 上已有本模组先例（肉糜 def 的 `CompProperties_FeedCorruptedMeatPaste`），可行
- **未挂载的丹药默认视为正道**（保守语义：承受炸炉风险）

### 4.2 血煞炉建筑

**建筑 def**（`1.6/Defs/ThingDef_Building/MoelotlBloodDeputyStove.xml`）：

- `ParentName="Axolotl_AlchemyBuilding"`（副炉无 `Name` 属性，血煞炉与副炉共用同一抽象父类，逐字段复制副炉结构）
- `defName = Moelotl_BloodDeputyStove`、独立 label/description/贴图（血煞风格）
- `thingClass = MoelotlBloodIngredientRecycle.Building_BloodDeputyStove`（见下）
- 复制副炉关键字段：`size (3,3)`、`statBases`（WorkToBuild 可略高以示高级）、`stuffCategories Stony`、`costList`、`placeWorkers = Axolotl.PlaceWorker_ShowConnectLineWithAlst`（保留连接线）
- **modExtensions 两项**：
  - `Axolotl.ModExtension_DeputyStove_Parms_Neolithic`（`refineFuelAmountMax = 10`，燃料容量，继承副炉语义）
  - `MoelotlBloodIngredientRecycle.ModExtension_BloodFuel`（血煞定价表，见下）
- **查表筛选**：基类实现 `IStoreSettingsParent`，`PostMake()` 无条件创建 `allowedStuffSettings`（其 `filter` 复用为勾选状态，存档由基类自动处理）。**不配置 `fixedStorageSettings`**（`GetParentStoreSettings()` 返回 null，父级空 filter 不会拦截装填——原版 `AllowedToAccept` 会再查父级 filter，空 filter 会恒 false），`defaultStorageSettings` 的 filter 用 `thingDefs` 列出 8 种血煞燃料（腐蚀肉块 + 阴沉木/虫血/僵尸尾巴×5，僵尸材料带 `MayRequire="fxz.moelotlzombie.update"`）作为初始勾选状态；WorkGiver 据此 + 定价表筛燃料（见 4.3）
- **添加** `inspectorTabs`：`MoelotlBloodIngredientRecycle.ITab_BloodDeputyStove`（继承 `ITab` 的自定义查表标签页，遍历定价表只显示有燃料值的物品勾选框，标签"血煞燃料"）
- 科研前置：`researchPrerequisites` 挂派系扩展血教研究 `Axolotl_Research_BloodCult`（`MayRequire="HenTaiLoliTeam.Axolotl.FactionExpand"`）

**子类**（`Source/MoelotlBloodIngredientRecycle/AlchemyStove/Building_BloodDeputyStove.cs`）：

```
Building_BloodDeputyStove : Building_DeputyStove_Neolithic
├─ 无参构造（调用基类）
├─ override GetInspectString()
│    └─ 补丁校验失败时提示"模组补丁失效，血煞炉效果受限"（PatchesReady == false）
└─ 不写 StorageTabVisible override（基类该属性 non-virtual，无法 override；
     标签页由 def 的 inspectorTabs 控制）
```

- 燃料/链接/存档全部继承基类，无需重写
- 装填阈值继承副炉语义：`TargetRefineFelCount` 默认 0，玩家须先拖动阈值条，否则 `IsNeedFule` 恒 false（副炉基类检查面板自带阈值条 UI）
- 装填入口不依赖任何萌螈私有方法（见 4.3）

**定价表配置**（`Source/.../AlchemyStove/ModExtension_BloodFuel.cs`）：

```
ModExtension_BloodFuel : DefModExtension（挂血煞炉 def）
├─ float chunkFuelPerPiece = 0.5f     // 单块腐蚀肉块点数
├─ List<FuelPriceEntry> fuelDefs      // 通用燃料定价表（def → 单块点数，僵尸扩展材料）
│    ├─ RM_OvercastWood → 0.1f       // 阴沉木（由于可批量种植数值较低）
│    ├─ RM_InsectBlood → 0.5f         // 虫血：阴气1
│    ├─ AxoZombieTailA → 1.0f         // 紫僵尾（阴气2）
│    ├─ AxoZombieTailB → 2.0f         // 白僵尾（阴气4）
│    ├─ AxoZombieTailC → 3.0f         // 绿僵尾（阴气6）
│    ├─ AxoZombieTailD → 4.0f         // 毛僵尾（阴气8）
│    └─ AxoZombieTailE → 10.0f         // 飞僵尾（阴气20）
```

`FuelPriceEntry { ThingDef def; float fuelPerPiece; }`（与 `pillWithResearches` 同款列表结构，XML 可增删改）。
**XML 中所有僵尸扩展材料的 `li`（阴沉木/虫血/五类尾巴）必须带 `MayRequire="fxz.moelotlzombie.update"`**，否则僵尸 mod 缺席时 Def 解析会报错。

**查价工具**（`Source/.../AlchemyStove/BloodFuelUtility.cs`，静态）：

```
GetFuelPerPiece(ThingDef def)  // WorkGiver validator / JobDriver 装填 共用，逻辑集中
① 腐蚀肉块                    -> chunkFuelPerPiece（0.5）
② 表内命中（fuelDefs）          -> 返回表值
③ 否则                         -> 返回 0（不可装填）
```

- **定价表设计理由**：
  1. 阴沉木可再生（槐树 14 天/棵/8 块，无限种植），必须**独立谨慎定价**——按阴气比例共享会形成"种树刷燃料"无限供给，摧毁燃料经济约束
  2. 定价集中 XML，全部可调、无硬编码；未来新材料手动加行即可

### 4.3 血煞炉装填链（自建，无补丁）

完全复用本模组在功能 1/3 中已有的"自定义 WorkGiver + JobDef + JobDriver"模式，不 patch 萌螈任何装填方法。

**WorkGiverDef**（`Moelotl_FillBloodDeputyStove`，workType=Hauling）：

- `PotentialWorkThingRequest = ThingRequest.ForDef(Moelotl_BloodDeputyStove)`
- `FindFule`：`GenClosest.ClosestThingReachable` + `ThingRequest.ForGroup(HaulableAlways)` + validator：

```
validator: !IsForbidden && !IsBurning && CanReserve
           && dest.allowedStuffSettings.AllowedToAccept(x)   // 查表标签页勾选状态筛选
           && GetFuelPerPiece(x.def) > 0               // 定价表材料（肉块/尾巴/虫血/阴沉木）
```

- `HasJobOnThing`：`dest.IsNeedFule`（继承副炉判定）+ 找到候选
- validator 双层筛选：勾选状态（allowedStuffSettings.filter，玩家可改）+ 定价表（点数，硬编码）；无尸体特判，无需 `IsEntity`

**JobDef**（`Moelotl_FillBloodDeputyStove`）+ **JobDriver**：

- 走至血煞炉 → 取物 → 按剩余容量封顶搬运并装填
- **搬运数量**：

```
count = min(def.stackLimit, ceil((RefineFuelCountMax - RefineFuelCount) / GetFuelPerPiece(def)))
      且至少为 1
      （肉块 stackLimit=10、僵尸尾巴 10、虫血 50、阴沉木 75，均已查证）
```

- **装填执行**（沿用本模组 `JobDriver_FeedZombieMeatPaste` 的已验证模式）：
  ```
  Thing carried = pawn.carryTracker.CarriedThing;   // 只处理实际携带部分
  if (carried == null) return;
  float points = carried.stackCount * BloodFuelUtility.GetFuelPerPiece(carried.def);
  Dest.AddFule(points);                             // float 重载，public
  FleckMaker 抛洒血雾；
  pawn.carryTracker.DestroyCarriedThing();          // 只销毁身上的堆叠
  ```
  **严禁销毁 `TargetB`**：`StartCarryThing` 可能只搬运整堆的一部分（携带空间/现堆叠不足），销毁 TargetB 会误删地面剩余堆叠。
- `StartCarryThing` 必须传 `subtractItemsTakenToJob: true`，让 `job.count` 随实际搬运量递减；`CheckForGetOpportunityDuplicate` 在 count>1 时自动沿途收集 8 格内同 def 物品（肉块/尾巴/虫血/阴沉木均可批量搬运），且不会超过 `job.count` 封顶
- **封顶理由**：`AddFule(float)` 超容量部分被 clamp 蒸发，封顶避免浪费

### 4.4 主炉效果（3 个核心机制补丁 + 1 个视觉补丁 + 1 个 ModExtension）

**数值配置**（`Patches/MoelotlCorruptedMeatPaste_AlchemyStove.xml`，`PatchOperationAdd` 到主炉 `modExtensions`）：
  - 注意： 这里的数值设计是基于萌螈mod中丹炉实际公式数值和注释数值不一致的情况下定义的，如果螈mod修复了公式则此处数值需要大幅缩减

```
ModExtension_CorruptedMeatPasteFuel : DefModExtension（挂主炉，效果发生地）
├─ float speedPerBloodStove = 0.125f   // 每个连接血炉的效率乘区加成（8炉8血炉=+100%）
├─ float baseMTB = 135f                // 炸炉基准天数（=45×3，原版全对上限）
├─ float stoveErrorCost = 45f          // 每 100% 摆放错误比例的 MTB 减幅（=45×1，与原版一致）
└─ float bloodRiskCost = 45f           // 每 100% 血炉占比的 MTB 减幅（=45×1）
```

- `n_blood`（血炉连接个数）：`ConnectedDESTs.OfType<Building_BloodDeputyStove>().Count()`——类型判断，无需 comp/开关/池
- `riskyPercent` = `n_blood / ConnectedDESTs.Count`（血炉在已连接炉中的占比）

#### 补丁 ①：`GetConnectedDest` Postfix（补扫血煞炉入列）

- 目标：`Building_AlchemyStove_Neolithic.GetConnectedDest()`（public 无参）
- 原因：原方法 `AllBuildingsColonistOfDef(ConnectDESTBuildingDef)` 只扫普通副炉 def，`connectDESTDef` 是单值字段；血煞炉 def 不在其中，无法被纳入主炉列表
- **注意绑定语义**：与普通副炉一致，主炉不会给任何副炉自动赋值 `ConnectedALST`；玩家必须先点血炉的 Connect 按钮绑定主炉。本补丁只负责把"已绑定且满足条件"的血炉加入 `ConnectedDESTs`，不是全自动绑定
- 逻辑（Postfix，additive 追加）：

```
if (__instance.ConnectedDESTs.Count >= maxCount) return;   // 满 8 位则跳过
var bloodStoves = __instance.Map.listerBuildings.AllBuildingsColonistOfDef(血煞炉def)
    .OfType<Building_DeputyStove_Neolithic>()
    .Where(dest => dest != null && !ConnectedDESTs.Contains(dest) && __instance.IsDestCanConnect(dest))
    .Take(maxCount - ConnectedDESTs.Count);
__instance.ConnectedDESTs.AddRange(bloodStoves);
```

- `IsDestCanConnect` public，复用原版距离/视线/燃料/缩微/链接对象判定（[L229](file:///e:/steam/steamapps/workshop/content/294100/3292351432/1.6/Source/Axolotl/Building/Stove/Stove_Neolithic/AlchemyStove/Building_AlchemyStove_Neolithic.cs#L229)）
- 血煞炉与普通副炉**共享 8 连接位**（炼丹位本就 8 个，语义合理）
- 连接判定不涉及摆放位置：`IsDestCanConnect` 只看范围/视线/燃料/绑定，血炉在点阵内还是点阵外都能连（点阵位置只影响炸炉错误数与辅助线粗细）
- 连接线绘制分两路：炼制中（`IsStart`）的贴图线遍历 `ConnectedDESTs`，血炉入列后自动画；选中主炉的绿色辅助线由补丁④补画（见下）

#### 补丁 ②：`get_ProgramEfficiencyPerTick` Postfix（主炉，效率乘区）

- 目标：`Building_AlchemyStove_Neolithic.ProgramEfficiencyPerTick` 属性 getter（虚属性 override，Harmony 可 patch 属性访问器）
- 条件：`ConnectedDESTs` 中血炉个数 `n_blood > 0`
- 逻辑：

```
__result *= (1f + n_blood × speedPerBloodStove)   // 8炉1血炉 ×1.125，8炉8血炉 ×2.0
```

- **效率乘区随血炉数量连续变化**：每加一个血炉固定 +12.5%，无血炉时乘区=1，原版行为分毫不动
- **选择效率乘区而非进度追加的理由**（已查证三个调用点全部自动一致）：
  1. 燃料抽取量：`CostFuelCountForOneDest = ProgramEfficiencyPerTick × 60 / 副炉数`（[L172](file:///e:/steam/steamapps/workshop/content/294100/3292351432/1.6/Source/Axolotl/Building/Stove/Stove_Neolithic/AlchemyStove/Building_AlchemyStove_Neolithic.cs#L172)）--烧得快
  2. 进度累加：同方法内与燃料同步放大--走得快
  3. UI 剩余天数估算：基类 `GetInspectString` 直接用该属性计算（[Building_AlchemyStove_Base.cs L353](file:///e:/steam/steamapps/workshop/content/294100/3292351432/1.6/Source/Axolotl/Building/Stove/StoveBase/AlchemyStoveBase/Building_AlchemyStove_Base.cs#L353)）--估算准
  4. 完成检测由原方法内部自动处理，无需重做
- 边界：`IsConnected == false` 时原值恒 0，乘区无副作用；`n_blood` 统计为 O(连接炉数) 遍历，仅每 60 tick 一次，成本可忽略
- 语义："同样的燃料，更短的时间"（时间压缩，无额外燃料代价），贴合"加快炼制速度"字面
- **范围仅中世纪通天鼎**：工业炉 `Building_AlchemyStove_Industrial` 的 override 独立，本功能明确不支持（已决策）

#### 补丁 ③：`GetMTB_OutOfControl` Prefix（正道追加血炉风险；邪道只豁免血炉风险项）

- 目标：主炉方法，被炸炉判定（每 600 tick）与检查面板调用
- **形式：Prefix + skip original，不用 Postfix**。原方法含 `out int mtbDays`，patch 方法用 `out int mtbDays` / `ref bool __result` 注入（本地 RigorMortis 已有同型 Prefix 先例）。Postfix 无法可靠改写 caller 可见的 out 值；且"全对摆放"分支原方法把 `mtbDays=0` 后 `return false`，若 Postfix 只改 `__result`，判定会拿 0 去 roll，必炸
- 分支逻辑：
  1. `n_blood == 0` 或 `TargetPill == null`：`return true` 走原版（全对永不炸、摆错 90~129 天，模组零侵入）
  2. `n_blood > 0` 且丹药为**正道**（无标记 comp 或 `isEvilPill=false`）：
     ```
     mtbDays = 0;   // C# out 参数必须在所有路径赋值；return true 分支由原方法重新赋值
     riskyPercent = n_blood / ConnectedDESTs.Count
     错误数 = 遍历 GetAlchemyPoint(Position) 数摆放错误的副炉（判据与原方法一致）
     errorPercent = 错误数 / ConnectedDESTs.Count
     mtbDays   = Mathf.RoundToInt(baseMTB − errorPercent×stoveErrorCost − riskyPercent×bloodRiskCost)
     __result  = true        // 有血炉时即使全对也进入炸炉判定（血煞反噬压过摆放水平）
     return false            // skip 原方法
     ```
     **分母 = 当前已连接炉总数，不是固定 8**：保证任意连接数下"血炉只会更危险、不会更安全"（否则如 2 炉全错 + 1 血炉，按固定 /8 会算出 101 > 原版 90，反而不炸）。
  3. `n_blood > 0` 且丹药为**邪道**（赤血丹/夜叉珍珠）：`return true` 走原版——**只豁免血炉带来的 `riskyPercent` 风险项；摆放错误仍按原版炸炉判定，该炸照炸**
- 全对摆放时 `errorPercent=0`：8炉1血炉 MTB=129、4血炉=112、8血炉=90；1炉1血炉（riskyPercent=1）=90
- 摆错时两减幅叠加：如 8炉全错+全血炉 → `135−45−45=45`；连接数不足 8 时按实际连接数缩放（如 2 炉全错+1 血炉 → `135−45−22.5≈68`，比原版 90 更危险）
- **设计取舍（已确认）**：风险与加速同源于血炉数，高连接数下加速时长缩短会部分对冲风险暴露（8炉8血炉单次炸炉率 5.4% < 1血炉 6.6%）；接受此"对冲"作为设计意图——血煞燃料本身是邪道稀缺资源，正道玩家用它换时间+承担可见风险，反噬主要体现在低连接数场景（1炉1血炉期望总时 35.8 天 > 无血炉 30 天）。详见附录期望表
- 不重复判 `AxolotlModSetting.isUseStoveOutOfControl`（两个调用点均已在开关内）

#### 补丁 ④：`DrawAlchemyPointDestConnectLine` Postfix（选中主炉时补画血炉辅助线）

- 目标：`Building_AlchemyStove_Neolithic.DrawAlchemyPointDestConnectLine()`（**private**，字符串名 patch；选中主炉时由 `DrawAt` 调用，画范围内已绑定副炉的绿色辅助线）
- 原因：原方法 `AllBuildingsColonistOfDef(ConnectDESTBuildingDef)` 只扫普通副炉 def，血煞炉 def 不在其中，选中主炉时血炉无辅助线（实测反馈）
- 逻辑（Postfix，与原版同规则追加）：扫血煞炉 def，对每座"范围内 + 视线可达 + 已绑定本主炉"的血炉画绿线；在 `GetAlchemyPoint` 点阵上的画粗线（0.6f），点阵外的画普通线——与原版普通副炉完全一致
- 其余画线路径无需处理：放置预览线由血炉 def 的 `PlaceWorker_ShowConnectLineWithAlst` 覆盖（扫主炉 def，天然含血炉）；选中血炉自身时副炉基类 `DrawAt` 画线（继承可用）；炼制中贴图线遍历 `ConnectedDESTs`（血炉入列自动画）
- 频率：每帧但仅主炉被选中时执行，血炉数量级小，成本可忽略

### 4.5 视觉反馈（无 AB / 无自定义 shader）

| 层 | 实现 | 依据 |
|---|---|---|
| 建筑外观 | 血煞炉 def 独立贴图/颜色（血煞风格），与普通副炉一眼区分 | def 级换 texPath，零代码 |
| 粒子 | `FleckDef`（XML 定义红色血雾），JobDriver 装填时 `FleckMaker` 抛洒 | 原版特效系统 |
| 连接辅助线 | 选中主炉时血炉绿线（补丁④补画）；放置预览线/炼制中贴图线原版路径天然覆盖 | 补丁 + def 挂 PlaceWorker |
| 状态行 | 血煞炉子类 `GetInspectString`：补丁校验失败提示 | 子类 override |

美术资产（PNG）清单：血煞炉建筑贴图 1 张、血雾 fleck 1 张。过渡期可先引用萌螈已有贴图路径（如 `AFE_Item/Axolotl_BloodIngredient`）保证可运行，后替换。

### 4.6 DefOf 与翻译

**DefOf**：

```
[DefOf] MoelotlAlchemyDefOf
├─ ThingDef Axolotl_BloodIngredient      // 腐蚀肉块
├─ ThingDef Moelotl_BloodDeputyStove     // 血煞炉（补丁①补扫用）
└─ FleckDef Moelotl_CorruptedFuelMist    // 血雾
```

```
[DefOf] MoelotlZombieDefOf（僵尸模块已有文件，追加）
└─ //[MayRequire("fxz.moelotlzombie.update")]
   //StatDef RM_YinQi   // 阴气stat（当前代码未使用，已注释备用；功能3阴气走XML statBases）
```

（定价表 fuelDefs 的 ThingDef 由 XML 直接解析，无需 C# DefOf；肉糜已移出燃料体系，无需引用；`RM_YinQi` 当前未使用，已在 DefOf 中注释，后续若恢复动态阴气兜底通道再启用。）

**翻译键**（Keyed + DefInjected，中英双份）：

| 键 | 用途 |
|---|---|
| Moelotl_BloodDeputyStove.label / .description | 血煞炉建筑名/描述（DefInjected） |
| Moelotl_FillBloodDeputyStove.label | 装填工作名（WorkGiverDef） |
| MoelotlBloodStove_Tab_BloodFuel | 血煞炉存储标签页标题（Keyed） |
| MoelotlBloodStove_PatchesFailed | 补丁校验失败提示（Keyed，血炉检查面板） |

## 5. 数值参数表（全部 XML 可调）

| 参数 | 默认值 | 位置 | 说明 |
|---|---|---|---|
| chunkFuelPerPiece | 0.5 | 血煞炉 ModExtension | 单块腐蚀肉块点数；一整堆（10）= 5 点 = 半炉容量 |
| fuelDefs：阴沉木 | 0.1 | 血煞炉 ModExtension | 可再生惩罚价（阴气 1 × 0.1 折）：75 块/堆=7.5 点；一棵槐树 14 天收 8 块=0.8 点，维持 8 炉全血煞（10 点/天）需约 175 棵林地轮替--种植规模仍大，抑"种树刷燃料" |
| fuelDefs：虫血 | 0.5 | 血煞炉 ModExtension | 阴气 1 ÷ 2；50/堆=25 点（装填按剩余空间封顶，不浪费） |
| fuelDefs：僵尸尾巴×5 | 1.0~10.0 | 血煞炉 ModExtension | 紫/白/绿/毛/飞僵尾 = 阴气 2/4/6/8/20 ÷ 2 |
| speedPerBloodStove | 0.125 | 主炉 ModExtension | 每个连接血炉的效率乘区加成（8炉1血炉 ×1.125，8炉8血炉 ×2.0） |
| baseMTB | 135 | 主炉 ModExtension | 炸炉基准天数（=45×3，原版全对上限） |
| stoveErrorCost | 45 | 主炉 ModExtension | 每 100% 摆放错误比例的 MTB 减幅（=45×1）；比例分母 = 当前已连接炉总数 |
| bloodRiskCost | 45 | 主炉 ModExtension | 每 100% 血炉占比的 MTB 减幅（=45×1） |

定价规律：**僵尸材料 = 阴气 ÷ 2**（统一系数）；阴沉木因可批量种植额外打 0.1 折；虫血无 stat 按阴气 1 定价。腐蚀肉糜已移出燃料体系（保留食用/喂僵尸/喂噬树多用途）。

数值锚点：普通副炉直接烧人类尸体 ≈ **1.0 点/具**（`AddFule(Thing)` = `baseBodySize × GetCoverageOfNotMissingNaturalParts(corePart)`，健康人类 ≈ 1×1；受伤/缺件按比例下降）；容量 10 = 10 具满血人类 / 20 块肉块 / 20 份虫血 / 紫僵尾 10 条~飞僵尾 1 条 / 100 块阴沉木；邪修侵蚀一具满血人类（baseBodySize=1.0）= 5 块肉块 = 2.5 点，约为直接烧尸的 **2.5 倍**（chunkFuelPerPiece=1.0 时约 5 倍），体型过小或残血时块数取整截断可能缩水，大体型尸体（如异象实体体型 1~4+）一具可达 5~20+ 块 = 2.5~10+ 点；8 炉配置下主炉 5 点/天（全血煞 ×2 = 10 点/天）。MTB 公式：`RoundToInt(135 − 45×错误数/炉总数 − 45×riskyPercent)`。

### 5.1 燃料获取难度（按模组组合场景）

血煞炉燃料源按依赖分为两类：**腐蚀肉块**（派系扩展，硬依赖必有；邪修侵蚀产物）与**僵尸阴气材料**（僵尸扩展，非必需）。对应三种常见组合的燃料获取难度：

| 场景 | 可用燃料 | 点数效率 | 获取途径 | 难度 |
|---|---|---|---|---|
| 仅必需模块（萌螈本体+派系扩展） | 腐蚀肉块 | 0.5 点/块；满血人类 5 块 = 2.5 点/具 | 邪修侵蚀尸体（`DoErosion`：⌊5×体型×完整度⌋ 块/具，施法冷却 5 秒，尸体随即销毁） | **高** |
| + 异象 DLC | + 大体型尸体源 | 实体体型 1~4+，侵蚀一具 5~20+ 块 = 2.5~10+ 点 | 异象事件/追猎提供大体型尸体，侵蚀收益高 | **中** |
| + 僵尸扩展 | + 僵尸尾巴/虫血/阴沉木/表外阴气 | 1~10 / 0.5 / 0.1 / ×0.1 点 | 击杀僵尸、虫血、槐树种植（可再生） | **低** |

**仅必需模块（难度高）**：
- 燃料链条完全依赖邪修侵蚀劳动（每次施法冷却 5 秒），且侵蚀销毁尸体（Strip→DropBloodFilth→Destroy），无法重复利用；无邪修角色时血煞炉零燃料闲置
- 一具满血人类仅 5 块 = 2.5 点，**4 具才满炉**；小型/残血尸体取整截断后块数更少，肉块还须经搬运工按剩余容量封顶（≤10）搬入
- 与普通副炉直接烧尸对比：侵蚀后烧血煞炉 = 直接烧尸的 **2.5 倍**（普通炉约 1 点/具；chunkFuelPerPiece=0.5 时 5 块=2.5 点，若 1.0 则约 5 倍），但仍需邪修劳动+尸体供给双投入
- 定位：**邪修专属强化件**——血煞燃料本质是"邪修转化的尸体精华"，与血煞主题自洽

**+ 异象 DLC（难度中）**：
- 实体体型大（1~4+），侵蚀单具产出 5~20+ 块 = 2.5~10+ 点，2~4 具即可满炉（普通人类 4 具才满炉）
- 供给受异象事件频率驱动，且实体尸体与异象研究/尸解存在需求竞争（玩家须在"燃料"与"研究素材"间取舍）

**+ 僵尸扩展（难度低）**：
- 材料种类多、单点价值从低（阴沉木 0.1）到高（飞僵尾 10），成为主燃料源
- 僵尸尾巴随击杀/屠宰稳定产出；虫血 50/堆；阴沉木可再生但单价惩罚价（防种树刷燃料）
- 血煞炉从"稀缺强化件"变为"可日常运营的加速件"；僵尸扩展本身即邪道生态，与血煞燃料题材一致

**供给量与消耗量的粗略对照**（供平衡参考）：8 炉满配消耗 10 点/天；仅必需模块下需约 4 具人类尸体/天（侵蚀），异象下 2~4 具实体/天（事件驱动不稳但单具产出高），僵尸扩展下稳定供给（尾巴/虫血/阴沉木组合）足以覆盖。

## 6. 存档兼容性

| 场景 | 行为 |
|---|---|
| 旧存档 | 无血煞炉建筑（新 def，不涉及旧数据迁移） |
| 血煞炉存档往返 | 燃料/链接字段由基类 `ExposeData` 自动持久化，无需额外代码 |
| 卸载本 mod | 血煞炉建筑消失（thingClass 不可解析被移除）；普通副炉/主炉不受影响 |
| 装填中途失败 | JobDriver 常规失败路径自然终止，无脏状态 |

## 7. 性能分析

| 环节 | 频率 | 成本 |
|---|---|---|
| GetConnectedDest Postfix（补扫） | 主炉每 tick（与原件同频） | `AllBuildingsColonistOfDef` 扫血煞炉 def（血炉数量级小） |
| get_ProgramEfficiencyPerTick Postfix | 每 60 tick 抽取 + UI 检查面板 | O(连接炉数) 数血炉 |
| GetMTB_OutOfControl Prefix | 每 600 tick + UI | O(连接炉数) 数血炉 + 8 点位遍历 |
| DrawAlchemyPointDestConnectLine Postfix（补画线） | 每帧，仅主炉被选中时 | `AllBuildingsColonistOfDef` 扫血煞炉 def |
| 血煞炉 WorkGiver | 工作扫描（低频） | 单次 `ClosestThingReachable` |

无 per-tick 分配热点，总体影响可忽略。补丁①与原版 `GetConnectedDest` 扫描等量，属可接受追加。

## 8. 风险与防护

### 8.1 萌螈本体更新破坏补丁

共 **4 个补丁（3 个核心机制 + 1 个纯视觉）**：3 个面向 public 方法/属性（`GetConnectedDest`、`get_ProgramEfficiencyPerTick`、`GetMTB_OutOfControl`），1 个面向 private 方法（`DrawAlchemyPointDestConnectLine`，纯视觉）。失效后果：

| 补丁 | 失效后果 |
|---|---|
| GetConnectedDest Postfix | 已手动绑定的血炉无法被主炉纳入 `ConnectedDESTs`，血炉效果不生效；无害（普通炼丹不受影响） |
| get_ProgramEfficiencyPerTick Postfix | 加速失效（无害） |
| GetMTB_OutOfControl Prefix | 正道血炉风险失效、邪道行为不变（无害） |
| DrawAlchemyPointDestConnectLine Postfix | 选中主炉时血炉无辅助绿线（纯视觉，无害；炼制中贴图线仍正常） |

**无高危补丁**：旧方案的 `AddFule(Thing)` 强转崩溃风险随血煞炉自建装填链而彻底消除（装填只走 public 的 `AddFule(float)` 重载，不触碰 Thing 重载）。

### 8.2 防护机制

`HarmonyInit` 在 `PatchAll()` 后校验补丁：**3 个核心机制补丁（GetConnectedDest / 效率 getter / GetMTB_OutOfControl）全部成功才置 `PatchesReady = true`**；private 视觉补丁 `DrawAlchemyPointDestConnectLine` 单独校验并写日志，不参与 `PatchesReady`（失败只少一根辅助线，不误报"血炉效果受限"）。血煞炉子类在 `PatchesReady == false` 时于 `GetInspectString` 提示"模组补丁失效，血煞炉效果受限"，避免静默失效。

### 8.3 其他

- Harmony 运行时依赖：About.xml **不新增** `brrainz.harmony` 依赖——本模组的依赖链已保证 0Harmony 在运行时可用；csproj 仅添加编译期引用
- 僵尸 mod 不在场：夜叉珍珠标记不生效，邪道仅剩赤血丹（无害）；僵尸扩展燃料（阴沉木/虫血/尾巴）def 带 `MayRequire` 不解析，血煞炉只剩腐蚀肉块一种燃料（About 已声明硬依赖，此为防御性编程）
- FactionExpand 不在场：`Axolotl_BloodIngredient` DefOf 为 null，查价①分支判空跳过（About 已声明硬依赖，此为防御性编程）
- 装填物腐烂属性不区分：所有材料（肉块/阴沉木/虫血/僵尸尾巴）装入即统一转点数，点数无腐烂

## 9. 实施文件清单

### 新增

| 文件 | 内容 |
|---|---|
| `1.6/Defs/ThingDef_Building/MoelotlBloodDeputyStove.xml` | 血煞炉建筑 def + WorkGiverDef + JobDef + 定价表 ModExtension |
| `1.6/Patches/MoelotlCorruptedMeatPaste_PillAlignment.xml` | 4 丹药挂阵营标记 |
| `1.6/Patches/MoelotlCorruptedMeatPaste_AlchemyStove.xml` | 主炉挂数值 ModExtension |
| `1.6/Patches/MoelotlCorruptedMeatPaste_RelatedBuildCommand.xml` | 主炉关联建造命令追加血煞炉蓝图 |
| `1.6/Defs/FleckDef/MoelotlCorruptedFuel.xml` | 血雾 fleck |
| `Source/.../AlchemyStove/MoelotlAlchemyDefOf.cs` | DefOf |
| `Source/.../AlchemyStove/HarmonyInit.cs` | PatchAll + 补丁校验防护 |
| `Source/.../AlchemyStove/Pill/CompProperties_PillAlignment.cs` | 丹药标记配置 |
| `Source/.../AlchemyStove/Pill/CompPillAlignment.cs` | 丹药标记空壳 |
| `Source/.../AlchemyStove/Building_BloodDeputyStove.cs` | 血煞炉子类（继承副炉） |
| `Source/.../AlchemyStove/ITab_BloodDeputyStove.cs` | 血煞炉查表筛选标签页（继承 ITab，遍历定价表显示勾选框） |
| `Source/.../AlchemyStove/ModExtension_BloodFuel.cs` | 血煞定价表配置 |
| `Source/.../AlchemyStove/BloodFuelUtility.cs` | 查价工具（GetFuelPerPiece） |
| `Source/.../AlchemyStove/Fill/WorkGiver_FillBloodDeputyStove.cs` | 血煞炉装填 WorkGiver |
| `Source/.../AlchemyStove/Fill/JobDriver_FillBloodDeputyStove.cs` | 血煞炉装填 JobDriver |
| `Source/.../AlchemyStove/ModExtension_CorruptedMeatPasteFuel.cs` | 主炉数值配置 |
| `Source/.../AlchemyStove/Patch_AlchemyStoveConnect.cs` | 补丁①（GetConnectedDest 补扫）+ 补丁④（连接辅助线补画） |
| `Source/.../AlchemyStove/Patch_AlchemyStoveFuel.cs` | 补丁②（效率 Postfix）+ 补丁③（MTB Prefix） |
| `1.6/Textures/...` | 血煞炉建筑贴图 + 血雾 fleck 贴图 |
| `Languages/{ChineseSimplified,English}/Keyed/MoelotlAlchemyStove.xml` | 翻译 |

### 修改

| 文件 | 变更 |
|---|---|
| `Source/.../MoelotlBloodIngredientRecycle.csproj` | 添加 0Harmony（workshop 2009463077）、Axolotl（workshop 3292351432）**编译期引用** + 新 Compile 条目（About.xml 不新增 Harmony 依赖：依赖链已保证 0Harmony 运行时可用） |
| `Source/.../Zombie/MoelotlZombieDefOf.cs` | `RM_YinQi` 已注释（当前未使用，备用） |

### 实施顺序（每步可独立编译验证）

1. DefOf + PillAlignment comp + 对应 XML（正邪标记落地）
2. 血煞炉 def + 子类 + 定价表 ModExtension + 查价工具
3. 血煞炉装填链（WorkGiver/JobDef/JobDriver）
4. 主炉 ModExtension + 4 个机制补丁（①补扫 Postfix / ②效率 Postfix / ③炸炉 Prefix / ④辅助线 Postfix）
5. 视觉（建筑贴图/fleck）+ 翻译 + csproj 收尾
6. 编译 + 游戏内验证

## 10. 游戏内验证清单

1. 血煞炉可建造（研究前置/资源正确）、贴图独立、与普通副炉一眼区分
2. 血煞炉装填：先设装填阈值（默认 0 不装填，检查面板有提示），只装定价表材料（肉块/僵尸材料）
3. 肉块装填：按容量封顶搬运（≤10）+ 点数正确（0.5/块，整堆=5 点）；携带空间不足时只销毁实际携带部分，地面剩余堆叠保留
4. 僵尸材料装填：虫血/尾巴/阴沉木各自点数正确 + 沿途收集生效
5. 封顶正确：燃料满时不多烧（点数无蒸发浪费）
6. 血煞炉手动连接主炉：照常手选、连接线绘制正确
7. 血煞炉纳入主炉：玩家先用血炉 Connect 按钮绑定主炉；补丁①生效后，范围内燃料充足且已绑定的血煞炉被纳入 `ConnectedDESTs`（共享 8 位上限；连接判定不看点阵位置，点阵内外都能连）。选中主炉时血炉有绿色辅助线（补丁④）
8. 邪道炼制（赤血丹/夜叉珍珠）：效率乘区按血炉数生效（检查面板剩余天数同步缩短）、正常出丹；血炉的 `riskyPercent` 风险项**不生效**，但摆放错误仍按原版炸炉判定（该炸照炸）
9. 正道炼制（灵气丹）：效率乘区按血炉数生效 + 检查面板显示风险警告；dev gizmo 验证 MTB = `RoundToInt(135 − 45×错误数/炉总数 − 45×riskyPercent)`（8炉1血炉=129、8炉8血炉=90）
9a. 无血炉（全普通副炉）：全对永不炸、摆错 MTB=90~129，与原版完全一致
9b. 摆错 + 血炉叠加：8炉全错+全血炉 → MTB=45；2炉全错+1血炉 → MTB≈68（比原版 90 更危险）
10. 炸炉开关关闭（AxolotlModSetting）：正道风险同步失效
11. 存档往返：血煞炉燃料/链接保持；卸载 mod 重进：血煞炉消失、无报错

## 11. 附录：期望计算（默认参数，灵气丹 50 点，全对摆放）

**速度公式**：`效率(n, n_blood) = (0.4762×n + 1.1905) × (1 + n_blood×0.125)` 点/天

| 场景 | 效率 | 灵气丹T | 回脉丹20 | 赤血丹15 | 夜叉珍珠10 |
|---|---|---|---|---|---|
| 8炉·无血炉 | 5.00 | 10.0 | 4.0 | 3.0 | 2.0 |
| 8炉·1血炉 | 5.63 | 8.9 | 3.6 | 2.7 | 1.8 |
| 8炉·4血炉 | 7.50 | 6.7 | 2.7 | 2.0 | 1.3 |
| 8炉·8血炉 | 10.0 | 5.0 | 2.0 | 1.5 | 1.0 |
| 1炉·1血炉 | 1.88 | 26.7 | 10.7 | 8.0 | 5.3 |

**正道成丹期望**（炸炉模型：进度清零+素材损失均值 3 个+可续炼，`P = 1−e^(−T/MTB)`，期望总时 = T/(1−P)）：

| 场景 | MTB | 单次T | 炸炉率 | 期望尝试 | 期望总时 | 期望素材损 |
|---|---|---|---|---|---|---|
| 8炉·无血炉 | 永不 | 10.0 | 0% | 1.00 | 10.0 | 0 |
| 8炉·1血炉 | 129 | 8.9 | 6.6% | 1.07 | 9.5 | 0.2 |
| 8炉·4血炉 | 112 | 6.7 | 5.8% | 1.06 | 7.1 | 0.2 |
| 8炉·8血炉 | 90 | 5.0 | 5.4% | 1.06 | 5.3 | 0.2 |
| 1炉·1血炉 | 90 | 26.7 | 25.6% | 1.34 | 35.8 | 1.0 |
| 1炉·无血炉 | 永不 | 30.0 | 0% | 1.00 | 30.0 | 0 |

**关键观察**（已作为设计取舍固化，见 4.4 补丁③）：
- **对冲**：8炉场景下血炉越多单次炸炉率反而越低（T 缩短快于 MTB 缩短）——血炉在高连接数下近乎纯赚
- **低配反噬**：1炉1血炉期望 35.8 > 无血炉 30，血炉负收益
- **邪道**（全对摆放时无血炉风险项；摆放错误仍按原版判定）：纯赚时间，每血炉 −11.1% 耗时（1/1.125）
