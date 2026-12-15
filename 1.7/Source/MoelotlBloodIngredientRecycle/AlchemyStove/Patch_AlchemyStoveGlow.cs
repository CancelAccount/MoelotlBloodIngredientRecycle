using Axolotl;
using HarmonyLib;
using RimWorld;
using UnityEngine;
using Verse;

namespace MoelotlBloodIngredientRecycle
{
    /// <summary>
    /// 血煞生效（主炉已连接血煞炉）时，主炉燃烧的火焰标志替换为血焰贴图；
    /// 无血煞炉时原样放行（返回true走原版火焰）。
    /// </summary>
    [HarmonyPatch(typeof(Building_AlchemyStove_Neolithic), "DrawStoveGlow")]
    public static class Patch_AlchemyStoveGlow
    {
        /// <summary>红焰贴图相对路径（不含 Textures/ 前缀与扩展名）。</summary>
        private const string RedGlowTexPath = "Moelotl_Glow/MoelotlBloodStove_Glow_Red";

        /// <summary>缓存的红色火焰Graphic（首次使用时构造）</summary>
        private static Graphic redGlowGraphic;

        /// <summary>红焰贴图是否存在（null=尚未检测）。缺失时回退原版火焰，避免每帧报错。</summary>
        private static bool? redGlowTexExists;

        /// <summary>
        /// 血煞生效时替换绘制红色火焰；贴图缺失时回退原版火焰。
        /// </summary>
        public static bool Prefix(Building_AlchemyStove_Neolithic __instance, Thing t)
        {
            if (AlchemyStoveBloodFuelHelper.GetBloodStoveCount(__instance) <= 0)
            {
                return true;
            }

            // 兜底：红焰贴图尚未提供时放行原版绘制，避免日志报错与错误图
            Graphic glow = GetRedGlowGraphic();
            if (glow == null)
            {
                return true;
            }

            glow.Draw(
                new Vector3(t.TrueCenter().x, t.TrueCenter().y + 10, t.TrueCenter().z),
                Rot4.North, t);
            return false;
        }

        /// <summary>
        /// 构造/获取缓存的红色火焰Graphic（与原版同shader/同尺寸，仅换贴图）。
        /// 贴图不存在时返回 null（且只检测与告警一次），由调用方回退原版火焰。
        /// </summary>
        private static Graphic GetRedGlowGraphic()
        {
            if (redGlowTexExists == null)
            {
                redGlowTexExists = ContentFinder<Texture2D>.Get(RedGlowTexPath, false) != null;
                if (redGlowTexExists == false)
                {
                    ModLog.Warning("红焰贴图缺失（Textures/" + RedGlowTexPath
                        + "），血煞炉生效时主炉暂用原版火焰绘制。");
                }
            }
            if (redGlowTexExists == false)
            {
                return null;
            }

            if (redGlowGraphic == null)
            {
                redGlowGraphic = new GraphicData
                {
                    texPath = RedGlowTexPath,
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
