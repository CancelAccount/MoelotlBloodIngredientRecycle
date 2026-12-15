using RimWorld;
using UnityEngine;
using Verse;

namespace MoelotlBloodIngredientRecycle
{
    /// <summary>
    /// 血煞炉燃料定价/装填数量查询工具。
    /// WorkGiver validator 与 JobDriver 共用，逻辑集中。
    /// </summary>
    public static class BloodFuelUtility
    {
        /// <summary>
        /// 获取单个燃料物品的燃料点数。
        /// ①腐蚀肉块 → chunkFuelPerPiece；
        /// ②定价表命中 → 表值；
        /// ③否则返回0（不可装填）。
        /// </summary>
        public static float GetFuelPerPiece(ThingDef fuelDef)
        {
            if (fuelDef == null)
            {
                return 0f;
            }

            ThingDef stoveDef = MoelotlAlchemyDefOf.Moelotl_BloodDeputyStove;
            if (stoveDef == null)
            {
                return 0f;
            }

            ModExtension_BloodFuel ext = stoveDef.GetModExtension<ModExtension_BloodFuel>();
            if (ext == null)
            {
                return 0f;
            }

            // ①腐蚀肉块（FactionExpand硬依赖，此处为防御性判空）
            if (MoelotlAlchemyDefOf.Axolotl_BloodIngredient != null
                && fuelDef == MoelotlAlchemyDefOf.Axolotl_BloodIngredient)
            {
                return ext.chunkFuelPerPiece;
            }

            // ②定价表
            if (ext.fuelDefs != null)
            {
                for (int i = 0; i < ext.fuelDefs.Count; i++)
                {
                    FuelPriceEntry entry = ext.fuelDefs[i];
                    if (entry != null && entry.def == fuelDef)
                    {
                        return entry.fuelPerPiece;
                    }
                }
            }

            return 0f;
        }

        /// <summary>
        /// 计算本次装填要搬运的堆叠数量：按剩余燃料空间封顶，不超过def.stackLimit，至少为1。
        /// </summary>
        public static int GetFillCount(Building_BloodDeputyStove dest, ThingDef fuelDef)
        {
            if (dest == null || fuelDef == null)
            {
                return 0;
            }

            float price = GetFuelPerPiece(fuelDef);
            if (price <= 0f)
            {
                return 0;
            }

            float remaining = dest.RefineFuelCountMax - dest.RefineFuelCount;
            int count = Mathf.CeilToInt(remaining / price);
            count = Mathf.Min(count, fuelDef.stackLimit);
            return Mathf.Max(count, 1);
        }
    }
}
