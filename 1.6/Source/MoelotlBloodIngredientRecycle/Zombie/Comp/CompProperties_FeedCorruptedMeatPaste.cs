using Verse;

namespace MoelotlBloodIngredientRecycle
{
    /// <summary>
    /// 腐蚀肉糜"喂食僵尸"Comp的配置属性。
    /// 所有数值均可在XML中直接调整，无需重新编译。
    /// </summary>
    public class CompProperties_FeedCorruptedMeatPaste : CompProperties
    {
        /// <summary>每堆叠（个）肉糜为僵尸增加的煞气值</summary>
        public float malevolentPerStack = 10f;

        /// <summary>每堆叠（个）肉糜增加的"赤血入腹"Hediff严重度</summary>
        public float severityPerStack = 0.01f;

        /// <summary>构造：绑定对应的Comp类</summary>
        public CompProperties_FeedCorruptedMeatPaste()
        {
            compClass = typeof(CompFeedCorruptedMeatPaste);
        }
    }
}
