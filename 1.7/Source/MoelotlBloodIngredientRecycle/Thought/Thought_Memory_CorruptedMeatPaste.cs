using RimWorld;
using Verse;

namespace MoelotlBloodIngredientRecycle
{
    /// <summary>
    /// 腐蚀肉糜食用记忆：按是否邪修切换心情阶段。
    /// stage0 = 普通角色（心情惩罚，数值在 ThoughtDef 配置）；
    /// stage1 = 邪修（挂载魔化脉络 Axolotl_OminousLotlQi，心情加成，数值在 ThoughtDef 配置）。
    /// </summary>
    public class Thought_Memory_CorruptedMeatPaste : Thought_Memory
    {
        /// <summary>邪修阶段在 ThoughtDef.stages 中的索引（第二个阶段）。</summary>
        private const int EvilStageIndex = 1;

        /// <summary>
        /// 当前阶段：邪修且 ThoughtDef 配有两个以上阶段时取邪修阶段，否则沿用原阶段。
        /// 苦行者豁免仍由 ThoughtUtility.ThoughtNullified 统一处理，无需在此介入。
        /// </summary>
        public override int CurStageIndex
        {
            get
            {
                int baseIndex = base.CurStageIndex;
                // 防越界：ThoughtDef 未配置邪修阶段时保持原行为
                if (def == null || def.stages == null || def.stages.Count <= EvilStageIndex)
                {
                    return baseIndex;
                }
                return IsEvilCultivator(pawn) ? EvilStageIndex : baseIndex;
            }
        }

        /// <summary>判断是否为邪修：是否挂载魔化脉络 hediff（来自 FactionExpand）。</summary>
        private static bool IsEvilCultivator(Pawn p)
        {
            HediffDef evilHediff = MoelotlAlchemyDefOf.Axolotl_OminousLotlQi;
            return p != null && p.health != null && evilHediff != null
                && p.health.hediffSet.HasHediff(evilHediff);
        }
    }
}
