using System.Collections.Generic;
using UnityEngine;

namespace Saltmoss
{
    /// <summary>
    /// Lantern Night (Neighbours): two days after the fresh paint goes on, and every ten days after, the whole harbour
    /// gathers on the pier from seven in the evening. Paper lanterns are strung up, the Otter Twins bring their chowder
    /// cart, everyone has a festival line (and a story to finish), and at nine they all send a lantern out to sea.
    /// </summary>
    public class Festival : MonoBehaviour
    {
        public static Festival I { get; private set; }
        public const float Opens = 19f, Release = 21f, End = 23.5f, SetUp = 16f;
        public const int Interval = 10;

        /// <summary>Lantern strings, the chowder cart, the twins: shown on festival day from the afternoon.</summary>
        public List<GameObject> dressing = new List<GameObject>();
        /// <summary>Where the floating lanterns are launched from (end of the pier).</summary>
        public Transform launch;

        static readonly string[] Crowd = { "walter", "nell", "marge", "inkwell", "shelby", "tern" };

        public static bool Today => GameState.D.festivalDay >= 0 && GameState.D.day == GameState.D.festivalDay;
        /// <summary>The festival's on (the <c>festival</c> condition): festival day, evening.</summary>
        public static bool On => Today && GameState.D.hour >= Opens && GameState.D.hour < End;

        readonly List<Light> stringLights = new List<Light>();
        readonly HashSet<string> greeted = new HashSet<string>();
        readonly List<GameObject> floating = new List<GameObject>();
        bool gathered, dressed;
        int greetedDay = -1;

        void Awake() { I = this; }

        void OnEnable()
        {
            GameFlow.DayStarted += Morning;
            DialogueRunner.NodeStarted += OnNode;
        }

        void OnDisable()
        {
            GameFlow.DayStarted -= Morning;
            DialogueRunner.NodeStarted -= OnNode;
        }

        void Start()
        {
            foreach (var d in dressing)
            {
                if (d == null) continue;
                var cm = d.GetComponent<ClayModel>();
                if (cm == null) continue;
                for (int i = 0; i < 8; i++)
                {
                    var s = cm.Socket("light_" + i);
                    if (s == null) continue;
                    var l = new GameObject("LanternLight").AddComponent<Light>();
                    l.transform.SetParent(s, false);
                    l.type = LightType.Point;
                    l.color = new Color(1f, 0.7f, 0.42f);
                    l.range = 5f;
                    l.intensity = 0f;
                    l.shadows = LightShadows.None;
                    stringLights.Add(l);
                }
            }
            Resync();
        }

        /// <summary>The lanterns are lit again (restoration 2): the first Lantern Night is two days away.</summary>
        public static void ScheduleFirst()
        {
            var D = GameState.D;
            if (D.festivalDay < 0) D.festivalDay = D.day + 2;
            Calendar();
        }

        static void Calendar()
        {
            var D = GameState.D;
            if (D.festivalDay < 0) return;
            // a Lantern Night that came and went (slept through, or after the release): the next is ten days on
            while (D.festivalDay < D.day || (D.festivalDay == D.day && GameState.Flag("lantern_released"))) { D.festivalDay += Interval; D.flags.Remove("lantern_released"); }
            bool soon = D.festivalDay - D.day <= 2;
            if (soon && !GameState.Flag("lantern_soon"))
            {
                GameState.SetFlag("lantern_soon");
                D.flags.Remove("lantern_announced");   // Marge announces each one
            }
            else if (!soon) D.flags.Remove("lantern_soon");
        }

        void Morning()
        {
            Calendar();
            if (Today) GameState.Say("It's Lantern Night! Everyone's meeting on the pier at seven.");
            Resync();
        }

        public void Resync()
        {
            // a save from before the expansion that's already freshly painted: Lantern Night in two days
            if (GameState.D.restoration >= 2 && GameState.D.festivalDay < 0) ScheduleFirst();
            Calendar();
            gathered = false;
            Apply(true);
        }

        void Update()
        {
            if (!ClayClock.SteppedThisFrame) return;
            Apply(false);
            UpdateLights();
        }

