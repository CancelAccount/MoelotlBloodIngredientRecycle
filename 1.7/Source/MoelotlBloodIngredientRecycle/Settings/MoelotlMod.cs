using RimWorld;
using UnityEngine;
using Verse;

namespace MoelotlBloodIngredientRecycle
{
    /// <summary>
    /// Mod 主类：RimWorld 启动时自动扫描程序集中所有 Mod 派生类并实例化（About.xml 无需声明 modClass）。
    /// 负责注册「Mod 设置」界面，并提供全局 Settings 访问点供运行时逻辑读取。
    /// </summary>
    public class MoelotlMod : Mod
    {
        /// <summary>全局设置实例（WorkGiver 等运行时逻辑通过它读取开关）。</summary>
        public static MoelotlModSettings Settings { get; private set; }

        /// <summary>
        /// 构造函数：RimWorld 加载本模组时调用。
        /// </summary>
        /// <param name="content">本模组的内容包（RimWorld 自动传入）。</param>
        public MoelotlMod(ModContentPack content) : base(content)
        {
            Settings = GetSettings<MoelotlModSettings>();
        }

        /// <summary>行为开关：设置尚未初始化时按默认值（开启）处理，避免读取空引用。</summary>
        public static bool AutoTakeEmeticEnabled
        {
            get { return Settings == null || Settings.autoTakeEmetic; }
        }

        /// <summary>绘制「选项 → Mod 设置」界面。</summary>
        /// <param name="inRect">RimWorld 分配给我的绘制区域。</param>
        public override void DoSettingsWindowContents(Rect inRect)
        {
            Listing_Standard listing = new Listing_Standard();
            listing.Begin(inRect);

            listing.CheckboxLabeled(
                "Moelotl_AutoTakeEmeticLabel".Translate(),
                ref Settings.autoTakeEmetic,
                "Moelotl_AutoTakeEmeticDesc".Translate());

            listing.End();
            base.DoSettingsWindowContents(inRect);
        }

        /// <summary>设置列表中的按钮名称。</summary>
        public override string SettingsCategory()
        {
            return "Moelotl_SettingsCategory".Translate();
        }
    }
}
