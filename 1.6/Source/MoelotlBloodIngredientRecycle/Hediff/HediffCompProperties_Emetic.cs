using Verse;

namespace MoelotlBloodIngredientRecycle
{
    /// <summary>
    /// 催吐Comp配置属性：参数通过HediffDef的comps节点在XML中配置
    /// </summary>
    public class HediffCompProperties_Emetic : HediffCompProperties
    {
        /// <summary>最多触发呕吐的次数</summary>
        public int maxVomitCount = 2;

        /// <summary>服药到第一次呕吐的起效延迟（tick，60tick=1秒）</summary>
        public int firstVomitDelayTicks = 120;

        /// <summary>两次呕吐之间的间隔（tick）</summary>
        public int vomitIntervalTicks = 240;

        /// <summary>构造函数：绑定默认Comp实现类</summary>
        public HediffCompProperties_Emetic()
        {
            compClass = typeof(HediffComp_Emetic);
        }
    }
}
