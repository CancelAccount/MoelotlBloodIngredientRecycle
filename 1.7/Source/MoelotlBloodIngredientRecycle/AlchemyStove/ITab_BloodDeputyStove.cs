using System;
using System.Collections.Generic;
using RimWorld;
using UnityEngine;
using Verse;
using Verse.Sound;

namespace MoelotlBloodIngredientRecycle
{
    /// <summary>
    /// 血煞炉的燃料筛选标签页：继承 ITab，只列出定价表燃料（腐蚀肉块 + 僵尸材料）
    /// 与可展开的异象实体尸体分类（含各实体尸体细分项），确保页面精确展示可装填物品。
    /// 勾选状态复用 allowedStuffSettings.filter（存档由基类自动处理），
    /// WorkGiver 据此筛选，装填只允许有燃料值的物品。
    /// </summary>
    public class ITab_BloodDeputyStove : ITab
    {
        private static readonly Vector2 WinSize = new Vector2(300f, 480f);

        private const float RowHeight = 26f;

        /// <summary>异象实体尸体分类是否展开显示细分项（默认展开）。</summary>
        private bool entityCorpsesExpanded = true;

        /// <summary>列表滚动位置。</summary>
        private Vector2 scrollPosition;

        /// <summary>缓存的实体尸体分类与其细分尸体 def 列表（按标签排序）。</summary>
        private ThingCategoryDef cachedCorpseCategory;
        private List<ThingDef> cachedCorpseDefs;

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
        /// 填充标签页内容：定价表燃料按行列出；异象 DLC 存在时追加可展开的
        /// 「异象实体尸体」分类行，展开后逐项列出各实体尸体 def。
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
            List<ThingDef> fuelDefs = CollectFuelDefs(stove, ext);

            // 异象实体尸体分类（Anomaly 缺席时为 null，不显示该行）
            ThingCategoryDef entityCorpseCategory = BloodFuelUtility.GetEntityCorpsesCategory();
            List<ThingDef> entityCorpseDefs = GetEntityCorpseDefs(entityCorpseCategory);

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
                if (entityCorpseCategory != null)
                {
                    filter.SetAllow(entityCorpseCategory, false);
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
                if (entityCorpseCategory != null)
                {
                    filter.SetAllow(entityCorpseCategory, true);
                }
                SoundDefOf.Checkbox_TurnedOn.PlayOneShotOnCamera(null);
            }

            // 内容区滚动列表：燃料项 + 实体尸体分类行 + 展开后的尸体细分项
            float listTop = clearRect.yMax + 3f;
            Rect scrollOuter = new Rect(3f, listTop, rect.width - 6f, rect.height - listTop - 3f);
            int corpseRowCount = entityCorpseCategory != null && entityCorpsesExpanded && entityCorpseDefs != null
                ? entityCorpseDefs.Count
                : 0;
            int rowCount = fuelDefs.Count + (entityCorpseCategory != null ? 1 : 0) + corpseRowCount;
            float contentHeight = rowCount * RowHeight + 4f;
            Rect viewRect = new Rect(0f, 0f, scrollOuter.width - 16f, contentHeight);
            Widgets.BeginScrollView(scrollOuter, ref scrollPosition, viewRect);
            float rowWidth = viewRect.width;
            float rowY = 0f;

            // 燃料勾选框列表：[icon] [label] [checkbox]，整行可点击/拖动批量切换（paintable）
            for (int i = 0; i < fuelDefs.Count; i++)
            {
                ThingDef def = fuelDefs[i];
                bool allowed = filter.Allows(def);
                // 整行作为可拖动切换区域：paintable 启用后按住鼠标划过各行会批量切换为相同状态
                Widgets.ToggleInvisibleDraggable(new Rect(0f, rowY, rowWidth, RowHeight), ref allowed, true, true);
                Widgets.ThingIcon(new Rect(3f, rowY, 24f, 24f), def);
                Widgets.Label(new Rect(30f, rowY, rowWidth - 60f, 24f), def.LabelCap);
                Widgets.CheckboxDraw(rowWidth - 27f, rowY, allowed, false, 24f, null, null);
                filter.SetAllow(def, allowed);
                rowY += RowHeight;
            }

