using Verse;

namespace MoelotlBloodIngredientRecycle
{
    /// <summary>
    /// 催吐呕吐JobDef：携带可在XML中配置的呕吐参数
    /// </summary>
    public class JobDef_VomitEmetic : JobDef
    {
        /// <summary>单次呕吐最短持续tick（60tick=1秒）</summary>
        public int minVomitTicks = 300;

        /// <summary>单次呕吐最长持续tick</summary>
        public int maxVomitTicks = 500;

        /// <summary>呕吐结束后是否清除食物中毒</summary>
        public bool clearFoodPoisoning = true;
    }
}
