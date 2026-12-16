using System.Collections.Generic;
using RimWorld;
using Verse;

namespace MoelotlBloodIngredientRecycle
{
    /// <summary>
    /// 制作污渍工作类：每次配方迭代完成（产出一批）时，在制作小人周围随机格生成原版血迹，
    /// 降低所在房间的清洁度与美观度。污渍数量/半径由 RecipeDef 上挂的
    /// ModExtension_CraftBloodFilth 配置，未挂配置时不执行任何操作。
    /// </summary>
    public class RecipeWorker_CraftBloodFilth : RecipeWorker
    {
        /// <summary>
        /// 迭代完成回调（由 Bill_Production.Notify_IterationCompleted 调用）：
        /// 以制作小人为圆心收集半径内地图格，随机不重复选取若干格生成 Filth_Blood。
        /// </summary>
        public override void Notify_IterationCompleted(Pawn billDoer, List<Thing> ingredients)
        {
            base.Notify_IterationCompleted(billDoer, ingredients);

            if (billDoer == null || !billDoer.Spawned)
            {
                return;
            }

            ModExtension_CraftBloodFilth ext = recipe?.GetModExtension<ModExtension_CraftBloodFilth>();
            if (ext == null)
            {
                return;
            }

            Map map = billDoer.Map;
            if (map == null)
            {
                return;
            }

            // 防御 XML 配反或配负：保证 0 <= minCount <= maxCount
            int minCount = ext.minFilthCount < 0 ? 0 : ext.minFilthCount;
            int maxCount = ext.maxFilthCount < minCount ? minCount : ext.maxFilthCount;
            if (maxCount <= 0)
            {
                return;
            }

            // 概率判定：未命中则本次迭代不产生污渍
            if (!Rand.Chance(ext.chance))
            {
                return;
            }

            // 候选格：以制作小人位置为圆心、radius 半径内的地图内所有格（含中心）
            List<IntVec3> candidates = new List<IntVec3>();
            foreach (IntVec3 cell in GenRadial.RadialCellsAround(billDoer.Position, ext.radius, true))
            {
                if (cell.InBounds(map))
                {
                    candidates.Add(cell);
                }
            }
            if (candidates.Count == 0)
            {
                return;
            }

            int filthCount = Rand.RangeInclusive(minCount, maxCount);
            for (int i = 0; i < filthCount && candidates.Count > 0; i++)
            {
                // 随机选一格并移除，避免同一格重复尝试
                int index = Rand.Range(0, candidates.Count);
                IntVec3 cell = candidates[index];
                candidates.RemoveAt(index);
                FilthMaker.TryMakeFilth(cell, map, ThingDefOf.Filth_Blood);
            }
        }
    }
}
