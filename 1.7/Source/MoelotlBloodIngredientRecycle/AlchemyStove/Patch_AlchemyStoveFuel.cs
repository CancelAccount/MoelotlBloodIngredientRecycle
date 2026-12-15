using Axolotl;
using HarmonyLib;
using UnityEngine;
using Verse;

namespace MoelotlBloodIngredientRecycle
{
    /// <summary>
    /// 补丁②：get_ProgramEfficiencyPerTick Postfix。
    /// 每连接一个血煞炉，主炉效率乘区+speedPerBloodStove（无血炉时原样放行）。
    /// </summary>
    [HarmonyPatch(typeof(Building_AlchemyStove_Neolithic),
        nameof(Building_AlchemyStove_Neolithic.ProgramEfficiencyPerTick), MethodType.Getter)]
    public static class Patch_AlchemyStoveEfficiency
    {
        [HarmonyPostfix]
        public static void Postfix(Building_AlchemyStove_Neolithic __instance, ref float __result)
        {
            int bloodCount = AlchemyStoveBloodFuelHelper.GetBloodStoveCount(__instance);
            if (bloodCount <= 0)
            {
                return;
            }

            ModExtension_CorruptedMeatPasteFuel ext = AlchemyStoveBloodFuelHelper.GetFuelSettings(__instance);
            if (ext == null)
            {
                return;
            }

            __result *= 1f + bloodCount * ext.speedPerBloodStove;
        }
    }

    /// <summary>
    /// 补丁③：GetMTB_OutOfControl Prefix（skip original）。
    /// 正道丹药+血炉：错误比例分母=当前已连接炉总数，追加血炉占比风险项；
    /// 邪道丹药只豁免血炉风险项，摆放错误仍走原版判定；
    /// 无血炉：完全走原版。
    /// </summary>
    [HarmonyPatch(typeof(Building_AlchemyStove_Neolithic), nameof(Building_AlchemyStove_Neolithic.GetMTB_OutOfControl))]
    public static class Patch_AlchemyStoveMTB
    {
        [HarmonyPrefix]
        public static bool Prefix(Building_AlchemyStove_Neolithic __instance, out int mtbDays, ref bool __result)
        {
            // C# out参数必须在所有路径赋值；return true分支由原方法重新赋值
            mtbDays = 0;

            if (__instance == null || __instance.ConnectedDESTs == null)
            {
                return true;
            }

            if (__instance.TargetPill == null)
            {
                return true;
            }

            int bloodCount = AlchemyStoveBloodFuelHelper.GetBloodStoveCount(__instance);
            if (bloodCount <= 0)
            {
                return true;
            }

            // 邪道：只豁免血炉带来的riskyPercent风险项，摆放错误仍按原版炸炉判定
            if (AlchemyStoveBloodFuelHelper.IsEvilPill(__instance.TargetPill))
            {
                return true;
            }

            ModExtension_CorruptedMeatPasteFuel ext = AlchemyStoveBloodFuelHelper.GetFuelSettings(__instance);
            if (ext == null)
            {
                return true;
            }

            int total = __instance.ConnectedDESTs.Count;
            if (total <= 0)
            {
                return true;
            }

            int wrong = AlchemyStoveBloodFuelHelper.GetWrongPositionCount(__instance);
            float errorPercent = wrong / (float)total;
            float riskyPercent = bloodCount / (float)total;

            mtbDays = Mathf.RoundToInt(
                ext.baseMTB
                - errorPercent * ext.stoveErrorCost
                - riskyPercent * ext.bloodRiskCost);

            // 有血炉时即使全对摆放也进入炸炉判定（血煞反噬压过摆放水平）
            __result = true;
            return false;
        }
    }
}
