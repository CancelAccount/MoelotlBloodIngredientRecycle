using Verse;

namespace MoelotlBloodIngredientRecycle
{
    /// <summary>
    /// 丹药阵营标记Comp的配置属性（挂丹药ThingDef）。
    /// isEvilPill=true 表示邪道丹药：血煞燃料生效时豁免血炉带来的riskyPercent风险项，
    /// 摆放错误仍按原版炸炉判定。
    /// </summary>
    public class CompProperties_PillAlignment : CompProperties
    {
        /// <summary>true=邪道丹药（赤血丹/夜叉珍珠）</summary>
        public bool isEvilPill;

        public CompProperties_PillAlignment()
        {
            compClass = typeof(CompPillAlignment);
        }
    }
}
