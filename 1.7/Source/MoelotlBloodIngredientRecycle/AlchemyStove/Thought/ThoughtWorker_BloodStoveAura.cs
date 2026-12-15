using Axolotl;
using RimWorld;
using Verse;

namespace MoelotlBloodIngredientRecycle
{
    /// <summary>
    /// 血煞炉心情光环：血煞炉"运行"（有燃料 + 绑定主炉 + 主炉正在炼制）时，
    /// 周围指定半径内的角色受影响——有魔化脉络（Axolotl_OminousLotlQi）的邪修
    /// 获得正面心情（stage0），其余角色获得负面心情（stage1）。
    /// 参考原版 ThoughtWorker_BioferriteGenerator 的"遍历同def建筑+距离判定"模式。
    /// </summary>
    public class ThoughtWorker_BloodStoveAura : ThoughtWorker
    {
        /// <summary>
        /// 每tick对每个有心情需求的pawn调用；返回激活的stage索引或inactive。
        /// </summary>
        protected override ThoughtState CurrentStateInternal(Pawn p)
        {
            if (p == null || p.MapHeld == null || p.health == null)
            {
                return false;
            }

            ThingDef stoveDef = MoelotlAlchemyDefOf.Moelotl_BloodDeputyStove;
            if (stoveDef == null)
            {
                return false;
            }

            ModExtension_BloodFuel ext = stoveDef.GetModExtension<ModExtension_BloodFuel>();
            if (ext == null)
            {
                return false;
            }

            foreach (Thing thing in p.MapHeld.listerThings.ThingsOfDef(stoveDef))
            {
                if (thing is not Building_BloodDeputyStove stove)
                {
                    continue;
                }

                // 1.有燃料（RefineFuelCount > 0）
                if (!stove.IsHaveEnoughFuel)
                {
                    continue;
                }

                // 2.绑定主炉且主炉未被拆除（ConnectedALST 可能为 null）
                Building_AlchemyStove_Neolithic alst = stove.ConnectedALST;
                if (alst == null || alst.DestroyedOrNull())
                {
                    continue;
                }

                // 3.主炉正在炼制（IsStart=true 时主炉每60tick抽取副炉燃料，即"正在燃烧"）
                if (!alst.IsStart)
                {
                    continue;
                }

                if (p.PositionHeld.InHorDistOf(stove.Position, ext.moodRadius))
                {
                    bool isEvil = IsEvilCultivator(p);
                    return ThoughtState.ActiveAtStage(isEvil ? 0 : 1);
                }
            }

            return false;
        }

        /// <summary>判断是否为邪修：是否挂载魔化脉络hediff（来自FactionExpand）。</summary>
        private static bool IsEvilCultivator(Pawn p)
        {
            HediffDef evilHediff = MoelotlAlchemyDefOf.Axolotl_OminousLotlQi;
            return evilHediff != null && p.health.hediffSet.HasHediff(evilHediff);
        }
    }
}
