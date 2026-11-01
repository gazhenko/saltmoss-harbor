using System.Collections.Generic;
using UnityEngine;

namespace Saltmoss
{
    /// <summary>
    /// Beachcombing (Neighbours): every morning the tide leaves three to five finds on the beach and in the tide pools —
    /// shells, sea glass, the odd treasure — each a little clay piece on the sand with a sparkle. Pip picks them up
    /// (into the pocket, the journal, the shelf, a gift). A stormy night washes up one more.
    /// </summary>
    public class Beachcomb : MonoBehaviour
    {
        public static Beachcomb I { get; private set; }
        public Vector3[] spots = new Vector3[0];

        readonly List<GameObject> live = new List<GameObject>();

        void Awake() { I = this; }
        void OnEnable() => GameFlow.DayStarted += Morning;
        void OnDisable() => GameFlow.DayStarted -= Morning;
        void Start() => Resync();

        void Morning()
        {
            Wash();
            Show();
        }

        /// <summary>Today's finds on the sand (after loading, a new day).</summary>
        public void Resync()
        {
            if (GameState.D.beachDay != GameState.D.day) Wash();
            Show();
        }

        void Wash()
        {
            var D = GameState.D;
            D.beach.Clear();
            D.beachDay = D.day;
            if (spots.Length == 0) return;
            var rng = new System.Random(D.day * 6151 + 3);
            int n = 3 + rng.Next(3) + (D.weather >= (int)Weather.Squalls ? 1 : 0);
            var free = new List<int>();
            for (int i = 0; i < spots.Length; i++) free.Add(i);
            for (int k = 0; k < n && free.Count > 0; k++)
            {
                int pick = free[rng.Next(free.Count)];
                free.Remove(pick);
                var d = Roll(rng);
                if (d == null) break;
                var p = spots[pick];
                D.beach.Add(new BeachFind { item = d.id, x = p.x, y = p.y, z = p.z });
            }
        }

        static ItemDef Roll(System.Random rng)
        {
            float total = 0f;
            var pool = new List<ItemDef>();
            foreach (var d in Catalog.All)
                if ((d.zones & ZoneMask.Beach) != 0 && d.weight > 0f && d.kind != Kind.Fish && d.kind != Kind.Crab) { pool.Add(d); total += d.weight; }
            if (pool.Count == 0) return null;
            double r = rng.NextDouble() * total;
            foreach (var d in pool) { r -= d.weight; if (r <= 0) return d; }
            return pool[pool.Count - 1];
        }

        void Show()
        {
            foreach (var g in live) if (g != null) Destroy(g);
            live.Clear();
            if (ModelBank.I == null) return;
            foreach (var f in GameState.D.beach)
            {
                var def = Catalog.Get(f.item);
                if (def == null) continue;
                var at = new Vector3(f.x, f.y, f.z);
                if (Physics.Raycast(at + Vector3.up * 3f, Vector3.down, out var hit, 8f, 1 << 10, QueryTriggerInteraction.Ignore)) at = hit.point;
                var root = new GameObject("BeachFind_" + f.item);
                root.transform.position = at;
                var yaw = Quaternion.Euler(0f, (f.x * 37f + f.z * 11f) % 360f, 0f);
                var go = ModelBank.I.Spawn(def.model, at, yaw * Quaternion.Euler(0f, 0f, 75f), root.transform);
                var cm = go.GetComponent<ClayModel>();
                if (cm != null)
                {
                    var b = cm.VisualBounds();
                    float size = Mathf.Max(b.size.x, b.size.y, b.size.z);
                    if (size > 0.35f) go.transform.localScale = Vector3.one * (0.35f / size);
                    else if (size > 0.01f && size < 0.16f) go.transform.localScale = Vector3.one * Mathf.Min(3f, 0.16f / size);   // findable
                    b = cm.VisualBounds();
                    // half sunk in the sand
                    go.transform.position += Vector3.up * (at.y - b.min.y - b.size.y * 0.3f);
                }
                var spot = root.AddComponent<BeachFindSpot>();
                spot.find = f;
                spot.radius = 1.5f;
                spot.anchorOffset = new Vector3(0f, 0.6f, 0f);
                live.Add(root);
            }
        }

        public void Take(BeachFindSpot spot)
        {
            var def = Catalog.Get(spot.find.item);
            GameState.D.beach.Remove(spot.find);
            live.Remove(spot.gameObject);
            Destroy(spot.gameObject);
            AudioDirector.Play("shell_pickup", spot.transform.position, 0.8f);
            PlayerController.I?.anim?.Play(Gesture.Cheer, 0.8f);
            if (def == null) return;
            GameState.Catch(def);
            GameState.Say($"Found {def.name}!");
            GameState.SetFlag("beachcombed");
        }
    }

    /// <summary>One find on the sand: sparkles, and can be picked up.</summary>
    public class BeachFindSpot : Interactable
    {
        public BeachFind find;
        float glint;

        public override string Prompt => "Pick up " + (Catalog.Get(find?.item)?.name ?? "the find");
        public override bool CanInteract(PlayerController p) => !DialogueRunner.Active && find != null;
        public override void Interact(PlayerController p) => Beachcomb.I?.Take(this);

        void Update()
        {
            glint -= Time.deltaTime;
            if (glint > 0f || !ClayClock.SteppedThisFrame) return;
            glint = Random.Range(0.9f, 2.2f);
            CottonPuff.Emit(transform.position + new Vector3(Random.Range(-0.15f, 0.15f), 0.15f, Random.Range(-0.15f, 0.15f)), new Color(2.4f, 2.3f, 1.9f), 0.12f, Vector3.up * 0.35f, 0.6f);
        }
    }
}
