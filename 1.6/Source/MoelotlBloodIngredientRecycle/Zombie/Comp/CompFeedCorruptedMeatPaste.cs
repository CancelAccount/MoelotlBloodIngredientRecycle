using System.Collections.Generic;
using RimWorld;
using UnityEngine;
using Verse;
using Verse.AI;

namespace MoelotlBloodIngredientRecycle
{
    /// <summary>
    /// 腐蚀肉糜"喂食僵尸"Comp
    /// 玩家选中一名殖民者后右键地面上的肉糜堆，选择目标僵尸，
    /// 由该殖民者执行喂食Job，消耗肉糜并按堆叠数增加僵尸煞气。
    /// 提供"整组"与"指定数量"两种喂食方式。
    /// </summary>
    public class CompFeedCorruptedMeatPaste : ThingComp
    {
        /// <summary>本Comp的配置属性</summary>
        public CompProperties_FeedCorruptedMeatPaste Props => (CompProperties_FeedCorruptedMeatPaste)props;

        /// <summary>
        /// 右键菜单选项：仅当僵尸扩展激活、肉糜位于地面、且右键者是己方殖民者时显示。
        /// 堆叠&gt;1 时提供"整组"与"指定数量"两项。
        /// </summary>
        /// <param name="selPawn">右键该肉糜的殖民者</param>
        public override IEnumerable<FloatMenuOption> CompFloatMenuOptions(Pawn selPawn)
        {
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
            // 整组喂食
            int carryLimit = GetCarryLimit(selPawn);
            if (carryLimit > 0)
            {
                yield return FeedAllOption(selPawn, carryLimit);
                // 堆叠 > 1 时提供指定数量喂食
                if (parent.stackCount > 1)
                {
                    yield return FeedCountOption(selPawn, carryLimit);
                }
            }
        }

        /// <summary>
        /// 当前小人实际可搬运的肉糜数量上限：
        /// 取携带堆叠空间与负载（不过重）两个上限的最小值。
        /// </summary>
        private int GetCarryLimit(Pawn pawn)
        {
            if (pawn == null || pawn.carryTracker == null)
            {
                return 0;
            }
            int byStackSpace = pawn.carryTracker.AvailableStackSpace(parent.def);
            int byMass = MassUtility.CountToPickUpUntilOverEncumbered(pawn, parent);
            return Mathf.Min(byStackSpace, byMass);
        }

        /// <summary>
        /// "喂食整组"右键选项：整堆喂食；整堆会导致过重时禁用并提示。
        /// </summary>
        /// <param name="selPawn">执行喂食的殖民者</param>
        /// <param name="carryLimit">当前可搬运上限</param>
        private FloatMenuOption FeedAllOption(Pawn selPawn, int carryLimit)
        {
            FloatMenuOption option = new FloatMenuOption("MoelotlFeedCorruptedMeatPaste_All".Translate(parent.Label), delegate
            {
                // 点击时重新校验可达性
                if (!selPawn.CanReserveAndReach(parent, PathEndMode.ClosestTouch, Danger.Deadly))
                {
                    return;
                }
                BeginFeedTargeting(selPawn, Mathf.Min(parent.stackCount, carryLimit));
            });

            // 搬运整组会导致超载：禁用该选项并显示过重
            if (MassUtility.WillBeOverEncumberedAfterPickingUp(selPawn, parent, parent.stackCount))
            {
                option.Label += " (" + "TooHeavy".Translate() + ")";
                option.Disabled = true;
            }
            return option;
        }

        /// <summary>
        /// "喂食指定数量"右键选项：先弹数量滑块对话框，确认后再选目标僵尸。
        /// 滑块上限按当前小人实际可搬运量（堆叠空间/负载）截断。
        /// </summary>
        /// <param name="selPawn">执行喂食的殖民者</param>
        /// <param name="carryLimit">当前可搬运上限</param>
        private FloatMenuOption FeedCountOption(Pawn selPawn, int carryLimit)
        {
            return new FloatMenuOption("MoelotlFeedCorruptedMeatPaste_Count".Translate(), delegate
            {
                // 点击时重新校验可达性与负载
                if (!selPawn.CanReserveAndReach(parent, PathEndMode.ClosestTouch, Danger.Deadly))
                {
                    return;
                }
                int currentLimit = Mathf.Min(parent.stackCount, GetCarryLimit(selPawn));
                if (currentLimit <= 0)
                {
                    return;
                }
                // 数量滑块对话框：1 ~ 实际可搬运上限，确认后进入目标选择
                Find.WindowStack.Add(new Dialog_Slider(
                    (int count) => "MoelotlFeedCorruptedMeatPaste_CountDialog".Translate(count),
                    1, currentLimit,
                    delegate (int count)
                    {
                        BeginFeedTargeting(selPawn, Mathf.Min(count, GetCarryLimit(selPawn)));
                    },
                    currentLimit, 1f));
            });
        }

        /// <summary>
        /// 进入目标选择：选择一具己方僵尸，创建喂食Job（消耗指定数量）
        /// </summary>
        /// <param name="selPawn">执行喂食的殖民者</param>
        /// <param name="count">本次喂食消耗的肉糜数量</param>
        private void BeginFeedTargeting(Pawn selPawn, int count)
        {
            int currentLimit = GetCarryLimit(selPawn);
            if (currentLimit <= 0)
            {
                return;
            }
            count = Mathf.Clamp(count, 1, currentLimit);

            Find.Targeter.BeginTargeting(TargetingParams(), delegate (LocalTargetInfo target)
            {
                Pawn zombie = target.Thing as Pawn;
                if (zombie == null)
                {
                    return;
                }
                Job job = JobMaker.MakeJob(MoelotlZombieDefOf.Moelotl_FeedZombieMeatPaste, zombie, parent);
                job.count = count;
                job.playerForced = true;
                selPawn.jobs.TryTakeOrderedJob(job, JobTag.Misc);
            }, null, null, selPawn, null, null, true, delegate (LocalTargetInfo target)
            {
                // 鼠标悬停提示：选择一具己方僵尸
                Widgets.MouseAttachedLabel("MoelotlFeedZombieSelectTarget".Translate());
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
