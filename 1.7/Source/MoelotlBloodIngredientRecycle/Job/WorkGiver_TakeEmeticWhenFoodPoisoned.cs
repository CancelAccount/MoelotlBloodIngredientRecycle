using RimWorld;
using Verse;
using Verse.AI;

namespace MoelotlBloodIngredientRecycle
{
    /// <summary>
    /// 食物中毒自救：地图上存在可用的翻江酊时，患病殖民者自动前往服用。
    /// 工作类型挂在「修养」(PatientBedRest)，与卧床同级，不抢占普通工作；
    /// 行为由 Mod 设置 MoelotlMod.AutoTakeEmeticEnabled 总开关控制。
    /// </summary>
    public class WorkGiver_TakeEmeticWhenFoodPoisoned : WorkGiver_Scanner
    {
        /// <summary>扫描目标：地图上的翻江酊物品堆。</summary>
        public override ThingRequest PotentialWorkThingRequest
        {
            get { return ThingRequest.ForDef(MoelotlEmeticDefOf.MoelotlEmeticDrug); }
        }

        /// <summary>
        /// 快速跳过：开关关闭、非食物中毒、或正处于催吐药效中时，整类扫描直接不介入。
        /// </summary>
        public override bool ShouldSkip(Pawn pawn, bool forced = false)
        {
            if (!MoelotlMod.AutoTakeEmeticEnabled)
            {
                return true;
            }
            if (pawn == null || pawn.health == null || pawn.health.hediffSet == null)
            {
                return true;
            }
            // 只在食物中毒时介入
            if (!pawn.health.hediffSet.HasHediff(HediffDefOf.FoodPoisoning))
            {
                return true;
            }
            // 已在催吐药效中（含呕吐进行时）：不要重复服用
            if (pawn.health.hediffSet.HasHediff(MoelotlEmeticDefOf.MoelotlEmeticHigh))
            {
                return true;
            }
            return false;
        }

        /// <summary>
        /// 该物品能否作为本次自救目标：翻江酊 + 玩家阵营人类 + 可食 + 未禁用 + 可预留可达。
        /// </summary>
        public override bool HasJobOnThing(Pawn pawn, Thing t, bool forced = false)
        {
            if (t == null || t.def != MoelotlEmeticDefOf.MoelotlEmeticDrug)
            {
                return false;
            }
            if (ShouldSkip(pawn, forced))
            {
                return false;
            }
            // 只让玩家阵营的人类（殖民者/囚犯/奴隶）自救；动物与外来者不参与
            if (!pawn.RaceProps.Humanlike || pawn.Faction != Faction.OfPlayer)
            {
                return false;
            }
            if (!t.IngestibleNow || t.IsForbidden(pawn))
            {
                return false;
            }
            // 预留 + 可达校验：避免多个 pawn 抢同一份药，正常人寻路危险上限
            if (!pawn.CanReserveAndReach(t, PathEndMode.Touch, pawn.NormalMaxDanger(), 1, -1, null, false))
            {
                return false;
            }
            return true;
        }

        /// <summary>生成「走过去服用 1 份」的原版 Ingest Job。</summary>
        public override Job JobOnThing(Pawn pawn, Thing t, bool forced = false)
        {
            Job job = JobMaker.MakeJob(JobDefOf.Ingest, t);
            job.count = 1;
            return job;
        }
    }
}
