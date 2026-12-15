using Verse;

namespace MoelotlBloodIngredientRecycle
{
    /// <summary>
    /// 血煞燃料主炉效果数值配置（挂主炉def，XML可调）。
    /// </summary>
    public class ModExtension_CorruptedMeatPasteFuel : DefModExtension
    {
        /// <summary>每个连接血炉的效率乘区加成</summary>
        public float speedPerBloodStove = 0.125f;

        /// <summary>炸炉基准天数（=45×3，原版全对上限）</summary>
        public float baseMTB = 135f;

        /// <summary>每100%摆放错误比例的MTB减幅（比例分母=当前已连接炉总数）</summary>
        public float stoveErrorCost = 45f;

        /// <summary>每100%血炉占比的MTB减幅</summary>
        public float bloodRiskCost = 45f;
    }
}
