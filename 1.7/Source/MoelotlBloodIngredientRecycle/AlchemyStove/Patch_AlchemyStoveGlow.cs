using System;
using Axolotl;
using HarmonyLib;
using RimWorld;
using UnityEngine;
using Verse;

namespace MoelotlBloodIngredientRecycle
{
    /// <summary>
    /// 血煞生效（主炉已连接血煞炉）时，主炉自身与血煞炉副炉的火焰标志替换为血焰贴图；
    /// 无血煞炉、或绘制对象是普通副炉（萌螈本体返魂炉）时原样放行（返回 true 走原版火焰）。
    ///
    /// 红焰贴图是无外发光的 straight-alpha 剪影：RGB 为恒定深血红，alpha 为焰形遮罩。
    /// 外发光由 1.7 GLSL ShaderDef "MoelotlBloodFlameGlow" 实时计算
    /// （7 圈 × 8 方向邻域 alpha 扩散 + 时间驱动的呼吸/闪烁），不烘进贴图。
    /// 自定义 Shader 不可用时回退内置 MoteGlow：贴图仍能显示无光晕的红色剪影；
    /// 贴图不存在时返回 null，由调用方回退原版炉火。
    /// </summary>
    [HarmonyPatch(typeof(Building_AlchemyStove_Neolithic), "DrawStoveGlow")]
    public static class Patch_AlchemyStoveGlow
    {
        /// <summary>红焰贴图相对路径（不含 Textures/ 前缀与扩展名）。</summary>
        private const string RedGlowTexPath = "Moelotl_Glow/MoelotlBloodStove_Glow_Red";

        /// <summary>1.7 自定义动态辉光 ShaderDef / ShaderTypeDef 的 defName（两者同名）。</summary>
        private const string GlowShaderDefName = "MoelotlBloodFlameGlow";

        // 与 1.7/Shaders/MoelotlBloodFlameGlow.frag.glsl 的 MaterialUniforms 保持一致。
        private static readonly int GlowColorId = Shader.PropertyToID("_GlowColor");
        private static readonly int GlowStrengthId = Shader.PropertyToID("_GlowStrength");
        private static readonly int GlowRadiusId = Shader.PropertyToID("_GlowRadius");
        private static readonly int GlowFlickerId = Shader.PropertyToID("_GlowFlicker");
        private static readonly int GameSecondsId = Shader.PropertyToID("_GameSeconds");

        private static readonly Color GlowColor = new Color(1.0f, 0.0f, 0.0f, 1.0f);
        // 2026-12-18：1.35 → 1.5，略微提高辉光亮度表现。
        private const float GlowStrength = 1.5f;
        private const float GlowRadius = 1.0f;
        private const float GlowFlicker = 0.15f;

        /// <summary>缓存的红色火焰 Graphic（首次使用时构造）。</summary>
        private static Graphic redGlowGraphic;

        /// <summary>仅在使用自定义 Shader 时缓存，用于每帧写入 _GameSeconds。</summary>
        private static Material redGlowMaterial;

        /// <summary>当前缓存的 redGlowGraphic 是否使用自定义动态辉光 Shader。</summary>
        private static bool redGlowUsesCustomShader;

        /// <summary>红焰贴图是否存在（null=尚未检测）。缺失时回退原版火焰，避免每帧报错。</summary>
        private static bool? redGlowTexExists;

        /// <summary>自定义 Shader 是否已成功注册（null=尚未检测）；只告警一次。</summary>
        private static bool? customGlowShaderUsable;

        /// <summary>
        /// 血煞生效时替换绘制红色火焰；贴图缺失时回退原版火焰。
        /// </summary>
        public static bool Prefix(Building_AlchemyStove_Neolithic __instance, Thing t)
        {
            // 上游 DrawAt 在炼制时会对「主炉自身」和「每一座已连接副炉」各调用一次本方法；
            // 必须按被绘制的 Thing 区分，否则主炉同时连接普通返魂炉与血煞炉时，
            // 普通返魂炉的炉火也会被一并染成红焰。仅主炉自身与血煞炉副炉使用红焰。
            if (!ReferenceEquals(t, __instance) && !(t is Building_BloodDeputyStove))
            {
                return true;
            }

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

            if (redGlowUsesCustomShader && redGlowMaterial != null)
            {
                // 驱动 shader 内的呼吸/闪烁；Graphic_Single.Draw 不带 per-draw 参数，直接改共享材质。
                redGlowMaterial.SetFloat(GameSecondsId, Time.time);
            }

            glow.Draw(
                new Vector3(t.TrueCenter().x, t.TrueCenter().y + 10, t.TrueCenter().z),
                Rot4.North, t);
            return false;
        }

