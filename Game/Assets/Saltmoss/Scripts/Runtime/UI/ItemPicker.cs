using System;
using System.Collections.Generic;
using TMPro;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

namespace Saltmoss
{
    /// <summary>
    /// A clay tray of items to choose one from (gifts for the neighbours, finds for the porch shelf): a scrolling grid
    /// of icons with counts, a title, and a way out. Sits above the dialogue box, since it's usually opened mid-scene.
    /// </summary>
    public class ItemPicker : MonoBehaviour
    {
        public static bool Showing { get; private set; }
        static ItemPicker inst;

        Canvas canvas;
        RectTransform viewport, content;
        TextMeshProUGUI title, sub;
        Button cancel;
        readonly List<GameObject> cells = new List<GameObject>();
        Action<string> onPick;
        float openedAt;
        bool hadMenu, hadSuspend;

        const float Cell = 168f, Gap = 16f;
        const int Columns = 6;

        /// <summary>Everything Pip carries (pocket, cold store, hold), one entry per kind.</summary>
        public static List<string> Carried(Func<ItemDef, bool> filter = null)
        {
            var D = GameState.D;
            var ids = new List<string>();
            foreach (var list in new[] { D.pocket, D.stock, D.hold })
                foreach (var s in list)
                {
                    var def = Catalog.Get(s.id);
                    if (def != null && !ids.Contains(s.id) && (filter == null || filter(def))) ids.Add(s.id);
                }
            return ids;
        }

        public static int CarriedCount(string id)
        {
            var D = GameState.D;
            return GameState.Count(D.pocket, id) + GameState.Count(D.stock, id) + GameState.Count(D.hold, id);
        }

        /// <summary>Show the tray; <paramref name="pick"/> gets the chosen id, or null if Pip backs out.</summary>
        public static void Open(string heading, string note, List<string> ids, string cancelLabel, Action<string> pick, Func<string, string> label = null)
        {
            if (inst == null)
            {
                var go = new GameObject("ItemPicker");
                DontDestroyOnLoad(go);
                inst = go.AddComponent<ItemPicker>();
                inst.Build();
            }
            inst.Show(heading, note, ids, cancelLabel, pick, label);
        }

        void Build()
        {
            canvas = ClayUI.Canvas("PickerCanvas", 58, transform);
            var root = canvas.transform;
            var panel = ClayUI.Panel("Panel", root, "panel_cream", new Vector2(0.5f, 0.5f), new Vector2(0f, 40f), new Vector2(1240f, 780f));
            title = ClayUI.Text("Title", panel.transform, "", 50f, ClayUI.Red, TextAlignmentOptions.Top, true);
            title.margin = new Vector4(0, 30, 0, 0);
            sub = ClayUI.Text("Sub", panel.transform, "", 26f, ClayUI.Muted, TextAlignmentOptions.Top);
            sub.margin = new Vector4(40, 96, 40, 0);
            viewport = ClayUI.Rect("Viewport", panel.transform, new Vector2(0.5f, 0.5f), new Vector2(0.5f, 0.5f), new Vector2(0f, -10f), new Vector2(Columns * Cell + (Columns - 1) * Gap + 8f, 2 * Cell * 1.15f + Gap + 40f));
            viewport.gameObject.AddComponent<RectMask2D>();
            content = ClayUI.Rect("Content", viewport, new Vector2(0.5f, 1f), new Vector2(0.5f, 1f), Vector2.zero, new Vector2(Columns * Cell + (Columns - 1) * Gap, 10f), new Vector2(0.5f, 1f));
            var gl = content.gameObject.AddComponent<GridLayoutGroup>();
            gl.cellSize = new Vector2(Cell, Cell * 1.15f);
            gl.spacing = new Vector2(Gap, Gap);
            gl.padding = new RectOffset(0, 0, 8, 8);
            gl.constraint = GridLayoutGroup.Constraint.FixedColumnCount;
            gl.constraintCount = Columns;
            gl.childAlignment = TextAnchor.UpperCenter;
            var fit = content.gameObject.AddComponent<ContentSizeFitter>();
            fit.verticalFit = ContentSizeFitter.FitMode.PreferredSize;
            var sr = viewport.gameObject.AddComponent<ScrollRect>();
            sr.content = content;
            sr.horizontal = false;
            sr.movementType = ScrollRect.MovementType.Clamped;
            sr.scrollSensitivity = 40f;
            cancel = ClayUI.Button("Cancel", panel.transform, "Never mind", new Vector2(0.5f, 0f), new Vector2(0f, 56f), new Vector2(380f, 84f), () => Pick(null), 30f);
            canvas.gameObject.SetActive(false);
        }

