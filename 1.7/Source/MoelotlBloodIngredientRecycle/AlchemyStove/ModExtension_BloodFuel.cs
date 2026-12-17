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
    /// 血煞炉配置（挂血煞炉def，XML可增删改）：燃料定价表 + 心情光环半径。
    /// </summary>
    public class ModExtension_BloodFuel : DefModExtension
    {
        /// <summary>单块腐蚀肉块点数</summary>
        public float chunkFuelPerPiece = 0.5f;

        /// <summary>异象实体尸体点数倍率：每具点数 = 体型 × 躯体完整度 × 倍率</summary>
        public float entityCorpseFuelMultiplier = 1f;

        /// <summary>通用燃料定价表（僵尸扩展材料）</summary>
        public List<FuelPriceEntry> fuelDefs = new List<FuelPriceEntry>();

        /// <summary>心情光环作用半径（格）。血煞炉运行时影响该半径内角色的心情。</summary>
        public float moodRadius = 10f;
    }
}
