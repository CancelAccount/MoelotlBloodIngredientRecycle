using RimWorld;
using Verse;
using Verse.AI;

namespace MoelotlBloodIngredientRecycle
{
    /// <summary>
    /// 催吐Comp：挂载于催吐Hediff上。
    /// 职责：1.Hediff消失时给予"吃了催吐药"负面心情记忆；
    ///       2.药物起效后周期性触发催吐呕吐Job（由JobDriver_VomitEmetic清除食物中毒），
    ///         食物中毒一旦被清除即不再触发后续呕吐（吐一次即达药效）。
    /// </summary>
    public class HediffComp_Emetic : HediffComp
    {
        /// <summary>获取本Comp的XML配置属性</summary>
        private HediffCompProperties_Emetic Props => (HediffCompProperties_Emetic)props;

        /// <summary>距下一次呕吐的倒计时（tick）</summary>
        private int ticksToNextVomit;

        /// <summary>已触发呕吐的次数</summary>
        private int vomitCount;

        /// <summary>存档序列化：保存呕吐进度</summary>
        public override void CompExposeData()
        {
            base.CompExposeData();
            Scribe_Values.Look(ref ticksToNextVomit, "ticksToNextVomit", 0);
            Scribe_Values.Look(ref vomitCount, "vomitCount", 0);
        }

        /// <summary>Hediff添加时：仅初始化起效延迟</summary>
        public override void CompPostPostAdd(DamageInfo? dinfo)
        {
            base.CompPostPostAdd(dinfo);
            ticksToNextVomit = Props.firstVomitDelayTicks;
        }

        /// <summary>Hediff消失时：给予"吃了催吐药"负面心情记忆</summary>
        public override void CompPostPostRemoved()
        {
            base.CompPostPostRemoved();
            Pawn?.needs?.mood?.thoughts?.memories?.TryGainMemory(MoelotlEmeticDefOf.MoelotlEmeticThought);
        }

        /// <summary>每tick：倒计时结束后触发催吐呕吐Job（达到次数上限则不再触发）</summary>
        public override void CompPostTickInterval(ref float severityAdjustment, int delta)
        {
            base.CompPostTickInterval(ref severityAdjustment, delta);
            if (vomitCount >= Props.maxVomitCount)
            {
                return;
            }
            ticksToNextVomit -= delta;
            if (ticksToNextVomit > 0)
            {
                return;
            }
            // 重置倒计时（即使本次未成功启动Job，稍后也会自动重试）
            ticksToNextVomit = Props.vomitIntervalTicks;
            TryStartVomit();
        }

        /// <summary>尝试让小人进入催吐呕吐Job</summary>
        private void TryStartVomit()
        {
            // 校验小人状态：须存活、已生成、清醒且为血肉生物（参照原版呕吐触发条件）
            if (Pawn == null || Pawn.Dead || !Pawn.Spawned || Pawn.jobs == null
                || !Pawn.Awake() || !Pawn.RaceProps.IsFlesh)
            {
                return;
            }
            // 食物中毒已被上一次呕吐清除：药效目的已达成，不再触发后续呕吐
            // （Hediff 仍按时长消退，保留剩余的药后不适与事后记忆）
            if (Pawn.health == null || !Pawn.health.hediffSet.HasHediff(HediffDefOf.FoodPoisoning))
            {
                return;
            }
            // 若正在执行本呕吐Job则跳过（防止重复触发）
            if (Pawn.jobs.curDriver is JobDriver_VomitEmetic)
            {
                return;
            }
            Job job = JobMaker.MakeJob(MoelotlEmeticDefOf.MoelotlEmeticVomit);
            Pawn.jobs.StartJob(job, JobCondition.InterruptForced);
            vomitCount++;
        }
    }
}