        void Apply(bool force)
        {
            var D = GameState.D;
            bool dress = Today && D.hour >= SetUp;
            if (dress != dressed || force)
            {
                dressed = dress;
                foreach (var d in dressing) if (d != null) d.SetActive(dress);
            }
            bool gather = On && !GameState.Flag("lantern_released") || (Today && GameState.Flag("lantern_released") && D.hour < 22.5f);
            if (gather != gathered || force)
            {
                gathered = gather;
                for (int i = 0; i < Crowd.Length; i++)
                {
                    // Tern comes in for Lantern Night once he knows the place
                    if (Crowd[i] == "tern" && !GameState.Flag("met_tern")) continue;
                    if (gather) Schedules.SetOverride(Crowd[i], "festival_" + i);
                    else Schedules.ClearOverride(Crowd[i]);
                }
                if (gather) GameState.SetFlag("festival_seen");
            }
            // nine o'clock: the release, when Pip's on the pier with everyone
            if (On && D.hour >= Release && !GameState.Flag("lantern_released"))
                Scenes.Queue("lantern_release", "walter", NearPier, wanted: () => On && !GameState.Flag("lantern_released"));
        }

        bool NearPier()
        {
            var p = PlayerController.I;
            var b = BoatController.I;
            if (p == null || (b != null && b.Aboard)) return false;
            var at = launch != null ? launch.position : new Vector3(0f, 1.8f, 35f);
            return Vector3.Distance(p.transform.position, at) < 26f;
        }

        void UpdateLights()
        {
            float glow = DayCycle.I != null ? DayCycle.I.NightGlow : 1f;
            foreach (var l in stringLights)
                if (l != null) l.intensity = dressed ? 1.6f * Mathf.Max(0.15f, glow) * (0.92f + 0.08f * Mathf.PerlinNoise(Time.time * 2f, l.GetInstanceID())) : 0f;
        }

        void OnNode(string node)
        {
            // a festival chat counts for friendship once per Lantern Night
            if (!node.StartsWith("lantern_") || !On) return;
            if (greetedDay != GameState.D.day) { greetedDay = GameState.D.day; greeted.Clear(); }
            string who = node.Substring(8);
            if (System.Array.IndexOf(Crowd, who) < 0 || greeted.Contains(who)) return;
            greeted.Add(who);
            Friends.Add(who, Friends.Festival);
        }

        /// <summary>!event lantern_release — the lanterns go out on the tide.</summary>
        void ReleaseLanterns()
        {
            GameState.SetFlag("lantern_released");
            GameState.SetFlag("lantern_night_done");
            foreach (var f in floating) if (f != null) Destroy(f);
            floating.Clear();
            var at = launch != null ? launch.position : new Vector3(0f, 1.8f, 35f);
            at.y = 0f;
            AudioDirector.Play("lantern_whoosh", at, 0.8f);
            int n = Crowd.Length + 4;
            for (int i = 0; i < n; i++)
            {
                var p = at + new Vector3(Random.Range(-4f, 4f), 0f, Random.Range(1f, 4f));
                var go = ModelBank.I != null ? ModelBank.I.Spawn("town/floating_lantern", p, Quaternion.Euler(0f, Random.Range(0f, 360f), 0f)) : new GameObject("Lantern");
                var drift = go.AddComponent<DriftingLantern>();
                drift.velocity = new Vector3(Random.Range(-0.35f, 0.35f), 0f, Random.Range(0.7f, 1.2f));
                drift.delay = i * 0.6f;
                var sock = go.GetComponent<ClayModel>()?.Socket("light");
                var l = new GameObject("Glow").AddComponent<Light>();
                l.transform.SetParent(sock != null ? sock : go.transform, false);
                if (sock == null) l.transform.localPosition = Vector3.up * 0.4f;
                l.type = LightType.Point;
                l.color = new Color(1f, 0.66f, 0.38f);
                l.range = 4.5f;
                l.intensity = 2.2f;
                l.shadows = LightShadows.None;
                floating.Add(go);
            }
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Register()
        {
            GameFlow.On("lantern_release", (a, done) => { I?.ReleaseLanterns(); done(); });
            GameFlow.On("festival", (a, done) => { ScheduleFirst(); done(); });
        }
    }

    /// <summary>A paper lantern on a float, riding the tide out of the harbour and fading into the night.</summary>
    public class DriftingLantern : MonoBehaviour
    {
        public Vector3 velocity;
        public float delay;
        float age;

        void Update()
        {
            age += Time.deltaTime;
            if (age < delay) return;
            var p = transform.position + velocity * Time.deltaTime;
            if (SeaState.I != null) p.y = SeaState.I.HeightAt(p.x, p.z) * 0.8f;
            transform.position = p;
            if (age > 240f) Destroy(gameObject);
        }
    }
}
