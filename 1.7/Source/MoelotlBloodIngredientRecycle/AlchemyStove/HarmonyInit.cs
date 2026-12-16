using System;
using System.Linq;
using System.Reflection;
using Axolotl;
using HarmonyLib;
using RimWorld;
using Verse;

namespace MoelotlBloodIngredientRecycle
{
    /// <summary>
    /// Harmony补丁初始化与校验。
    /// PatchAll后校验3个核心机制补丁（PatchesReady）、2个纯视觉补丁（辅助线/红焰）
    /// 与1个食用心情预期补丁（邪修「厌恶的食物」显示，仅日志提示）。
    /// </summary>
    [StaticConstructorOnStartup]
    public static class HarmonyInit
    {
        public static bool PatchesReady { get; private set; }

        static HarmonyInit()
        {
            try
            {
                Harmony harmony = new Harmony("Cancelation.MoelotlBloodIngredientRecycle");
                harmony.PatchAll(Assembly.GetExecutingAssembly());

                MethodInfo connect = AccessTools.Method(typeof(Building_AlchemyStove_Neolithic),
                    nameof(Building_AlchemyStove_Neolithic.GetConnectedDest));
                MethodInfo efficiency = AccessTools.PropertyGetter(typeof(Building_AlchemyStove_Neolithic),
                    nameof(Building_AlchemyStove_Neolithic.ProgramEfficiencyPerTick));
                MethodInfo mtb = AccessTools.Method(typeof(Building_AlchemyStove_Neolithic),
                    nameof(Building_AlchemyStove_Neolithic.GetMTB_OutOfControl));
                MethodInfo connectLine = AccessTools.Method(typeof(Building_AlchemyStove_Neolithic),
                    "DrawAlchemyPointDestConnectLine");
                MethodInfo stoveGlow = AccessTools.Method(typeof(Building_AlchemyStove_Neolithic),
                    "DrawStoveGlow");
                MethodInfo foodMood = AccessTools.Method(typeof(FoodUtility),
                    nameof(FoodUtility.MoodFromIngesting));

                bool connectOk = HasPatch(harmony, connect);
                bool efficiencyOk = HasPatch(harmony, efficiency);
                bool mtbOk = HasPatch(harmony, mtb);
                bool connectLineOk = HasPatch(harmony, connectLine);
                bool stoveGlowOk = HasPatch(harmony, stoveGlow);
                bool foodMoodOk = HasPatch(harmony, foodMood);

                // 只有3个核心机制补丁决定血炉效果；辅助线/红色火焰/食用心情预期是纯表现与提示patch，失败只少视觉/提示
                PatchesReady = connectOk && efficiencyOk && mtbOk;

                // 初始化完毕日志：分项输出各补丁挂载状态与关键DefOf注入状态，便于在Player.log中定位问题
                ModLog.Msg(ModLogModule.Patch, "血煞炉初始化完毕：补丁[GetConnectedDest=" + connectOk
                    + ", 效率乘区=" + efficiencyOk
                    + ", MTB公式=" + mtbOk
                    + ", 连接辅助线(视觉)=" + connectLineOk
                    + ", 红色火焰(视觉)=" + stoveGlowOk
                    + ", 食用心情预期=" + foodMoodOk
                    + "] 核心PatchesReady=" + PatchesReady
                    + "；DefOf[血煞炉建筑=" + (MoelotlAlchemyDefOf.Moelotl_BloodDeputyStove != null)
                    + ", 装填Job=" + (MoelotlAlchemyDefOf.Moelotl_FillBloodDeputyStove != null)
                    + ", 血雾=" + (MoelotlAlchemyDefOf.Moelotl_CorruptedFuelMist != null)
                    + "]");
            }
            catch (Exception e)
            {
                PatchesReady = false;
                ModLog.Exception(ModLogModule.Patch, "血煞炉Harmony补丁初始化失败", e);
            }
        }

        private static bool HasPatch(Harmony harmony, MethodBase method)
        {
            if (harmony == null || method == null)
            {
                return false;
            }

            Patches info = Harmony.GetPatchInfo(method);
            if (info == null)
            {
                return false;
            }

            return (info.Prefixes != null && info.Prefixes.Any(p => p.owner == harmony.Id))
                || (info.Postfixes != null && info.Postfixes.Any(p => p.owner == harmony.Id))
                || (info.Transpilers != null && info.Transpilers.Any(p => p.owner == harmony.Id));
        }
    }
}
