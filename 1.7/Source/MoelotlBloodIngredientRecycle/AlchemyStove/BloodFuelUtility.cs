using RimWorld;
using UnityEngine;
using Verse;

namespace MoelotlBloodIngredientRecycle
{
    /// <summary>
    /// 血煞炉燃料定价/装填数量查询工具。
    /// WorkGiver validator 与 JobDriver 共用，逻辑集中。
    /// </summary>
    public static class BloodFuelUtility
    {
        /// <summary>异象 DLC 实体尸体分类 defName（Anomaly 可选，分类不在 ThingCategoryDefOf 中，按名查找）</summary>
        private const string EntityCorpsesCategoryDefName = "CorpsesEntity";

        /// <summary>腐蚀肉块 defName（FactionExpand 硬依赖，DefOf 缺失时按名兜底）</summary>
        private const string BloodIngredientDefName = "Axolotl_BloodIngredient";

        /// <summary>
        /// 获取腐蚀肉块 def：优先 DefOf，缺失时回退按名查找（防御 DefOf 未绑定或热重载时序问题）。
        /// </summary>
        public static ThingDef GetBloodIngredientDef()
        {
            ThingDef def = MoelotlAlchemyDefOf.Axolotl_BloodIngredient;
            if (def == null)
            {
                def = DefDatabase<ThingDef>.GetNamedSilentFail(BloodIngredientDefName);
            }
            return def;
        }

        /// <summary>
        /// 获取异象实体尸体分类；异象 DLC 未启用或未加载时返回 null。
        /// </summary>
        public static ThingCategoryDef GetEntityCorpsesCategory()
        {
            return DefDatabase<ThingCategoryDef>.GetNamedSilentFail(EntityCorpsesCategoryDefName);
        }

        /// <summary>
        /// 判断物品是否为异象实体尸体：必须为 Corpse 且 thingCategories 含 CorpsesEntity。
        /// </summary>
        public static bool IsEntityCorpse(Thing thing)
        {
            if (!(thing is Corpse))
            {
                return false;
            }

            ThingCategoryDef category = GetEntityCorpsesCategory();
            if (category == null || thing.def.thingCategories == null)
            {
                return false;
            }

            return thing.def.thingCategories.Contains(category);
        }

        /// <summary>
        /// 获取单个燃料物品的燃料点数（堆叠材料单价）。
        /// ①腐蚀肉块 → chunkFuelPerPiece；
        /// ②定价表命中 → 表值；
        /// ③否则返回0（不可装填）。
        /// </summary>
        public static float GetFuelPerPiece(ThingDef fuelDef)
        {
            if (fuelDef == null)
            {
                return 0f;
            }

            ModExtension_BloodFuel ext = GetBloodFuelExtension();
            if (ext == null)
            {
                return 0f;
            }

            // ①腐蚀肉块（FactionExpand硬依赖，此处为防御性判空）
            ThingDef bloodIngredient = GetBloodIngredientDef();
            if (bloodIngredient != null && fuelDef == bloodIngredient)
            {
                return ext.chunkFuelPerPiece;
            }

            // ②定价表
            if (ext.fuelDefs != null)
            {
                for (int i = 0; i < ext.fuelDefs.Count; i++)
                {
                    FuelPriceEntry entry = ext.fuelDefs[i];
                    if (entry != null && entry.def == fuelDef)
                    {
                        return entry.fuelPerPiece;
                    }
                }
            }

            return 0f;
        }

        /// <summary>
        /// 获取物品实际携带燃料点数：
        /// 异象实体尸体按普通副炉公式（体型 × 躯体完整度 × 倍率）折算；
        /// 其余物品按堆叠数 × 单价折算；不可装填返回 0。
        /// </summary>
        public static float GetFuelPoints(Thing fuel)
        {
            if (fuel == null)
            {
                return 0f;
            }

            if (fuel is Corpse)
            {
                return GetEntityCorpseFuelPoints(fuel, GetBloodFuelExtension());
            }

            return fuel.stackCount * GetFuelPerPiece(fuel.def);
        }

        /// <summary>
        /// 计算本次装填要搬运的数量：
        /// 异象实体尸体不可拆分，固定 1；堆叠燃料按剩余容量封顶，不超过 stackLimit，至少为 1。
        /// </summary>
        public static int GetFillCount(Building_BloodDeputyStove dest, Thing fuel)
        {
            if (dest == null || fuel == null)
            {
                return 0;
            }

            if (fuel is Corpse)
            {
                return GetFuelPoints(fuel) > 0f ? 1 : 0;
            }

            float price = GetFuelPerPiece(fuel.def);
            if (price <= 0f)
            {
                return 0;
            }

            float remaining = dest.RefineFuelCountMax - dest.RefineFuelCount;
            int count = Mathf.CeilToInt(remaining / price);
            count = Mathf.Min(count, fuel.def.stackLimit);
            return Mathf.Max(count, 1);
        }

        /// <summary>
        /// 获取血煞炉的 ModExtension_BloodFuel 配置；def 或扩展缺失时返回 null。
        /// </summary>
        private static ModExtension_BloodFuel GetBloodFuelExtension()
        {
            ThingDef stoveDef = MoelotlAlchemyDefOf.Moelotl_BloodDeputyStove;
            if (stoveDef == null)
            {
                return null;
            }

            return stoveDef.GetModExtension<ModExtension_BloodFuel>();
        }

        /// <summary>
        /// 按普通副炉 AddFule(Thing) 公式计算异象实体尸体的燃料点数：
        /// 体型 × 躯体完整度 × 配置倍率；非异象实体尸体或数据缺失返回 0。
        /// </summary>
        private static float GetEntityCorpseFuelPoints(Thing thing, ModExtension_BloodFuel ext)
        {
            if (ext == null || !IsEntityCorpse(thing))
            {
                return 0f;
            }

            Corpse corpse = (Corpse)thing;
            Pawn innerPawn = corpse.InnerPawn;
            if (innerPawn == null || innerPawn.health?.hediffSet == null || innerPawn.RaceProps?.body == null)
            {
                return 0f;
            }

            BodyPartRecord corePart = innerPawn.RaceProps.body.corePart;
            if (corePart == null)
            {
                return 0f;
            }

            float coverage = innerPawn.health.hediffSet.GetCoverageOfNotMissingNaturalParts(corePart);
            float points = innerPawn.def.race.baseBodySize * coverage * ext.entityCorpseFuelMultiplier;
            return points > 0f ? points : 0f;
        }
    }
}
