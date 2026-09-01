using Axolotl;
using HarmonyLib;
using UnityEngine;
using Verse;

namespace MoelotlBloodIngredientRecycle
{
    /// <summary>
    /// 补丁④：DrawStoveGlow Prefix（skip original）。
    /// 血煞生效（主炉已连接血煞炉）时，主炉燃烧的火焰标志替换为血煞红色火焰贴图；
    /// 无血煞炉时原样放行（返回true走原版白色火焰）。
    /// </summary>
    [HarmonyPatch(typeof(Building_AlchemyStove_Neolithic), "DrawStoveGlow")]
    public static class Patch_AlchemyStoveGlow
    {
        /// <summary>缓存的红色火焰Graphic（首次使用时构造）</summary>
        private static Graphic redGlowGraphic;

        /// <summary>
        /// 血煞生效时替换绘制红色火焰。
        /// </summary>
        public static bool Prefix(Building_AlchemyStove_Neolithic __instance, Thing t)
        {
            if (AlchemyStoveBloodFuelHelper.GetBloodStoveCount(__instance) <= 0)
            {
                return true;
            }

            GetRedGlowGraphic().Draw(
                new Vector3(t.TrueCenter().x, t.TrueCenter().y + 10, t.TrueCenter().z),
                Rot4.North, t);
            return false;
        }

        /// <summary>构造/获取缓存的红色火焰Graphic（与原版同shader/同尺寸，仅换贴图）。</summary>
        private static Graphic GetRedGlowGraphic()
        {
            if (redGlowGraphic == null)
            {
                redGlowGraphic = new GraphicData
                {
                    texPath = "Moelotl_Glow/MoelotlBloodStove_Glow_Red",
                    graphicClass = typeof(Graphic_Single),
                    shaderType = ShaderTypeDefOf.MoteGlow,
                    color = Color.white,
                    drawSize = new Vector2(1.5f, 1.5f),
                }.Graphic;
            }
            return redGlowGraphic;
        }
    }
}
