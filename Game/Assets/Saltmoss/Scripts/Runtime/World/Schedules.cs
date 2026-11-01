using System.Collections.Generic;
using UnityEngine;
using UnityEngine.AI;

namespace Saltmoss
{
    /// <summary>
    /// Neighbours: the townsfolk keep a day. Each has a timetable of places (work, an evening spot, home); they walk
    /// between them on a navmesh built from the town's colliders when the game starts, go indoors at night and come
    /// out in the morning. Festivals, the fish fry, crewing the Sally Mae and Tern's days at sea override the
    /// timetable. Spots come from the layout's anchors (spot_* objects made by WorldBuilder).
    /// </summary>
    public class Schedules : MonoBehaviour
    {
        public static Schedules I { get; private set; }

        public struct Stop
        {
            public float from;
            public string spot;
            public bool home;      // indoors: hidden, not talkable
            public Stop(float from, string spot, bool home = false) { this.from = from; this.spot = spot; this.home = home; }
        }

        /// <summary>Where everyone is through the day (hours 0–24). Home stops hide them.</summary>
        public static readonly Dictionary<string, Stop[]> Table = new Dictionary<string, Stop[]>
        {
            ["walter"] = new[] { new Stop(0, "home_walter", true), new Stop(6, "walter_post"), new Stop(17, "walter_evening"), new Stop(21, "home_walter", true) },
            ["nell"] = new[] { new Stop(0, "home_nell", true), new Stop(6, "nell_post"), new Stop(19, "nell_evening"), new Stop(21, "home_nell", true) },
            ["marge"] = new[] { new Stop(0, "home_marge", true), new Stop(8, "marge_post"), new Stop(17, "marge_evening"), new Stop(20, "home_marge", true) },
            ["inkwell"] = new[] { new Stop(0, "home_inkwell", true), new Stop(8, "inkwell_post"), new Stop(19, "inkwell_evening"), new Stop(22, "home_inkwell", true) },
            ["shelby"] = new[] { new Stop(0, "shelby_post", true), new Stop(7, "shelby_post"), new Stop(12, "shelby_roam"), new Stop(17, "shelby_post"), new Stop(19, "shelby_post", true) },
            ["tern"] = new[] { new Stop(0, "home_tern", true), new Stop(6.5f, "home_tern", true), new Stop(16, "tern_post"), new Stop(21, "home_tern", true) },
        };

        /// <summary>A temporary place for someone (festival, fish fry), or hidden (crewing, at sea).</summary>
        public class Override { public string spot; public bool hidden; }

        static readonly Dictionary<string, Override> overrides = new Dictionary<string, Override>();
        public static readonly Dictionary<string, Transform> Spots = new Dictionary<string, Transform>();

        class Walker
        {
            public Npc npc;
            public NavMeshAgent agent;
            public string spot;
            public bool hidden, arrived;
            public int roam;
        }

        readonly Dictionary<string, Walker> walkers = new Dictionary<string, Walker>();
        NavMeshData navData;
        NavMeshDataInstance navInstance;
        AsyncOperation building;
        bool navReady;
        float tick;

        void Awake()
        {
            I = this;
            Spots.Clear();
            foreach (var t in FindObjectsByType<Transform>(FindObjectsSortMode.None))
                if (t.name.StartsWith("spot_")) Spots[t.name.Substring(5)] = t;
            foreach (var t in FindObjectsByType<Transform>(FindObjectsSortMode.None))
                if (t.name.StartsWith("anchor_")) { var k = t.name.Substring(7); if (!Spots.ContainsKey(k)) Spots[k] = t; }
        }

        void Start()
        {
            foreach (var npc in FindObjectsByType<Npc>(FindObjectsSortMode.None))
                if (Table.ContainsKey(npc.id)) walkers[npc.id] = new Walker { npc = npc };
            BuildNavMesh();
        }

        void OnDestroy() { if (navInstance.valid) navInstance.Remove(); }

