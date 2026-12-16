using Verse;

namespace MoelotlBloodIngredientRecycle
{
    /// <summary>
    /// 统一日志输出（mod 级单份，供全部功能模块复用）。
    /// 格式为「着色 mod 前缀 + 模块前缀 + 消息」：<c>[Moelotl Recycle][模块] 正文</c>。
    /// 前缀与需要强调的一次性文案使用本包主题色 <see cref="ThemeColor"/>（血煞血红）；
    /// 正文默认不染色，保留日志级别自带配色。
    /// mod 前缀优先取翻译 key，语言系统未就绪时回退硬编码常量。
    /// </summary>
    public static class ModLog
    {
        /// <summary>翻译 key：日志前缀（见 Languages/*/Keyed/MoelotlLog.xml）。</summary>
        private const string PrefixKey = "Moelotl.LogPrefix";

        /// <summary>语言系统未就绪时的兜底前缀。</summary>
        private const string FallbackPrefix = "[Moelotl Recycle]";

        /// <summary>本 mod 主题色（血煞血红）：前缀与强调正文共用。</summary>
        public const string ThemeColor = "#9e0d6eff";

        /// <summary>当前日志前缀：翻译成功用译文，失败或语言未就绪时用兜底常量。</summary>
        private static string Prefix
        {
            get
            {
                string translated = SafeTranslate(PrefixKey);
                return (translated != PrefixKey && !string.IsNullOrEmpty(translated))
                    ? translated
                    : FallbackPrefix;
            }
        }

        /// <summary>安全翻译：语言系统未就绪或抛异常时返回 key 本身。</summary>
        /// <param name="key">翻译 key。</param>
        private static string SafeTranslate(string key)
        {
            try
            {
                if (LanguageDatabase.activeLanguage != null)
                {
                    return key.Translate();
                }
            }
            catch
            {
                // 语言系统异常时静默降级到兜底前缀
            }
            return key;
        }

        /// <summary>拼接「着色 mod 前缀 + 模块前缀」。</summary>
        /// <param name="module">模块前缀，取 ModLogModule 常量。</param>
        private static string Tag(string module)
        {
            return "<color=" + ThemeColor + ">" + Prefix + "[" + module + "]</color>";
        }

        /// <summary>用主题色强调正文（游戏内日志窗口支持富文本）。</summary>
        /// <param name="text">待着色文本。</param>
        public static string Emphasize(string text)
        {
            return "<color=" + ThemeColor + ">" + text + "</color>";
        }

        /// <summary>普通消息：初始化、状态变更等关键信息，始终输出。</summary>
        /// <param name="module">模块前缀，取 ModLogModule 常量。</param>
        /// <param name="message">消息正文。</param>
        public static void Msg(string module, string message)
        {
            Log.Message(Tag(module) + " " + message);
        }

        /// <summary>警告：可恢复的异常状况，始终输出。</summary>
        /// <param name="module">模块前缀，取 ModLogModule 常量。</param>
        /// <param name="message">消息正文。</param>
        public static void Warn(string module, string message)
        {
            Log.Warning(Tag(module) + " " + message);
        }

        /// <summary>错误：功能不可用等需要玩家注意的问题，始终输出。</summary>
        /// <param name="module">模块前缀，取 ModLogModule 常量。</param>
        /// <param name="message">消息正文。</param>
        public static void Error(string module, string message)
        {
            Log.Error(Tag(module) + " " + message);
        }

        /// <summary>异常：附完整堆栈。</summary>
        /// <param name="module">模块前缀，取 ModLogModule 常量。</param>
        /// <param name="message">消息正文。</param>
        /// <param name="ex">待记录的异常。</param>
        public static void Exception(string module, string message, System.Exception ex)
        {
            Log.Error(Tag(module) + " " + message + ": " + ex);
        }

        /// <summary>调试日志：仅 Debug 构建输出；[Conditional] 使 Release 编译期整体移除调用点。</summary>
        /// <param name="module">模块前缀，取 ModLogModule 常量。</param>
        /// <param name="message">消息正文。</param>
        [System.Diagnostics.Conditional("DEBUG")]
        public static void Debug(string module, string message)
        {
            Log.Message(Tag(module) + " [调试] " + message);
        }
    }
}
