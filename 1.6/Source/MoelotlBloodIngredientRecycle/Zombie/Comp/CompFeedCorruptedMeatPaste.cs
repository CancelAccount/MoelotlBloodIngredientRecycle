using System.Collections.Generic;
using RimWorld;
using Verse;
using Verse.AI;

namespace MoelotlBloodIngredientRecycle
{
    /// <summary>
    /// 腐蚀肉糜"喂食僵尸"Comp
    /// 玩家选中一名殖民者后右键地面上的肉糜堆，选择目标僵尸，
    /// 由该殖民者执行喂食Job，消耗整堆肉糜并按堆叠数增加僵尸煞气。
    /// </summary>
    public class CompFeedCorruptedMeatPaste : ThingComp
    {
        /// <summary>本Comp的配置属性</summary>
        public CompProperties_FeedCorruptedMeatPaste Props => (CompProperties_FeedCorruptedMeatPaste)props;

        /// <summary>
        /// 右键菜单选项：仅当僵尸扩展激活、肉糜位于地面、且右键者是己方殖民者时显示"喂食僵尸"
        /// </summary>
        /// <param name="selPawn">右键该肉糜的殖民者</param>
        public override IEnumerable<FloatMenuOption> CompFloatMenuOptions(Pawn selPawn)
        {
            // 
            foreach (FloatMenuOption option in base.CompFloatMenuOptions(selPawn))
            {
                yield return option;
            }
            // 前置条件：僵尸扩展激活、肉糜已生成且位于地图地面（非库存/建筑内）、右键者是存活己方殖民者
            if (!RigorMortisRef.IsActive || !parent.Spawned || !(parent.ParentHolder is Map))
            {
                yield break;
            }
            if (selPawn == null || selPawn.Dead || selPawn.Downed || selPawn.Faction != Faction.OfPlayer)
            {
                yield break;
            }
            yield return FeedOption(selPawn);
        }

        /// <summary>
        /// 构造"喂食僵尸"右键选项：点击后进入目标选择（选一具己方僵尸）
        /// </summary>
        /// <param name="selPawn">执行喂食的殖民者</param>
        private FloatMenuOption FeedOption(Pawn selPawn)
        {
            return new FloatMenuOption("MoelotlFeedCorruptedMeatPaste".Translate(parent.Label), delegate
            {
                // 点击时重新校验可达性
                if (!selPawn.CanReserveAndReach(parent, PathEndMode.ClosestTouch, Danger.Deadly))
                {
                    return;
                }
                Find.Targeter.BeginTargeting(TargetingParams(), delegate (LocalTargetInfo target)
                {
                    Pawn zombie = target.Thing as Pawn;
                    if (zombie == null)
                    {
                        return;
                    }
                    // 消耗整个肉糜堆：数量 = 堆叠数（仿虫血按堆计数）
                    int count = parent.stackCount;
                    Job job = JobMaker.MakeJob(MoelotlZombieDefOf.Moelotl_FeedZombieMeatPaste, zombie, parent);
                    job.count = count;
                    job.playerForced = true;
                    selPawn.jobs.TryTakeOrderedJob(job, JobTag.Misc);
                }, null, null, selPawn, null, null, true, delegate (LocalTargetInfo target)
                {
                    // 鼠标悬停提示：选择一具己方僵尸
                    Widgets.MouseAttachedLabel("MoelotlFeedZombieSelectTarget".Translate());
                });
            });
        }

        /// <summary>
        /// 目标选择参数：仅允许选中"己方阵营、存活、未被迷雾遮挡的僵尸"
        /// </summary>
        private TargetingParameters TargetingParams()
        {
            return new TargetingParameters
            {
                canTargetPawns = true,
                canTargetAnimals = false,
                canTargetMechs = false,
                canTargetSelf = false,
                canTargetBuildings = false,
                canTargetItems = false,
                canTargetCorpses = false,
                canTargetLocations = false,
                validator = delegate (TargetInfo x)
                {
                    Pawn pawn = x.Thing as Pawn;
                    if (pawn == null || pawn.Dead || pawn.Downed || pawn.Faction != Faction.OfPlayer)
                    {
                        return false;
                    }
                    if (pawn.Position.Fogged(x.Map))
                    {
                        return false;
                    }
                    return RigorMortisRef.IsZombie(pawn);
                }
            };
        }
    }
}