        // ------------------------------------------------------------------ navmesh

        /// <summary>The town's walkable surfaces (terrain, boardwalks, pier) baked from the World colliders, async.</summary>
        void BuildNavMesh()
        {
            var settings = NavMesh.GetSettingsByID(0);
            settings.agentRadius = 0.28f;
            settings.agentHeight = 1.2f;
            settings.agentClimb = 0.42f;
            settings.agentSlope = 42f;
            settings.overrideVoxelSize = true;
            settings.voxelSize = 0.11f;
            var bounds = new Bounds(new Vector3(0f, 6f, -5f), new Vector3(150f, 40f, 110f));
            var sources = new List<NavMeshBuildSource>();
            NavMeshBuilder.CollectSources(bounds, 1 << 10, NavMeshCollectGeometry.PhysicsColliders, 0, new List<NavMeshBuildMarkup>(), sources);
            navData = new NavMeshData();
            navInstance = NavMesh.AddNavMeshData(navData);
            building = NavMeshBuilder.UpdateNavMeshDataAsync(navData, settings, sources, bounds);
        }

        void OnNavReady()
        {
            navReady = true;
            foreach (var w in walkers.Values)
            {
                var a = w.npc.gameObject.AddComponent<NavMeshAgent>();
                a.agentTypeID = 0;
                a.radius = 0.28f;
                a.height = 1.1f;
                a.speed = w.npc.id == "shelby" ? 1.5f : w.npc.id == "inkwell" ? 0.9f : 1.15f;
                a.angularSpeed = 360f;
                a.acceleration = 6f;
                a.stoppingDistance = 0.15f;
                a.autoBraking = true;
                a.obstacleAvoidanceType = ObstacleAvoidanceType.LowQualityObstacleAvoidance;
                a.updateRotation = true;
                if (NavMesh.SamplePosition(w.npc.transform.position, out var hit, 2f, NavMesh.AllAreas)) a.Warp(hit.position);
                w.agent = a;
            }
            Debug.Log("[Schedules] navmesh ready");
        }

        // ------------------------------------------------------------------ queries

        public static void SetOverride(string id, string spot, bool hidden = false) { overrides[id] = new Override { spot = spot, hidden = hidden }; }
        public static void ClearOverride(string id) => overrides.Remove(id);
        public static void ClearOverrides(System.Func<string, bool> which = null)
        {
            var keys = new List<string>(overrides.Keys);
            foreach (var k in keys) if (which == null || which(k)) overrides.Remove(k);
        }

        /// <summary>The stop this person should be at right now (timetable, then any override).</summary>
        public static Stop Current(string id, float hour)
        {
            if (overrides.TryGetValue(id, out var o)) return new Stop(hour, o.spot, o.hidden);
            if (!Table.TryGetValue(id, out var stops)) return new Stop(0, id + "_post");
            var cur = stops[0];
            foreach (var s in stops) if (hour >= s.from) cur = s;
            // Tern only comes ashore in crab season (or once he's decided to stay)
            if (id == "tern" && !(GameState.D.season.active || GameState.Flag("tern_story3"))) return new Stop(hour, "home_tern", true);
            // still out on the Belle (late back, or dead in the water in the Big Blow)
            if (id == "tern" && Rival.TernAtSea) return new Stop(hour, "home_tern", true);
            return cur;
        }

        /// <summary>At their workplace (and arrived) — for lines that only make sense there.</summary>
        public static bool AtPost(string id)
        {
            if (I == null || !I.walkers.TryGetValue(id, out var w)) return true;
            return w.spot == id + "_post" && w.arrived && !w.hidden;
        }

        public static bool Visible(string id) => I == null || !I.walkers.TryGetValue(id, out var w) || !w.hidden;

        public static Vector3? Where(string id) => I != null && I.walkers.TryGetValue(id, out var w) && !w.hidden ? w.npc.transform.position : (Vector3?)null;

