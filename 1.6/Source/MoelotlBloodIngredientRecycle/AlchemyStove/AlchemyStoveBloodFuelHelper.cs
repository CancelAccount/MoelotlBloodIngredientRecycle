using System.Collections.Generic;
using System.Linq;
using Axolotl;
using Verse;

namespace MoelotlBloodIngredientRecycle
{
    /// <summary>
    /// 血煞炉主炉效果共用工具。
    /// </summary>
    public static class AlchemyStoveBloodFuelHelper
    {
        /// <summary>统计主炉已连接炉中的血煞炉个数。</summary>
        public static int GetBloodStoveCount(Building_AlchemyStove_Neolithic stove)
        {
            if (stove == null || stove.ConnectedDESTs == null)
            {
                return 0;
            }

            int count = 0;
            for (int i = 0; i < stove.ConnectedDESTs.Count; i++)
            {
                if (stove.ConnectedDESTs[i] is Building_BloodDeputyStove)
                {
                    count++;
                }
            }
            return count;
        }

        /// <summary>获取主炉挂载的血煞燃料数值配置。</summary>
        public static ModExtension_CorruptedMeatPasteFuel GetFuelSettings(Building_AlchemyStove_Neolithic stove)
        {
            if (stove == null || stove.def == null)
            {
                return null;
            }
            return stove.def.GetModExtension<ModExtension_CorruptedMeatPasteFuel>();
        }

        /// <summary>判断丹药是否为邪道（无标记comp默认视为正道）。</summary>
        public static bool IsEvilPill(ThingDef pillDef)
        {
            return pillDef != null
                && pillDef.GetCompProperties<CompProperties_PillAlignment>()?.isEvilPill == true;
        }

        /// <summary>数摆放错误的已连接炉（判据与原版GetMTB_OutOfControl一致）。</summary>
        public static int GetWrongPositionCount(Building_AlchemyStove_Neolithic stove)
        {
            if (stove == null || stove.ConnectedDESTs == null)
            {
                return 0;
            }

            List<IntVec3> alchemyPoints = Building_AlchemyStove_Neolithic
                .GetAlchemyPoint(stove.Position)
                .ToList();

            int wrong = 0;
            for (int i = 0; i < stove.ConnectedDESTs.Count; i++)
            {
                Building_DeputyStove_Base dest = stove.ConnectedDESTs[i];
                if (dest != null && !alchemyPoints.Contains(dest.Position))
                {
                    wrong++;
                }
            }
            return wrong;
        }
    }
}
