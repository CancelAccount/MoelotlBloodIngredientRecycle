using System.Collections.Generic;
using RimWorld;
using UnityEngine;
using Verse;
using Verse.Sound;

namespace MoelotlBloodIngredientRecycle
{
    /// <summary>
    /// 血煞炉的燃料筛选标签页：继承 ITab（非通用存储标签页），
    /// 遍历定价表（腐蚀肉块 + 僵尸材料）只显示有燃料值的物品勾选框。
    /// 勾选状态复用 allowedStuffSettings.filter（存档由基类自动处理），
    /// WorkGiver 据此筛选，装填只允许有燃料值的物品。
    /// </summary>
    public class ITab_BloodDeputyStove : ITab
    {
        private static readonly Vector2 WinSize = new Vector2(300f, 480f);

        /// <summary>
        /// 构造函数：设置标签页大小和标题。
        /// </summary>
        public ITab_BloodDeputyStove()
        {
            this.size = WinSize;
            // InspectPaneUtility 会对此键再做一次 Translate，因此这里存原始key而非翻译结果
            this.labelKey = "MoelotlBloodStove_Tab_BloodFuel";
        }

        /// <summary>
        /// 填充标签页内容：遍历定价表（腐蚀肉块 + 僵尸材料）只显示有燃料值的物品勾选框。
        /// </summary>
        protected override void FillTab()
        {
            // 重置GUI状态，避免继承其他窗口的字体/颜色/对齐设置
            Text.Font = GameFont.Small;
            Text.Anchor = TextAnchor.UpperLeft;
            GUI.color = Color.white;

            Building_BloodDeputyStove stove = base.SelThing as Building_BloodDeputyStove;
            if (stove == null || stove.allowedStuffSettings == null)
            {
                return;
            }

            ModExtension_BloodFuel ext = MoelotlAlchemyDefOf.Moelotl_BloodDeputyStove.GetModExtension<ModExtension_BloodFuel>();
            if (ext == null)
            {
                return;
            }

            // 收集定价表燃料（腐蚀肉块 + 僵尸材料）
            List<ThingDef> fuelDefs = new List<ThingDef>();
            if (MoelotlAlchemyDefOf.Axolotl_BloodIngredient != null)
            {
                fuelDefs.Add(MoelotlAlchemyDefOf.Axolotl_BloodIngredient);
            }
            if (ext.fuelDefs != null)
            {
                for (int i = 0; i < ext.fuelDefs.Count; i++)
                {
                    FuelPriceEntry entry = ext.fuelDefs[i];
                    if (entry != null && entry.def != null && !fuelDefs.Contains(entry.def))
                    {
                        fuelDefs.Add(entry.def);
                    }
                }
            }
            
            // 过滤出有燃料值的物品
            ThingFilter filter = stove.allowedStuffSettings.filter;

            Rect rect = new Rect(0f, 0f, WinSize.x, WinSize.y).ContractedBy(10f);
            // 顶部留出关闭按钮空间，避免框与右上角关闭按钮重叠
            rect.yMin += 20f;
            Widgets.BeginGroup(rect);

            // 画框
            Widgets.DrawMenuSection(new Rect(0f, 0f, rect.width, rect.height));

            // 顶部按钮：ClearAll / AllowAll（布局与 ITab_Storage 一致，避开右上角关闭按钮）
            float buttonWidth = (rect.width - 2f) / 2f - 3f - 1.5f;
            Rect clearRect = new Rect(3f, 3f, buttonWidth, 24f);
            if (Widgets.ButtonText(clearRect, "ClearAll".Translate(), true, true, true, null))
            {
                for (int i = 0; i < fuelDefs.Count; i++)
                {
                    filter.SetAllow(fuelDefs[i], false);
                }
                SoundDefOf.Checkbox_TurnedOff.PlayOneShotOnCamera(null);
            }
            Rect allowRect = new Rect(clearRect.xMax + 3f, 3f, buttonWidth, 24f);
            if (Widgets.ButtonText(allowRect, "AllowAll".Translate(), true, true, true, null))
            {
                for (int i = 0; i < fuelDefs.Count; i++)
                {
                    filter.SetAllow(fuelDefs[i], true);
                }
                SoundDefOf.Checkbox_TurnedOn.PlayOneShotOnCamera(null);
            }

            // 燃料勾选框列表：[icon] [label] [checkbox]，整行可点击/拖动批量切换（paintable）
            float rowY = clearRect.yMax + 3f;
            for (int i = 0; i < fuelDefs.Count; i++)
            {
                ThingDef def = fuelDefs[i];
                bool allowed = filter.Allows(def);
                // 整行作为可拖动切换区域：paintable 启用后按住鼠标划过各行会批量切换为相同状态
                Widgets.ToggleInvisibleDraggable(new Rect(0f, rowY, rect.width, 26f), ref allowed, true, true);
                Widgets.ThingIcon(new Rect(3f, rowY, 24f, 24f), def);
                Widgets.Label(new Rect(30f, rowY, rect.width - 60f, 24f), def.LabelCap);
                Widgets.CheckboxDraw(rect.width - 27f, rowY, allowed, false, 24f, null, null);
                filter.SetAllow(def, allowed);
                rowY += 26f;
            }

            Widgets.EndGroup();
        }
    }
}
