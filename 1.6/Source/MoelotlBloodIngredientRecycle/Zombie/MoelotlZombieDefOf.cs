using RimWorld;
using Verse;
using Verse.AI;

namespace MoelotlBloodIngredientRecycle
{
    /// <summary>
    /// 僵尸扩展联动相关Def静态引用类（DefOf模式）。
    /// 字段名必须与XML中的defName完全一致，游戏启动时自动注入。
    /// </summary>
    [DefOf]
    public static class MoelotlZombieDefOf
    {
        /// <summary>喂食僵尸（Job）</summary>
        public static JobDef Moelotl_FeedZombieMeatPaste;

        /// <summary>静态构造：确保DefOf在游戏加载时正确初始化</summary>
        static MoelotlZombieDefOf()
        {
            DefOfHelper.EnsureInitializedInCtor(typeof(MoelotlZombieDefOf));
        }
    }
}
