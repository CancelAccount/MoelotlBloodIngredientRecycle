using Verse;

namespace MoelotlBloodIngredientRecycle
{
    /// <summary>
    /// "赤血入腹"Hediff的持续煞气增长Comp：
    /// 每60tick（1秒）为僵尸增加额外煞气；严重度达到分界值后进入阶段2（更多煞气）。
    /// 严重度归零移除时触发僵尸乞食行为（见 CompPostPostRemoved）。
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

        /// <summary>
        /// hediff 移除（严重度归零自然消退）时触发：让僵尸尝试乞食。
        /// 是否满足乞食条件由僵尸扩展 StartBegForFood 内部判定。
        /// </summary>
        public override void CompPostPostRemoved()
        {
            base.CompPostPostRemoved();
            if (RigorMortisRef.IsZombie(parent.pawn))
            {
                RigorMortisRef.StartBegForFood(parent.pawn);
            }
        }
    }
}
