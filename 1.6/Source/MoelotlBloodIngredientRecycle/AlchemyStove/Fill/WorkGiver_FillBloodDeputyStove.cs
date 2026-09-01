using System;
using RimWorld;
using Verse;
using Verse.AI;

namespace MoelotlBloodIngredientRecycle
{
    /// <summary>
    /// 血煞炉装填WorkGiver：只装定价表/阴气兜底允许的血煞燃料。
    /// </summary>
    public class WorkGiver_FillBloodDeputyStove : WorkGiver_Scanner
    {
        public override PathEndMode PathEndMode => PathEndMode.Touch;

        public override ThingRequest PotentialWorkThingRequest =>
            ThingRequest.ForDef(MoelotlAlchemyDefOf.Moelotl_BloodDeputyStove);

        private Thing FindFuel(Pawn pawn, Building_BloodDeputyStove dest)
        {
            Predicate<Thing> validator = delegate (Thing x)
            {
                if (x == null || x.Destroyed)
                {
                    return false;
                }
                return !x.IsForbidden(pawn)
                    && !x.IsBurning()
                    && pawn.CanReserve(x, 1, -1, null, false)
                    && dest.allowedStuffSettings != null
                    && dest.allowedStuffSettings.AllowedToAccept(x)
                    && BloodFuelUtility.GetFuelPerPiece(x.def) > 0f;
            };

            return GenClosest.ClosestThingReachable(
                pawn.Position,
                pawn.Map,
                ThingRequest.ForGroup(ThingRequestGroup.HaulableAlways),
                PathEndMode.ClosestTouch,
                TraverseParms.For(pawn, Danger.Deadly, TraverseMode.ByPawn, false, false, false),
                9999f,
                validator,
                null,
                0,
                -1,
                false,
                RegionType.Set_Passable,
                false);
        }

        public override Job JobOnThing(Pawn pawn, Thing t, bool forced = false)
        {
            Building_BloodDeputyStove dest = t as Building_BloodDeputyStove;
            if (dest == null)
            {
                return null;
            }

            Thing fuel = FindFuel(pawn, dest);
            if (fuel == null)
            {
                return null;
            }

            Job job = JobMaker.MakeJob(MoelotlAlchemyDefOf.Moelotl_FillBloodDeputyStove, t, fuel);
            job.count = BloodFuelUtility.GetFillCount(dest, fuel.def);
            return job;
        }

        public override bool HasJobOnThing(Pawn pawn, Thing t, bool forced = false)
        {
            Building_BloodDeputyStove dest = t as Building_BloodDeputyStove;
            if (dest == null || !dest.IsNeedFule)
            {
                return false;
            }
            if (t.IsForbidden(pawn) || !pawn.CanReserve(t, 1, -1, null, forced))
            {
                return false;
            }
            if (pawn.Map.designationManager.DesignationOn(t, DesignationDefOf.Deconstruct) != null)
            {
                return false;
            }
            if (FindFuel(pawn, dest) == null)
            {
                JobFailReason.Is("Building_DeputyStove_String_NoFule".Translate(), null);
                return false;
            }
            return !t.IsBurning();
        }
    }
}