        /// <summary>
        /// 判断 1.7 GLSL 动态辉光 Shader 是否已经通过 ShaderDefRegistry 注册。
        /// 1.7 中 ShaderDef 必须同时存在且在 Waylith.Rendering.ShaderRegistry 中解析成功，
        /// 否则 ShaderDef.Shader 只会返回未绑定的占位 Shader。
        /// </summary>
        private static bool IsCustomGlowShaderUsable()
        {
            if (customGlowShaderUsable.HasValue)
            {
                return customGlowShaderUsable.Value;
            }

            bool usable = false;
            try
            {
                ShaderDef shaderDef = DefDatabase<ShaderDef>.GetNamedSilentFail(GlowShaderDefName);
                if (shaderDef == null)
                {
                    ModLog.Warn(ModLogModule.Visual, "红焰动态辉光 ShaderDef '" + GlowShaderDefName
                        + "' 未加载（检查 1.7/Defs/ShaderDefs/MoelotlBloodFlameGlow.xml），"
                        + "将回退内置 MoteGlow：红色焰形可见，但无动态外发光。");
                }
                else if (!Waylith.Rendering.ShaderRegistry.TryResolve(GlowShaderDefName, out _))
                {
                    ModLog.Warn(ModLogModule.Visual, "红焰动态辉光 ShaderDef '" + GlowShaderDefName
                        + "' 已加载但未注册进 Waylith ShaderRegistry（检查 1.7/Shaders/MoelotlBloodFlameGlow.frag.glsl"
                        + " 是否存在且 GLSL 编译通过），将回退内置 MoteGlow：红色焰形可见，但无动态外发光。");
                }
                else
                {
                    usable = shaderDef.Shader != null;
                    if (!usable)
                    {
                        ModLog.Warn(ModLogModule.Visual, "红焰动态辉光 ShaderDef '" + GlowShaderDefName
                            + "' 的 Shader 实例为空，将回退内置 MoteGlow。");
                    }
                }
            }
            catch (Exception e)
            {
                ModLog.Warn(ModLogModule.Visual, "解析红焰动态辉光 Shader 失败，将回退内置 MoteGlow：" + e);
            }

            customGlowShaderUsable = usable;
            return usable;
        }

        /// <summary>
        /// 构造/获取缓存的红色火焰 Graphic（drawSize 1.5×1.5，与上游炉火一致）。
        /// 优先用自定义动态辉光 Shader；其不可用时回退内置 MoteGlow（只显示无光晕剪影）。
        /// 贴图不存在时返回 null（只检测与告警一次）。
        /// </summary>
        private static Graphic GetRedGlowGraphic()
        {
            if (redGlowTexExists == null)
            {
                redGlowTexExists = ContentFinder<Texture2D>.Get(RedGlowTexPath, false) != null;
                if (redGlowTexExists == false)
                {
                    ModLog.Warn(ModLogModule.Visual, "红焰贴图缺失（Textures/" + RedGlowTexPath
                        + "），血煞炉生效时主炉暂用原版火焰绘制。");
                }
            }
            if (redGlowTexExists == false)
            {
                return null;
            }

            if (redGlowGraphic == null)
            {
                bool useCustom = IsCustomGlowShaderUsable();
                ShaderTypeDef glowShaderType = null;
                if (useCustom)
                {
                    glowShaderType = DefDatabase<ShaderTypeDef>.GetNamedSilentFail(GlowShaderDefName);
                    if (glowShaderType == null)
                    {
                        ModLog.Warn(ModLogModule.Visual, "红焰动态辉光 ShaderTypeDef '" + GlowShaderDefName
                            + "' 未加载（检查 1.7/Defs/ShaderTypeDefs/MoelotlBloodFlameGlow.xml），"
                            + "将回退内置 MoteGlow。");
                        useCustom = false;
                    }
                }

                if (!useCustom)
                {
                    // 回退：原版 MoteGlow + 无外发光贴图 → 只有红色剪影，没有动态光晕。
                    glowShaderType = ShaderTypeDefOf.MoteGlow;
                }

                redGlowGraphic = new GraphicData
                {
                    texPath = RedGlowTexPath,
                    graphicClass = typeof(Graphic_Single),
                    shaderType = glowShaderType,
                    color = Color.white,
                    drawSize = new Vector2(1.5f, 1.5f),
                }.Graphic;

                redGlowUsesCustomShader = useCustom;
                redGlowMaterial = useCustom ? redGlowGraphic.MatSingle : null;
                if (useCustom && redGlowMaterial == null)
                {
                    ModLog.Warn(ModLogModule.Visual, "红焰动态辉光 Graphic 创建后没有可用 Material，将回退内置 MoteGlow。");
                    redGlowUsesCustomShader = false;
                    redGlowMaterial = null;
                }

                if (redGlowMaterial != null)
                {
                    redGlowMaterial.SetColor(GlowColorId, GlowColor);
                    redGlowMaterial.SetFloat(GlowStrengthId, GlowStrength);
                    redGlowMaterial.SetFloat(GlowRadiusId, GlowRadius);
                    redGlowMaterial.SetFloat(GlowFlickerId, GlowFlicker);
                    redGlowMaterial.SetFloat(GameSecondsId, 0.0f);
                    ModLog.Msg(ModLogModule.Visual, "红焰动态辉光已启用（ShaderDef=" + GlowShaderDefName
                        + "）：邻域 alpha 扩散 + 时间呼吸/闪烁。");
                }
                else
                {
                    ModLog.Msg(ModLogModule.Visual, "红焰以无外发光剪影显示（内置 MoteGlow 回退）；未启用动态辉光。");
                }
            }
            return redGlowGraphic;
        }
    }
}
