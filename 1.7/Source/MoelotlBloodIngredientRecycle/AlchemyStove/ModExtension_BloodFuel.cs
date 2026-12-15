using System.Collections.Generic;
using RimWorld;
using Verse;

namespace MoelotlBloodIngredientRecycle
{
    /// <summary>
    /// 血煞炉定价表条目：燃料def → 单块燃料点数。
    /// </summary>
    public class FuelPriceEntry
    {
        public ThingDef def;
        public float fuelPerPiece;
    }

    /// <summary>
    /// 血煞炉燃料定价表（挂血煞炉def，XML可增删改）。
    /// </summary>
    public class ModExtension_BloodFuel : DefModExtension
    {
        /// <summary>单块腐蚀肉块点数</summary>
        public float chunkFuelPerPiece = 0.5f;

        /// <summary>通用燃料定价表（僵尸扩展材料）</summary>
        public List<FuelPriceEntry> fuelDefs = new List<FuelPriceEntry>();
    }
}
