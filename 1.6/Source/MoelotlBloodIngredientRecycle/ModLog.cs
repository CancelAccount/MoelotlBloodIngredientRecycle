using Verse;

namespace MoelotlBloodIngredientRecycle
{
    /// <summary>
    /// 本模组统一日志管理：所有日志输出自动附带模组名前缀，便于在Player.log中筛选。
    /// 各功能模块请通过本类输出日志，不要直接调用Verse.Log。
    /// </summary>
    public static class ModLog
    {
        /// <summary>统一日志前缀（[ModName] 标准格式）</summary>
        public const string LogPrefix = "[MoelotlBloodIngredientRecycle] ";

        /// <summary>输出普通日志</summary>
        /// <param name="message">日志内容</param>
        public static void Message(string message)
        {
            Log.Message(LogPrefix + message);
        }

        /// <summary>输出警告日志</summary>
        /// <param name="message">日志内容</param>
        public static void Warning(string message)
        {
            Log.Warning(LogPrefix + message);
        }

        /// <summary>输出错误日志</summary>
        /// <param name="message">日志内容</param>
        public static void Error(string message)
        {
            Log.Error(LogPrefix + message);
        }
    }
}
