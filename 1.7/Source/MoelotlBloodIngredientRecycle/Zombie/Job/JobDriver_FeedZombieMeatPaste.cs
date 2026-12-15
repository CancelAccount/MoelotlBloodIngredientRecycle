using System.Collections.Generic;
using RimWorld;
using UnityEngine;
using Verse;
using Verse.AI;

namespace MoelotlBloodIngredientRecycle
{
    /// <summary>
    /// 喂食僵尸JobDriver：走到肉糜堆拾取整堆 → 走到僵尸面前 → 短暂交互 → 销毁肉糜堆并为僵尸增加煞气。
    /// </summary>
    public class JobDriver_FeedZombieMeatPaste : JobDriver
    {
        /// <summary>喂食交互时长（tick，60tick=1秒）</summary>
        private const int InteractingTicks = 120;

        /// <summary>交互进度（用于进度条显示）</summary>
        private float progress;

        /// <summary>目标僵尸（TargetA）</summary>
        private Pawn Zombie => job.GetTarget(TargetIndex.A).Thing as Pawn;

        /// <summary>被喂食的肉糜堆（TargetB）</summary>
        private Thing MeatPaste => job.GetTarget(TargetIndex.B).Thing;

        /// <summary>肉糜Comp配置（获取每堆叠煞气值）</summary>
        private CompProperties_FeedCorruptedMeatPaste Props =>
            MeatPaste?.TryGetComp<CompFeedCorruptedMeatPaste>()?.Props;
        
        /// <summary>喂食产生的"赤血入腹"Hediff的defName（与Patch注入的定义一致）</summary>
        private const string MeatPasteBuffDefName = "MoelotlMeatPasteZombieBuff";

        /// <summary>预留僵尸与肉糜，防止他人在执行期间占用</summary>
        public override bool TryMakePreToilReservations(bool errorOnFailed)
        {
            if (job.GetTarget(TargetIndex.B).HasThing)
            {
                if (!pawn.Reserve(job.GetTarget(TargetIndex.B), job, 1, -1, null, errorOnFailed))
                {
                    return false;
                }
            }
            return pawn.Reserve(job.GetTarget(TargetIndex.A), job, 1, -1, null, errorOnFailed);
        }

        /// <summary>任务失败条件：僵尸或肉糜被销毁/消失</summary>
        private bool FailWhen()
        {
            Pawn zombie = Zombie;
            Thing meat = MeatPaste;
            if (zombie == null || zombie.Dead || !zombie.Spawned)
            {
                return true;
            }
            if (meat == null || meat.Destroyed)
            {
                return true;
            }
            return false;
        }

        /// <summary>主流程：拾取肉糜 → 走向僵尸 → 交互 → 喂食生效</summary>
        protected override IEnumerable<Toil> MakeNewToils()
        {
            // 1. 走到肉糜堆并整堆拾取
            if (job.GetTarget(TargetIndex.B).HasThing)
            {
                Toil gotoMeat = Toils_Goto.GotoThing(TargetIndex.B, PathEndMode.ClosestTouch)
                    .FailOnDespawnedNullOrForbidden(TargetIndex.B)
                    .FailOnSomeonePhysicallyInteracting(TargetIndex.B)
                    .FailOn(() => FailWhen());
                yield return gotoMeat;
                yield return Toils_Haul.StartCarryThing(TargetIndex.B, false, true, false, true, true);
            }

            // 2. 走向僵尸
            yield return Toils_Goto.GotoThing(TargetIndex.A, PathEndMode.Touch)
                .FailOnDespawnedNullOrForbidden(TargetIndex.A)
                .FailOnSomeonePhysicallyInteracting(TargetIndex.A)
                .FailOn(() => FailWhen());

            // 3. 交互：面向僵尸等待片刻后喂食
            Toil interact = ToilMaker.MakeToil("Interact");
            interact.WithProgressBar(TargetIndex.A, () => progress);
            interact.defaultCompleteMode = ToilCompleteMode.Delay;
            interact.defaultDuration = InteractingTicks;
            interact.handlingFacing = true;
            interact.socialMode = RandomSocialMode.Off;
            interact.initAction = delegate
            {
                pawn.pather.StopDead();
                // 让目标僵尸原地等待（面向喂食者），避免喂食期间乱跑
                Pawn zombie = Zombie;
                if (zombie != null)
                {
                    PawnUtility.ForceWait(zombie, InteractingTicks, pawn, false, false);
                }
            };
            interact.tickAction = delegate
            {
                pawn.rotationTracker.FaceTarget(job.GetTarget(TargetIndex.A));
                // 每tick按固定步长推进进度，供进度条显示
                progress += 1f / InteractingTicks;
            };
            interact.AddFinishAction(FeedAction);
            yield return interact;
        }


        /// <summary>
        /// 喂食生效：销毁携带的肉糜堆，按堆叠数增加僵尸煞气、挂载Hediff并提示玩家
        /// </summary>
        private void FeedAction()
        {
            if (pawn.IsCarryingThing(MeatPaste))
            {
                int count = MeatPaste.stackCount;
                // 销毁前先取出配置，避免销毁后 MeatPaste 失效导致读取失败
                float malevolentPerStack = Props?.malevolentPerStack ?? 0f;
                float severityPerStack = Props?.severityPerStack ?? 0f;
                pawn.carryTracker.DestroyCarriedThing();
                if (count > 0 && malevolentPerStack > 0f)
                {
                    float amount = count * malevolentPerStack;
                    Pawn zombie = Zombie;
                    if (zombie != null)
                    {
                        RigorMortisRef.ChangeMalevolent(zombie, amount);
                        Messages.Message("MoelotlFeedZombieSuccess".Translate(
                                pawn.LabelShort, zombie.LabelShort, count, amount),
                            zombie, MessageTypeDefOf.PositiveEvent, false);
                        // 累积"赤血入腹"Hediff严重度（每单位 +1%，持续增长煞气）
                        AddOrRefreshMeatPasteBuff(zombie, count, severityPerStack);
                    }
                }
            }
        }

        /// <summary>
        /// 添加或累积僵尸身上的"赤血入腹"Hediff：每消耗一单位肉糜，严重度 +severityPerStack（1%）。
        /// 僵尸扩展未激活时该定义不存在，静默跳过。
        /// </summary>
        /// <param name="zombie">目标僵尸</param>
        /// <param name="count">本次喂食消耗的肉糜数量</param>
        /// <param name="severityPerStack">每单位肉糜增加的Hediff严重度（已提前取出）</param>
        private void AddOrRefreshMeatPasteBuff(Pawn zombie, int count, float severityPerStack)
        {
            HediffDef buffDef = DefDatabase<HediffDef>.GetNamedSilentFail(MeatPasteBuffDefName);
            if (buffDef == null)
            {
                return;
            }
            float severityAdd = count * severityPerStack;
            if (severityAdd <= 0f)
            {
                return;
            }
            Hediff hediff = zombie.health.hediffSet.GetFirstHediffOfDef(buffDef);
            if (hediff != null)
            {
                // 已有buff：按单位数量累积严重度（受maxSeverity钳制）
                hediff.Severity += severityAdd;
            }
            else
            {
                hediff = zombie.health.AddHediff(buffDef);
                hediff.Severity = severityAdd;
            }
        }
    }
}
