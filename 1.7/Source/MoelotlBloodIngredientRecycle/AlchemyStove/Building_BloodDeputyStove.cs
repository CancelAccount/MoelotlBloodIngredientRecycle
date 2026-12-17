using System.Text;
using Axolotl;
using RimWorld;
using Verse;

namespace MoelotlBloodIngredientRecycle
{
    /// <summary>
    /// 血煞炉：继承萌螈普通副炉（Building_DeputyStove_Neolithic）。
    /// 燃料点数/主炉链接/存档全部沿用基类；只扩展检查面板状态提示。
    /// 装填走本模组自有WorkGiver/JobDriver，不patch萌螈任何装填方法。
    /// </summary>
    public class Building_BloodDeputyStove : Building_DeputyStove_Neolithic
    {
        public Building_BloodDeputyStove()
        {
        }

        /// <summary>
        /// 选中血煞炉时自动打开燃料筛选页，与本体返魂炉的交互一致。
        /// </summary>
        public override void Notify_ThingSelected()
        {
            base.Notify_ThingSelected();
            InspectPaneUtility.OpenTab(typeof(ITab_BloodDeputyStove));
        }

        public override string GetInspectString()
        {
            StringBuilder stringBuilder = new StringBuilder();
            string baseString = base.GetInspectString();
            if (!string.IsNullOrEmpty(baseString))
            {
                stringBuilder.Append(baseString);
                stringBuilder.AppendLine();
            }

            if (!HarmonyInit.PatchesReady)
            {
                stringBuilder.AppendLine("MoelotlBloodStove_PatchesFailed".Translate());
            }

            return stringBuilder.ToString().TrimEndNewlines();
        }
    }
}
