using System;
using System.Linq;
using System.Reflection;
using RimWorld;
using Verse;

namespace MoelotlBloodIngredientRecycle
{
    /// <summary>
    /// 僵尸扩展（Rigor Mortis）的运行时反射桥接。
    /// 通过"按类型名反射 + 按字符串方法名反射"延迟绑定，避免在编译期硬引用 RigorMortis.dll，
    /// 从而保证玩家未订阅僵尸扩展时，本模组的其余功能（如催吐药）仍可正常加载运行。
    /// </summary>
    public static class RigorMortisRef
    {
        /// <summary>僵尸扩展的packageId</summary>
        public const string PackageId = "fxz.moelotlzombie.update";

        /// <summary>僵尸核心Comp的类型名（所有僵尸Pawn必带此Comp）</summary>
        private const string ZombieCompTypeName = "CompYinAndMalevolent";

        /// <summary>缓存的ChangeMalevolent方法信息（首次使用时反射获取）</summary>
        private static MethodInfo changeMalevolentMethod;

        /// <summary>僵尸扩展是否已激活</summary>
        public static bool IsActive => ModsConfig.IsActive(PackageId);

        /// <summary>
        /// 判断指定Pawn是否为僵尸（依据：是否带有僵尸核心Comp）
        /// </summary>
        /// <param name="pawn">目标Pawn</param>
        /// <returns>是否为僵尸</returns>
        public static bool IsZombie(Pawn pawn)
        {
            if (pawn == null || pawn.AllComps == null)
            {
                return false;
            }
            return pawn.AllComps.Any(comp => comp.GetType().Name == ZombieCompTypeName);
        }

        /// <summary>
        /// 为僵尸增加煞气（反射调用 RigorMortis.RMUtility.ChangeMalevolent(Pawn, float, bool)）。
        /// 僵尸扩展未激活或调用失败时静默忽略。
        /// </summary>
        /// <param name="zombie">目标僵尸</param>
        /// <param name="amount">增加的煞气值</param>
        public static void ChangeMalevolent(Pawn zombie, float amount)
        {
            if (!IsActive || zombie == null)
            {
                return;
            }
            try
            {
                if (changeMalevolentMethod == null)
                {
                    // 反射获取 RigorMortis.RMUtility 类型
                    Type rmUtilityType = GenTypes.GetTypeInAnyAssembly("RigorMortis.RMUtility");
                    if (rmUtilityType == null)
                    {
                        return;
                    }
                    changeMalevolentMethod = rmUtilityType.GetMethod("ChangeMalevolent",
                        BindingFlags.Public | BindingFlags.Static, null,
                        new[] { typeof(Pawn), typeof(float), typeof(bool) }, null);
                    if (changeMalevolentMethod == null)
                    {
                        return;
                    }
                }
                changeMalevolentMethod.Invoke(null, new object[] { zombie, amount, false });
            }
            catch (Exception e)
            {
                ModLog.Warning("调用僵尸扩展 ChangeMalevolent 失败: " + e);
            }
        }
    }
}
