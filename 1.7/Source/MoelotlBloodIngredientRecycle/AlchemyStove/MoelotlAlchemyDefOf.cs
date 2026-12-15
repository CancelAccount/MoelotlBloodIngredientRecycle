using RimWorld;
using Verse;

namespace MoelotlBloodIngredientRecycle
{
    /// <summary>
    /// 血煞炉的Def静态引用类。
    /// </summary>
    [DefOf]
    public static class MoelotlAlchemyDefOf
    {
        /// <summary>腐蚀肉块（来自FactionExpand）</summary>
        public static ThingDef Axolotl_BloodIngredient;

        /// <summary>血煞炉建筑</summary>
        public static ThingDef Moelotl_BloodDeputyStove;

        /// <summary>血煞炉装填Job</summary>
        public static JobDef Moelotl_FillBloodDeputyStove;

        /// <summary>血煞炉装填血雾特效</summary>
        public static FleckDef Moelotl_CorruptedFuelMist;

        /// <summary>魔化脉络hediff（FactionExpand，判定邪修身份）</summary>
        public static HediffDef Axolotl_OminousLotlQi;

        static MoelotlAlchemyDefOf()
        {
            DefOfHelper.EnsureInitializedInCtor(typeof(MoelotlAlchemyDefOf));
        }
    }
}