        void Show(string heading, string note, List<string> ids, string cancelLabel, Action<string> pick, Func<string, string> label)
        {
            onPick = pick;
            openedAt = Time.unscaledTime;
            Showing = true;
            canvas.gameObject.SetActive(true);
            hadMenu = GameFlow.I != null && GameFlow.I.InMenu;
            if (GameFlow.I != null) GameFlow.I.InMenu = true;
            hadSuspend = DialogueUI.Suspended;
            DialogueUI.Suspended = true;
            title.text = heading;
            sub.text = ids.Count > 0 ? note : "Nothing to choose from right now.";
            var ct = cancel.GetComponentInChildren<TextMeshProUGUI>();
            if (ct != null) ct.text = cancelLabel ?? "Never mind";
            foreach (var g in cells) Destroy(g);
            cells.Clear();
            content.anchoredPosition = Vector2.zero;
            Button first = null;
            foreach (var id in ids)
            {
                var def = Catalog.Get(id);
                if (def == null) continue;
                var cell = ClayUI.Panel("Cell", content, "slot", new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(Cell, Cell * 1.15f));
                cell.raycastTarget = true;
                var b = cell.gameObject.AddComponent<Button>();
                b.transition = Selectable.Transition.ColorTint;
                var cb = b.colors; cb.selectedColor = new Color(1f, 0.85f, 0.5f); cb.highlightedColor = cb.selectedColor; b.colors = cb;
                string pid = id;
                b.onClick.AddListener(() => { AudioDirector.UI("ui_click"); Pick(pid); });
                cell.gameObject.AddComponent<Squish>();
                var ic = ClayUI.Panel("Icon", cell.transform, null, new Vector2(0.5f, 0.62f), Vector2.zero, new Vector2(118f, 118f));
                ic.sprite = ItemStage.Ensure().Icon(id);
                ic.color = Color.white;
                ic.preserveAspect = true;
                string text = label != null ? label(id) : $"{def.name}\n<b>×{CarriedCount(id)}</b>";
                var t = ClayUI.Text("Label", cell.transform, text, 20f, ClayUI.Ink, TextAlignmentOptions.Bottom);
                t.margin = new Vector4(8, 0, 8, 10);
                cells.Add(cell.gameObject);
                if (first == null) first = b;
            }
            ClayUI.Select(first != null ? first : cancel);
            AudioDirector.UI("ui_open", 0.6f);
        }

        void Pick(string id)
        {
            if (Time.unscaledTime - openedAt < 0.25f) return;   // the key that opened the tray must not also pick
            canvas.gameObject.SetActive(false);
            Showing = false;
            if (GameFlow.I != null) GameFlow.I.InMenu = hadMenu;
            DialogueUI.Suspended = hadSuspend;
            var cb = onPick;
            onPick = null;
            cb?.Invoke(id);
        }

        void Update()
        {
            if (!Showing) return;
            if (GameInput.Back.WasPressedThisFrame()) { Pick(null); return; }
            // keep the selected cell in view when stepping through with a pad or the keys
            var sel = EventSystem.current != null ? EventSystem.current.currentSelectedGameObject : null;
            if (sel == null || sel.transform.parent != content) return;
            var rt = (RectTransform)sel.transform;
            float top = -rt.anchoredPosition.y - rt.rect.height * 0.5f, bottom = top + rt.rect.height;
            float view = viewport.rect.height, y = content.anchoredPosition.y;
            if (top < y) y = top - 8f;
            else if (bottom > y + view) y = bottom - view + 8f;
            content.anchoredPosition = new Vector2(0f, Mathf.Max(0f, y));
        }
    }
}
