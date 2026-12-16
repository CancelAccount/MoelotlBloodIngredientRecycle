using Verse;

namespace MoelotlBloodIngredientRecycle
{
    /// <summary>
    /// 启动初始化日志（启动期运行一次）：在 Player.log 中留一行可检索的部署标记，
    /// 并标明当前加载的是调试版还是发行版 dll（两版同名，容易互相覆盖）。
    /// 在 Def 全部加载完成后由 StaticConstructorOnStartupUtility 调用。
    /// </summary>
    [StaticConstructorOnStartup]
    public static class ModInitLog
    {
        /// <summary>初始化文案（本模组个性口号，正文由作者填写；&lt;b&gt; 加粗 + ModLog.Emphasize 的主题色）。</summary>
        private const string InitText = "<b>该画面记录了5500翠象年两个殖民者面对腐蚀肉糜制作的奢侈食物面露难色的场景</b>";

        static ModInitLog()
        {
            ModLog.Msg(ModLogModule.Core,
                ModLog.Emphasize(InitText) + "｜包类型：" + ModBuildType.Name);
        }
    }
}
