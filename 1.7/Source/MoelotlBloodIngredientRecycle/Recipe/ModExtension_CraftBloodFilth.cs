using Verse;

namespace MoelotlBloodIngredientRecycle
{
    /// <summary>
    /// 制作污渍配置（挂在 RecipeDef 的 modExtensions 上，XML 可调）：
    /// 控制每次配方迭代完成时在制作小人周围生成血迹的数量与散布半径。
    /// </summary>
    public class ModExtension_CraftBloodFilth : DefModExtension
    {
        /// <summary>每次迭代生成血迹的概率（0~1，1=必定生成）。</summary>
        public float chance = 0.5f;

        /// <summary>每次迭代生成血迹的最少格数。</summary>
        public int minFilthCount = 2;

        /// <summary>每次迭代生成血迹的最多格数。</summary>
        public int maxFilthCount = 3;

        /// <summary>血迹散布半径（以制作小人位置为圆心，单位：格）。</summary>
        public float radius = 1.9f;
    }
}
