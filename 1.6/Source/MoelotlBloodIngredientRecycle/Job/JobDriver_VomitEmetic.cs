using System.Collections.Generic;
using RimWorld;
using Verse;
using Verse.AI;

namespace MoelotlBloodIngredientRecycle
{
    /// <summary>
    /// 催吐呕吐JobDriver：小人原地呕吐，呕吐结束后清除食物中毒。
    /// 主体逻辑参照原版JobDriver_Vomit（呕吐物、食物量消耗、特效音效一致），
    /// 差异点：呕吐完成时移除小人身上的食物中毒Hediff（催吐药剂的核心疗效）。
    /// </summary>
    public class JobDriver_VomitEmetic : JobDriver
    {
        /// <summary>剩余呕吐tick数</summary>
        private int ticksLeft;

        /// <summary>获取本Job的配置参数（自定义JobDef）</summary>
        private JobDef_VomitEmetic EmeticDef => (JobDef_VomitEmetic)job.def;

        /// <summary>呕吐不改变姿态</summary>
        public override void SetInitialPosture()
        {
        }

        /// <summary>存档序列化：保存剩余呕吐tick</summary>
        public override void ExposeData()
        {
            base.ExposeData();
            Scribe_Values.Look(ref ticksLeft, "ticksLeft", 0);
        }

        /// <summary>呕吐无需预留任何资源</summary>
        public override bool TryMakePreToilReservations(bool errorOnFailed)
        {
            return true;
        }

        /// <summary>
        /// 呕吐主流程：随机呕吐时长，周期性产生呕吐物并消耗食物量，结束后清除食物中毒
        /// </summary>
        protected override IEnumerable<Toil> MakeNewToils()
        {
            Toil toil = ToilMaker.MakeToil("MakeNewToils");
            // 初始化：随机呕吐时长并寻找呕吐物落点（周围可用格，失败则原地）
            toil.initAction = delegate
            {
                ticksLeft = Rand.RangeInclusive(EmeticDef.minVomitTicks, EmeticDef.maxVomitTicks);
                IntVec3 targetCell = pawn.Position;
                int tries = 0;
                while (tries < 12)
                {
                    IntVec3 candidate = pawn.Position + GenAdj.AdjacentCellsAndInside[Rand.Range(0, 9)];
                    tries++;
                    if (candidate.InBounds(pawn.Map) && candidate.Standable(pawn.Map))
                    {
                        targetCell = candidate;
                        break;
                    }
                }
                job.targetA = targetCell;
                pawn.pather.StopDead();
            };
            // 每tick：周期性产生呕吐物、消耗食物量，时间耗尽后清除食物中毒并结束
            toil.tickIntervalAction = delegate (int delta)
            {
                if (pawn.IsHashIntervalTick(150, delta))
                {
                    FilthMaker.TryMakeFilth(job.targetA.Cell, Map, ThingDefOf.Filth_Vomit, pawn.LabelIndefinite(), 1, FilthSourceFlags.None);
                    Need_Food needFood;
                    if (pawn.needs != null && pawn.needs.TryGetNeed<Need_Food>(out needFood) && needFood.CurLevelPercentage > 0.1f)
                    {
                        needFood.CurLevel -= needFood.MaxLevel * 0.04f;
                    }
                }
                ticksLeft -= delta;
                if (ticksLeft <= 0)
                {
                    // 呕吐结束：清除食物中毒（催吐药剂疗效）
                    RemoveFoodPoisoning();
                    ReadyForNextToil();
                    TaleRecorder.RecordTale(TaleDefOf.Vomited, new object[]
                    {
                        pawn
                    });
                }
            };
            toil.defaultCompleteMode = ToilCompleteMode.Never;
            toil.WithEffect(EffecterDefOf.Vomit, TargetIndex.A, null);
            toil.PlaySustainerOrSound(() => SoundDefOf.Vomit, 1f);
            yield return toil;
            yield break;
        }

        /// <summary>移除小人身上的食物中毒Hediff，并发送提示消息</summary>
        private void RemoveFoodPoisoning()
        {
            if (!EmeticDef.clearFoodPoisoning)
            {
                return;
            }
            // 当人物存在食物中毒时，消除此hediff
            Hediff foodPoisoning = pawn.health?.hediffSet?.GetFirstHediffOfDef(HediffDefOf.FoodPoisoning);
            if (foodPoisoning != null)
            {
                pawn.health.RemoveHediff(foodPoisoning);
                if (PawnUtility.ShouldSendNotificationAbout(pawn))
                {
                    Messages.Message("MoelotlEmeticFoodPoisoningCleared".Translate(pawn.Named("PAWN")),
                        pawn, MessageTypeDefOf.PositiveEvent, false);
                }
            }
        }
    }
}
