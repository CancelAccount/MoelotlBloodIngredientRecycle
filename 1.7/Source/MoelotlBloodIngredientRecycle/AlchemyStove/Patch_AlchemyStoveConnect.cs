using System.Collections.Generic;
using System.Linq;
using Axolotl;
using HarmonyLib;
using RimWorld;
using Verse;

namespace MoelotlBloodIngredientRecycle
{
    /// <summary>
    /// 补丁④：DrawAlchemyPointDestConnectLine Postfix。
    /// 原方法只扫描普通副炉def画选中辅助线；这里补画已绑定本主炉的血煞炉连线，
    /// 规则与原版一致：范围内+视线+已绑定即画线，点阵位置上画粗线。
    /// </summary>
    [HarmonyPatch(typeof(Building_AlchemyStove_Neolithic), "DrawAlchemyPointDestConnectLine")]
    public static class Patch_AlchemyStoveConnectLine
    {
        [HarmonyPostfix]
        public static void Postfix(Building_AlchemyStove_Neolithic __instance)
        {
            if (__instance == null || __instance.Map == null)
            {
                return;
            }

            ModExtension_AlchemyStove_Parms_Neolithic parms = __instance.ModExtension_AlchemyStove_Parms;
            if (parms == null)
            {
                return;
            }

            ThingDef bloodStoveDef = MoelotlAlchemyDefOf.Moelotl_BloodDeputyStove;
            if (bloodStoveDef == null)
            {
                return;
            }

            List<Building> buildings = __instance.Map.listerBuildings.AllBuildingsColonistOfDef(bloodStoveDef);
            if (buildings == null)
            {
                return;
            }

            foreach (Building building in buildings)
            {
                Building_DeputyStove_Neolithic dest = building as Building_DeputyStove_Neolithic;
                if (dest == null || dest.ConnectedALST == null || !dest.ConnectedALST.Equals(__instance))
                {
                    continue;
                }
                if (!dest.Position.InHorDistOf(__instance.Position, parms.connectRange))
                {
                    continue;
                }
                if (!GenSight.LineOfSightToThing(dest.Position, __instance, __instance.Map))
                {
                    continue;
                }

                if (Building_AlchemyStove_Neolithic.GetAlchemyPoint(__instance.Position).Contains(dest.Position))
                {
                    GenDraw.DrawLineBetween(__instance.TrueCenter(), dest.TrueCenter(), SimpleColor.Green, 0.6f);
                }
                else
                {
                    GenDraw.DrawLineBetween(__instance.TrueCenter(), dest.TrueCenter(), SimpleColor.Green);
                }
            }
        }
    }

    /// <summary>
    /// 补丁①：GetConnectedDest Postfix。
    /// 原方法只扫描普通副炉def；这里补扫已绑定本主炉的血煞炉，共享8个连接位。
    /// </summary>
    [HarmonyPatch(typeof(Building_AlchemyStove_Neolithic), nameof(Building_AlchemyStove_Neolithic.GetConnectedDest))]
    public static class Patch_AlchemyStoveConnect
    {
        [HarmonyPostfix]
        public static void Postfix(Building_AlchemyStove_Neolithic __instance)
        {
            if (__instance == null || __instance.Map == null || __instance.ConnectedDESTs == null)
            {
                return;
            }

            ModExtension_AlchemyStove_Parms_Neolithic parms = __instance.ModExtension_AlchemyStove_Parms;
            if (parms == null || parms.maxConnectDESTCount <= 0)
            {
                return;
            }

            int freeSlots = parms.maxConnectDESTCount - __instance.ConnectedDESTs.Count;
            if (freeSlots <= 0)
            {
                return;
            }

            ThingDef bloodStoveDef = MoelotlAlchemyDefOf.Moelotl_BloodDeputyStove;
            if (bloodStoveDef == null)
            {
                return;
            }

            List<Building> buildings = __instance.Map.listerBuildings.AllBuildingsColonistOfDef(bloodStoveDef);
            if (buildings == null)
            {
                return;
            }

            for (int i = 0; i < buildings.Count && freeSlots > 0; i++)
            {
                Building_DeputyStove_Neolithic dest = buildings[i] as Building_DeputyStove_Neolithic;
                if (dest == null || __instance.ConnectedDESTs.Contains(dest))
                {
                    continue;
                }
                if (!__instance.IsDestCanConnect(dest))
                {
                    continue;
                }

                __instance.ConnectedDESTs.Add(dest);
                freeSlots--;
            }
        }
    }
}
