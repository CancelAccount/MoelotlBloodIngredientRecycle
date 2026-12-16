using System.Collections.Generic;
using HarmonyLib;
using RimWorld;
using Verse;

namespace MoelotlBloodIngredientRecycle
{
    /// <summary>
    /// 修正「食用前的心情预期」：原版 FoodUtility.MoodFromIngesting 只读
    /// ThoughtDef.stages[0] 的 baseMoodEffect（本模组为普通角色 -10），
    /// 而实际食用时要么被邪修切到 stage1（+6），要么被苦行者等
    /// ThoughtDef.nullifyingTraits 豁免为 0（Thought_Memory.MoodOffset 里 ThoughtNullified 直接返回 0）。
    /// 预期与实际不一致会让右键食物时菜单误标「(厌恶的食物)」、囚犯/病人喂食提示也误报负心情。
    /// 此 Postfix 只在「该食物确实触发本想法」且角色为邪修或该想法被豁免时修正预估值。
    /// </summary>
    [HarmonyPatch(typeof(FoodUtility), nameof(FoodUtility.MoodFromIngesting))]
    public static class Patch_FoodUtilityMoodFromIngesting
    {
        /// <summary>腐蚀肉糜食用想法 defName（Def 定义在 Defs/ThoughtDef/MoelotlCorruptedMeatPaste.xml）。</summary>
        private const string CorruptedThoughtDefName = "AteCorruptedMeatPaste";

        /// <summary>缓存的腐蚀肉糜食用 ThoughtDef（首次访问时解析）。</summary>
        private static ThoughtDef corruptedThought;

        /// <summary>腐蚀肉糜食用 ThoughtDef；缺失时返回 null，补丁整体不介入。</summary>
        private static ThoughtDef CorruptedThought
        {
            get
            {
                if (corruptedThought == null)
                {
                    corruptedThought = DefDatabase<ThoughtDef>.GetNamedSilentFail(CorruptedThoughtDefName);
                }
                return corruptedThought;
            }
        }

        /// <summary>
        /// 按实际结算口径修正预期：
        /// ① 想法被豁免（苦行者 Ascetic 等 nullifyingTraits，以及 nullifyingHediff/Precept/Gene）→ 扣掉原版预加的 stage0 值，视为 0；
        /// ② 未豁免且为邪修 → 把 stage0 换成 stage1（加上两者差值）。
        /// 其他角色（普通 -10）保持原版，不动。
        /// </summary>
        public static void Postfix(Pawn ingester, Thing foodSource, ThingDef foodDef, ref float __result)
        {
            // 无目标 pawn/食物时无从判定
            if (ingester == null || foodSource == null)
            {
                return;
            }

            ThoughtDef thought = CorruptedThought;
            if (thought == null || thought.stages == null || thought.stages.Count == 0)
            {
                return;
            }

            // 与 Thought_Memory.MoodOffset 同口径：苦行者等豁免来源统一由 ThoughtNullified 判定
            bool nullified = ThoughtUtility.ThoughtNullified(ingester, thought);
            bool evil = !nullified && Thought_Memory_CorruptedMeatPaste.IsEvilCultivator(ingester);

            // 普通角色走原版；邪修阶段缺失时同样不改
            if (!nullified && (!evil || thought.stages.Count < 2))
            {
                return;
            }

            // 邪修加成只在预期为负（会显示「厌恶」）时才需要修正；豁免情形始终修正，保证喂食提示准确
            if (!nullified && __result >= 0f)
            {
                return;
            }

            // 只有本食物真的会触发该想法（直接食用或作为料理原料）时才修正
            List<FoodUtility.ThoughtFromIngesting> thoughts =
                FoodUtility.ThoughtsFromIngesting(ingester, foodSource, foodDef);
            if (thoughts == null)
            {
                return;
            }

            for (int i = 0; i < thoughts.Count; i++)
            {
                if (thoughts[i].thought != thought)
                {
                    continue;
                }

                if (nullified)
                {
                    // 原版按 stage0（-10）累加，但实际 MoodOffset 为 0 → 扣回该贡献
                    __result -= thought.stages[0].baseMoodEffect;
                }
                else
                {
                    // 保持原版对其他想法的累加不变，只替换本想法为邪修阶段数值
                    __result += thought.stages[1].baseMoodEffect - thought.stages[0].baseMoodEffect;
                }
                return;
            }
        }
    }
}
