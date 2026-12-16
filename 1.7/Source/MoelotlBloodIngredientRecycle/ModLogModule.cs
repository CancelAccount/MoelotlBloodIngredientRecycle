namespace MoelotlBloodIngredientRecycle
{
    /// <summary>
    /// 日志模块前缀常量：集中管理各功能模块的日志标签（日志分包）。
    /// 单 dll 承载多个功能模块，Player.log 中靠模块前缀区分来源；
    /// 模块名在此统一定义，避免调用点手写造成拼写漂移、日志无法检索。新增模块时只改这一处。
    /// </summary>
    public static class ModLogModule
    {
        /// <summary>核心基础设施与 mod 级事件（初始化、构建/包信息）。</summary>
        public const string Core = "Core";

        /// <summary>Harmony 补丁注入与挂载校验（血炉连接、效率乘区、炸炉公式、辅助线、红焰）。</summary>
        public const string Patch = "Patch";

        /// <summary>渲染与视觉（红焰动态辉光、血雾雾团与相关 Shader）。</summary>
        public const string Visual = "Visual";

        /// <summary>僵尸扩展联动（煞气增减、乞食行为等反射调用）。</summary>
        public const string Zombie = "Zombie";
    }
}