            // 异象实体尸体分类行：折叠箭头 + 分类整体勾选/取消，标签取分类 Def 自身（随游戏语言）
            if (entityCorpseCategory != null)
            {
                bool allAllowed = entityCorpseDefs != null && entityCorpseDefs.Count > 0;
                if (entityCorpseDefs != null)
                {
                    for (int i = 0; i < entityCorpseDefs.Count; i++)
                    {
                        if (!filter.Allows(entityCorpseDefs[i]))
                        {
                            allAllowed = false;
                            break;
                        }
                    }
                }

                // 折叠箭头单独占左侧 22 像素，不与整行点击区重叠
                if (Widgets.ButtonImage(new Rect(3f, rowY + 4f, 18f, 18f), entityCorpsesExpanded ? TexButton.Collapse : TexButton.Reveal))
                {
                    entityCorpsesExpanded = !entityCorpsesExpanded;
                    if (entityCorpsesExpanded)
                    {
                        SoundDefOf.TabOpen.PlayOneShotOnCamera(null);
                    }
                    else
                    {
                        SoundDefOf.TabClose.PlayOneShotOnCamera(null);
                    }
                }

                bool allowed = allAllowed;
                Widgets.ToggleInvisibleDraggable(new Rect(22f, rowY, rowWidth - 22f, RowHeight), ref allowed, true, true);
                // 大类行不显示图标，避免用单个尸体图标代表整类造成误导
                Widgets.Label(new Rect(24f, rowY, rowWidth - 54f, 24f), entityCorpseCategory.LabelCap);
                Widgets.CheckboxDraw(rowWidth - 27f, rowY, allowed, false, 24f, null, null);
                if (allowed != allAllowed)
                {
                    filter.SetAllow(entityCorpseCategory, allowed);
                }
                rowY += RowHeight;

                // 展开后的尸体细分项：逐项独立勾选（同步影响父分类状态）
                if (entityCorpsesExpanded && entityCorpseDefs != null)
                {
                    for (int i = 0; i < entityCorpseDefs.Count; i++)
                    {
                        ThingDef corpseDef = entityCorpseDefs[i];
                        bool corpseAllowed = filter.Allows(corpseDef);
                        Widgets.ToggleInvisibleDraggable(new Rect(24f, rowY, rowWidth - 24f, RowHeight), ref corpseAllowed, true, true);
                        DrawThingOrCorpseIcon(new Rect(26f, rowY, 24f, 24f), corpseDef);
                        Widgets.Label(new Rect(53f, rowY, rowWidth - 83f, 24f), corpseDef.LabelCap);
                        Widgets.CheckboxDraw(rowWidth - 27f, rowY, corpseAllowed, false, 24f, null, null);
                        filter.SetAllow(corpseDef, corpseAllowed);
                        rowY += RowHeight;
                    }
                }
            }

            Widgets.EndScrollView();
            Widgets.EndGroup();
        }

        /// <summary>
        /// 绘制物品图标；尸体 def 自身 uiIcon 为 BadTex（原版 ThingIcon 会直接返回），
        /// 改为取 corpseDef.ingestible.sourceDef 对应种族的 UI 图标绘制。
        /// </summary>
        private static void DrawThingOrCorpseIcon(Rect rect, ThingDef def)
        {
            if (def == null)
            {
                return;
            }
            if (def.IsCorpse && def.ingestible?.sourceDef != null)
            {
                Widgets.ThingIcon(rect, def.ingestible.sourceDef);
                return;
            }
            Widgets.ThingIcon(rect, def);
        }

        /// <summary>
        /// 获取异象实体尸体分类下的细分尸体 def 列表（按标签排序，结果缓存）。
        /// </summary>
        private List<ThingDef> GetEntityCorpseDefs(ThingCategoryDef category)
        {
            if (category == null)
            {
                return null;
            }
            if (cachedCorpseDefs == null || cachedCorpseCategory != category)
            {
                cachedCorpseCategory = category;
                cachedCorpseDefs = new List<ThingDef>();
                foreach (ThingDef descendant in category.DescendantThingDefs)
                {
                    if (descendant != null && !cachedCorpseDefs.Contains(descendant))
                    {
                        cachedCorpseDefs.Add(descendant);
                    }
                }
                cachedCorpseDefs.Sort((a, b) => string.Compare(a.LabelCap, b.LabelCap, StringComparison.CurrentCultureIgnoreCase));
            }
            return cachedCorpseDefs;
        }

        /// <summary>
        /// 收集筛选页要展示的燃料 def：定价表（腐蚀肉块 + 僵尸材料）优先，
        /// 再用 defaultStorageSettings 中已配置的非尸体物品兜底补全，避免 DefOf 缺失导致丢行。
        /// </summary>
        private static List<ThingDef> CollectFuelDefs(Building_BloodDeputyStove stove, ModExtension_BloodFuel ext)
        {
            List<ThingDef> fuelDefs = new List<ThingDef>();

            ThingDef bloodIngredient = BloodFuelUtility.GetBloodIngredientDef();
            if (bloodIngredient != null)
            {
                fuelDefs.Add(bloodIngredient);
            }

            if (ext != null && ext.fuelDefs != null)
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

            ThingFilter defaultFilter = stove.def?.building?.defaultStorageSettings?.filter;
            if (defaultFilter != null)
            {
                foreach (ThingDef def in defaultFilter.AllowedThingDefs)
                {
                    if (def == null || fuelDefs.Contains(def) || IsCorpseDef(def))
                    {
                        continue;
                    }
                    fuelDefs.Add(def);
                }
            }

            return fuelDefs;
        }

        /// <summary>
        /// 判断 def 是否尸体类（由异象实体尸体分类行单独展示，不放入普通燃料勾选列表）。
        /// </summary>
        private static bool IsCorpseDef(ThingDef def)
        {
            if (def == null)
            {
                return false;
            }
            if (def.thingClass != null && typeof(Corpse).IsAssignableFrom(def.thingClass))
            {
                return true;
            }
            ThingCategoryDef entityCorpseCategory = BloodFuelUtility.GetEntityCorpsesCategory();
            return entityCorpseCategory != null
                && def.thingCategories != null
                && def.thingCategories.Contains(entityCorpseCategory);
        }
    }
}
