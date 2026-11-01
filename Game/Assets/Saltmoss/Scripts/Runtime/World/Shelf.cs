using System.Collections.Generic;
using UnityEngine;

namespace Saltmoss
{
    /// <summary>
    /// Pip's porch shelf (Neighbours): twelve places for favourite finds — shells, treasures, Gran's keepsakes. Shelving
    /// something takes it out of Pip's pockets; taking it back puts it in again. Villagers walking past now and then
    /// stop to admire it. <c>!event shelf</c> opens the tray.
    /// </summary>
    public class Shelf : MonoBehaviour
    {
        public static Shelf I { get; private set; }
        public const int Places = 12;

        readonly Transform[] slots = new Transform[Places];
        readonly GameObject[] shown = new GameObject[Places];
        readonly string[] shownId = new string[Places];

        static List<string> Data
        {
            get
            {
                var s = GameState.D.shelf;
                while (s.Count < Places) s.Add("");
                return s;
            }
        }

        void Awake() { I = this; }

        void Start()
        {
            var m = GetComponentInChildren<ClayModel>();
            for (int i = 0; i < Places; i++) slots[i] = m != null ? m.Socket("slot_" + i) : null;
            Refresh();
        }

        /// <summary>Show what's on the shelf (after loading, or a change).</summary>
        public void Refresh()
        {
            var data = Data;
            for (int i = 0; i < Places; i++)
            {
                string id = data[i];
                if (shownId[i] == id) continue;
                if (shown[i] != null) Destroy(shown[i]);
                shown[i] = null;
                shownId[i] = id;
                var def = string.IsNullOrEmpty(id) ? null : Catalog.Get(id);
                if (def == null || slots[i] == null || ModelBank.I == null) continue;
                var go = ModelBank.I.Spawn(def.model, slots[i].position, slots[i].rotation * Quaternion.Euler(0f, 160f + i * 23f % 40f, 0f), slots[i]);
                var cm = go.GetComponent<ClayModel>();
                if (cm != null)
                {
                    var b = cm.VisualBounds();
                    float size = Mathf.Max(b.size.x, b.size.y, b.size.z);
                    // fit the place: big things shrink, tiny shells and lockets are shown up a little
                    if (size > 0.3f) go.transform.localScale = Vector3.one * (0.3f / size);
                    else if (size > 0.01f && size < 0.15f) go.transform.localScale = Vector3.one * Mathf.Min(3f, 0.15f / size);
                    // sit it on the board
                    b = cm.VisualBounds();
                    go.transform.position += Vector3.up * (slots[i].position.y - b.min.y);
                }
                shown[i] = go;
            }
        }

        public static int Count { get { int n = 0; foreach (var s in Data) if (!string.IsNullOrEmpty(s)) n++; return n; } }

        static bool Shelvable(ItemDef d) => d.kind != Kind.Fish && d.kind != Kind.Crab;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Register()
        {
            GameFlow.On("shelf", (a, done) =>
            {
                var data = Data;
                var ids = new List<string>();
                foreach (var s in data) if (!string.IsNullOrEmpty(s) && !ids.Contains(s)) ids.Add(s);
                foreach (var id in ItemPicker.Carried(Shelvable)) if (!ids.Contains(id)) ids.Add(id);
                string Label(string id)
                {
                    var def = Catalog.Get(id);
                    int i = data.IndexOf(id);
                    return i >= 0 ? $"{def.name}\n<color=#3f7f7c><b>take back</b></color>" : $"{def.name}\n<b>×{ItemPicker.CarriedCount(id)}</b>";
                }
                string note = Count >= Places ? "The shelf's full — pick something to take back first." : "Pick a find to put on show, or one to take back.";
                ItemPicker.Open($"The porch shelf  ({Count}/{Places})", note, ids, "Done", id =>
                {
                    if (id != null)
                    {
                        int at = data.IndexOf(id);
                        if (at >= 0)
                        {
                            data[at] = "";
                            GameState.Add(GameState.D.pocket, id);
                            AudioDirector.UI("shell_pickup", 0.7f);
                        }
                        else if (Count < Places)
                        {
                            var D = GameState.D;
                            foreach (var list in new[] { D.pocket, D.stock, D.hold })
                                if (GameState.Count(list, id) > 0) { GameState.Remove(list, id, 1); break; }
                            data[data.IndexOf("")] = id;
                            AudioDirector.UI("item_get", 0.6f);
                            GameState.SetFlag("shelf_used");
                        }
                        else GameState.Say("The shelf's full! Take something back first.");
                        GameState.Notify();
                        I?.Refresh();
                    }
                    done();
                });
            });
        }
    }
}
