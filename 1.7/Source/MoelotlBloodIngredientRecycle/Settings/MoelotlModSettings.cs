using Verse;

namespace MoelotlBloodIngredientRecycle
{
    /// <summary>
    /// 模组设置数据。
    /// 继承 ModSettings 后由 RimWorld 序列化到
    /// %APPDATA%\..\Ludeon Studios\RimWorld by Ludeon Studios\ModSettings\Cancelation.MoelotlBloodIngredientRecycle.xml，
    /// 玩家在「选项 → Mod 设置」里改动即持久化。
    /// </summary>
    public class MoelotlModSettings : ModSettings
    {
        /// <summary>
        /// 食物中毒时是否自动服用地图上的翻江酊（殖民者自救）。
        /// 默认开启：翻江酊的核心用途就是快速清除食物中毒。
        /// </summary>
        public bool autoTakeEmetic = true;

        /// <summary>RimWorld 序列化钩子：保存/读取设置。</summary>
        public override void ExposeData()
        {
            Scribe_Values.Look(ref autoTakeEmetic, "autoTakeEmetic", true);
            base.ExposeData();
        }
    }
}