        /// <summary>Put everyone where the clock says, instantly (after sleep, loading, cut-scenes).</summary>
        public static void SnapAll()
        {
            if (I == null) return;
            foreach (var w in I.walkers.Values) I.Apply(w, true);
        }

        // ------------------------------------------------------------------ update

        void Update()
        {
            if (!navReady && building != null && building.isDone) OnNavReady();
            tick -= Time.deltaTime;
            if (tick > 0f) return;
            tick = 0.5f;
            foreach (var w in walkers.Values) Apply(w, false);
        }

        void Apply(Walker w, bool snap)
        {
            var stop = Current(w.npc.id, GameState.D.hour);
            string spot = stop.spot == "shelby_roam" ? RoamSpot(w) : stop.spot;
            if (!Spots.TryGetValue(spot, out var target) || target == null)
            {
                // unknown spot: stay put (but still honour hiding)
                SetHidden(w, stop.home);
                return;
            }
            bool talking = DialogueRunner.Active && DialogueRunner.Actor(w.npc.id) != null && w.npc.Talking;
            if (talking) return;
            bool changed = spot != w.spot;
            if (changed) { w.spot = spot; w.arrived = false; }
            var agent = w.agent;
            if (snap || agent == null || !agent.isOnNavMesh)
            {
                // no navmesh yet (or a snap): appear in place
                if (snap || changed) Place(w, target);
                w.arrived = true;
                SetHidden(w, stop.home);
                return;
            }
            if (w.hidden && !stop.home)
            {
                // leaving home in the morning: appear at the door, then walk
                SetHidden(w, false);
            }
            if (changed)
            {
                agent.isStopped = false;
                agent.SetDestination(target.position);
                w.npc.walking = true;
            }
            if (!w.arrived && !agent.pathPending && agent.remainingDistance <= agent.stoppingDistance + 0.05f)
            {
                // the end of a partial path (a spot indoors, or across water): finish the trip stop-motion style
                var flat = target.position - w.npc.transform.position;
                flat.y = 0f;
                if (flat.magnitude > 1.2f) Place(w, target);
                w.arrived = true;
                w.npc.walking = false;
                w.npc.SetHome(target.position, target.eulerAngles.y);
                SetHidden(w, stop.home);
                if (stop.home) AudioDirector.Play("door_close", target.position, 0.5f);
            }
            // a path that can't be walked (or stuck): just pop there, stop-motion style
            if (!w.arrived && changed && agent.pathStatus == NavMeshPathStatus.PathInvalid) { Place(w, target); w.arrived = true; SetHidden(w, stop.home); }
        }

        string RoamSpot(Walker w)
        {
            // Shelby's afternoon: wander between a few favourite spots, changing every half hour
            int slot = Mathf.FloorToInt(GameState.D.hour * 2f);
            string[] roam = { "shelby_roam_1", "shelby_roam_2", "shelby_roam_3" };
            for (int i = 0; i < roam.Length; i++)
            {
                string s = roam[(slot + i) % roam.Length];
                if (Spots.ContainsKey(s)) return s;
            }
            return "shelby_post";
        }

        void Place(Walker w, Transform target)
        {
            if (w.agent != null && w.agent.isOnNavMesh) w.agent.Warp(target.position);
            else w.npc.transform.position = target.position;
            w.npc.transform.rotation = Quaternion.Euler(0f, target.eulerAngles.y, 0f);
            w.npc.SetHome(target.position, target.eulerAngles.y);
            w.npc.walking = false;
            w.npc.GetComponentInChildren<ClayPuppet>()?.Snap();
        }

        void SetHidden(Walker w, bool hide)
        {
            if (w.hidden == hide) return;
            w.hidden = hide;
            if (w.npc.visual != null) w.npc.visual.gameObject.SetActive(!hide);
            foreach (var c in w.npc.GetComponents<Collider>()) c.enabled = !hide;
            w.npc.hiddenAway = hide;
        }
    }
}
