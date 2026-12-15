using System.Collections.Generic;
using RimWorld;
using Verse;
using Verse.AI;

namespace MoelotlBloodIngredientRecycle
{
    /// <summary>
    /// 血煞炉装填JobDriver：走到燃料堆 → 按job.count搬运（携带空间不足时只搬一部分，
    /// 沿途可收集同def堆叠）→ 走到血煞炉 → 销毁实际携带部分并转为燃料点数。
    /// 结构参照原版JobDriver_Refuel与本模组JobDriver_FeedZombieMeatPaste。
    /// </summary>
    public class JobDriver_FillBloodDeputyStove : JobDriver
    {
        private const int FillDurationTicks = 120;

        private Building_BloodDeputyStove Dest =>
            job.GetTarget(TargetIndex.A).Thing as Building_BloodDeputyStove;

        private Thing Fuel => job.GetTarget(TargetIndex.B).Thing;

        public override bool TryMakePreToilReservations(bool errorOnFailed)
        {
            Building_BloodDeputyStove dest = Dest;
            if (dest == null)
            {
                return false;
            }

            Thing fuel = Fuel;
            if (fuel != null && !pawn.Reserve(fuel, job, 1, -1, null, errorOnFailed, false))
            {
                return false;
            }

            return pawn.Reserve(dest, job, 1, -1, null, errorOnFailed, false);
        }

        protected override IEnumerable<Toil> MakeNewToils()
        {
            this.FailOnDespawnedNullOrForbidden(TargetIndex.A);
            this.FailOnBurningImmobile(TargetIndex.A);

            base.AddEndCondition(delegate
            {
                Building_BloodDeputyStove dest = Dest;
                if (dest != null && dest.IsNeedFule)
                {
                    return JobCondition.Ongoing;
                }
                return JobCondition.Succeeded;
            });

            yield return Toils_General.DoAtomic(delegate
            {
                Building_BloodDeputyStove dest = Dest;
                Thing fuel = Fuel;
                if (dest != null && fuel != null)
                {
                    job.count = BloodFuelUtility.GetFillCount(dest, fuel.def);
                }
            });

            Toil reserveFuel = Toils_Reserve.Reserve(TargetIndex.B, 1, -1, null, false);
            yield return reserveFuel;

            yield return Toils_Goto.GotoThing(TargetIndex.B, PathEndMode.ClosestTouch, false)
                .FailOnDespawnedNullOrForbidden(TargetIndex.B)
                .FailOnSomeonePhysicallyInteracting(TargetIndex.B);

            yield return Toils_Haul.StartCarryThing(TargetIndex.B, false, true, false, true, false)
                .FailOnDestroyedNullOrForbidden(TargetIndex.B);

            yield return Toils_Haul.CheckForGetOpportunityDuplicate(reserveFuel, TargetIndex.B, TargetIndex.None, true, null);

            // Goto裸用（原版Refuel/副炉同款）：FailOnCannotTouch不可挂在Goto上，
            // 寻路期间pawn未到达A会导致每tick判定失败，引发同tick内job反复重启（10 jobs in one tick）
            yield return Toils_Goto.GotoThing(TargetIndex.A, PathEndMode.Touch, false);

            yield return Toils_General.Wait(FillDurationTicks, TargetIndex.None)
                .FailOnDestroyedNullOrForbidden(TargetIndex.B)
                .FailOnDestroyedNullOrForbidden(TargetIndex.A)
                .FailOnCannotTouch(TargetIndex.A, PathEndMode.Touch)
                .WithProgressBarToilDelay(TargetIndex.A, false, -0.5f);

            Toil finalize = ToilMaker.MakeToil("FinalizeFillBloodDeputyStove");
            finalize.initAction = delegate
            {
                Building_BloodDeputyStove dest = Dest;
                if (dest == null || dest.Destroyed)
                {
                    return;
                }

                Thing carried = pawn.carryTracker.CarriedThing;
                if (carried == null)
                {
                    return;
                }

                float price = BloodFuelUtility.GetFuelPerPiece(carried.def);
                if (price > 0f)
                {
                    float points = carried.stackCount * price;
                    dest.AddFule(points);

                    FleckDef fleck = MoelotlAlchemyDefOf.Moelotl_CorruptedFuelMist;
                    if (fleck != null)
                    {
                        FleckMaker.Static(dest.Position, dest.Map, fleck, 1f);
                    }
                }

                // 只销毁真正携带的堆叠，不碰地面剩余堆叠
                pawn.carryTracker.DestroyCarriedThing();
            };
            finalize.defaultCompleteMode = ToilCompleteMode.Instant;
            yield return finalize;
        }
    }
}
