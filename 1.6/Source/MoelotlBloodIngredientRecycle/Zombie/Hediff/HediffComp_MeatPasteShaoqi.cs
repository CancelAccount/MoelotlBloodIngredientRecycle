using Verse;

namespace MoelotlBloodIngredientRecycle
{
    /// <summary>
    /// "赤血入腹"Hediff的持续煞气增长Comp：
    /// 每60tick（1秒）为僵尸增加额外煞气；严重度达到分界值后进入阶段2（更多煞气）。
    /// 副作用（饥饿加速）由HediffDef的stage配置提供，本Comp只负责煞气增长。
    /// </summary>
    public class HediffComp_MeatPasteShaoqi : HediffComp
    {
        /// <summary>类型化属性访问器</summary>
        public HediffCompProperties_MeatPasteShaoqi Props => (HediffCompProperties_MeatPasteShaoqi)props;

        /// <summary>宿主不再是僵尸时移除（防御性检查）</summary>
        public override bool CompShouldRemove => !RigorMortisRef.IsZombie(parent.pawn);

        /// <summary>每tick：每秒触发一次，按当前严重度阶段增加煞气</summary>
        public override void CompPostTick(ref float severityAdjustment)
        {
            base.CompPostTick(ref severityAdjustment);
            if (parent.pawn.IsHashIntervalTick(60))
            {
                float amount = parent.Severity >= Props.stage2MinSeverity
                    ? Props.malevolentPerSecondStage2
                    : Props.malevolentPerSecondStage1;
                RigorMortisRef.ChangeMalevolent(parent.pawn, amount);
            }
        }
    }
}
