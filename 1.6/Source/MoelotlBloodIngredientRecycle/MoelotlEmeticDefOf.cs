using RimWorld;
using Verse;
using Verse.AI;

namespace MoelotlBloodIngredientRecycle
{
    /// <summary>
    /// 模组Def静态引用类（DefOf模式）
    /// 字段名必须与XML中的defName完全一致，游戏启动时自动注入
    /// </summary>
    [DefOf]
    public static class MoelotlEmeticDefOf
    {
        /// <summary>催吐药剂（物品）</summary>
        public static ThingDef MoelotlEmeticDrug;

        /// <summary>催吐（Hediff）</summary>
        public static HediffDef MoelotlEmeticHigh;

        /// <summary>呕吐中（Job）</summary>
        public static JobDef MoelotlEmeticVomit;

        /// <summary>吃了催吐药（Thought记忆）</summary>
        public static ThoughtDef MoelotlEmeticThought;

        /// <summary>静态构造：确保DefOf在游戏加载时正确初始化</summary>
        static MoelotlEmeticDefOf()
        {
            DefOfHelper.EnsureInitializedInCtor(typeof(MoelotlEmeticDefOf));
        }
    }
}
