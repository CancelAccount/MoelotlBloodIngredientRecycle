using Verse;

namespace MoelotlBloodIngredientRecycle
{
    /// <summary>
    /// "赤血入腹"Hediff持续煞气增长Comp的配置属性。
    /// 数值均可在XML中直接调整，无需重新编译。
    /// </summary>
    public class HediffCompProperties_MeatPasteShaoqi : HediffCompProperties
    {
        /// <summary>阶段1（严重度低于分界值）：每秒额外增加的煞气</summary>
        public float malevolentPerSecondStage1 = 10f;

        /// <summary>阶段2（严重度达到分界值）：每秒额外增加的煞气</summary>
        public float malevolentPerSecondStage2 = 20f;

        /// <summary>阶段2的严重度分界值（与HediffDef中stages的minSeverity保持一致）</summary>
        public float stage2MinSeverity = 0.5f;

        /// <summary>构造：绑定对应的Comp类</summary>
        public HediffCompProperties_MeatPasteShaoqi()
        {
            compClass = typeof(HediffComp_MeatPasteShaoqi);
        }
    }
}
