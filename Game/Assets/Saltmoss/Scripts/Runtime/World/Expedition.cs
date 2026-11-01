using System.Collections.Generic;
using UnityEngine;

namespace Saltmoss
{
    /// <summary>
    /// Beyond the Fog: Gran's chart opens lanes through the fog bank, one at a time, each marked by a row of lit
    /// channel buoys, to three places — Skerry Point (Gus and his lighthouse), the Kelp Cathedral (Old Mother Eider's
    /// houseboat in a ring of sea arches) and the Ice Shelf (Gran's hut, the cold, and the Queen of the Grey Sea, who
    /// rises in storms looking for her crown). The Sally Mae can tie up at each place's jetty and Pip can walk ashore.
    /// </summary>
    public class Expedition : MonoBehaviour
    {
        public static Expedition I { get; private set; }

        public class PlaceDef
        {
            public string id, name, voice;
            public Vector3 centre;
            public int lane;
            public Zone zone;
            public string keeper;          // who lives there (gus, eider)
            public GameObject model;
            public Transform berth, board, post, land, door, hut, queen, arch;
            public List<GameObject> buoys = new List<GameObject>();
            public List<Light> lamps = new List<Light>();
            public bool built;
        }

        public static readonly PlaceDef[] Places =
        {
            new PlaceDef { id = "skerry", name = "Skerry Point", centre = new Vector3(-760f, 0f, 1040f), lane = 1, zone = Zone.Skerry, keeper = "gus" },
            new PlaceDef { id = "cathedral", name = "the Kelp Cathedral", centre = new Vector3(60f, 0f, 1420f), lane = 2, zone = Zone.Cathedral, keeper = "eider" },
            new PlaceDef { id = "ice", name = "the Ice Shelf", centre = new Vector3(820f, 0f, 1260f), lane = 3, zone = Zone.Ice },
        };

        const float LaneRadius = 55f, PlaceRadius = 190f, ZoneRadius = 320f;

        static bool F(string f) => GameState.Flag(f);
        static int Lanes => GameState.D.fog;

        GameObject queenGo;
        readonly Dictionary<Transform, Quaternion> armRest = new Dictionary<Transform, Quaternion>();
        ClayModel queenModel;
        int queenTriedDay = -1;
        bool queenUp, radioLane;
        float warmthToast;
        PlaceDef here;

        void Awake()
        {
            I = this;
            BoatController.ExtraWorld = InWorld;
            BoatController.ExtraWayBack = WayBack;
            BoatController.ExtraZone = ZoneAt;
        }

        void OnDestroy()
        {
            if (BoatController.ExtraWorld == (System.Func<Vector3, float, bool>)InWorld) BoatController.ExtraWorld = null;
        }

        void OnEnable() { GameFlow.DayStarted += Morning; GameFlow.HourChanged += OnHour; }
        void OnDisable() { GameFlow.DayStarted -= Morning; GameFlow.HourChanged -= OnHour; }

        void Start() => Resync();

        // ------------------------------------------------------------------ geometry

        static Vector3 Mouth
        {
            get
            {
                var b = BoatController.I;
                return b != null ? new Vector3(b.harbourMouth.x, 0f, b.harbourMouth.y) : new Vector3(0f, 0f, 75f);
            }
        }

        /// <summary>Where a lane leaves the clear water inside the fog ring.</summary>
        static Vector3 LaneStart(PlaceDef p)
        {
            var b = BoatController.I;
            float r = b != null ? b.worldRadius : 780f;
            var dir = (p.centre - Mouth);
            dir.y = 0f;
            return Mouth + dir.normalized * (r - 60f);
        }

        static Vector3 Closest(Vector3 a, Vector3 b, Vector3 p)
        {
            var ab = b - a;
            float t = Mathf.Clamp01(Vector3.Dot(p - a, ab) / Mathf.Max(1e-3f, ab.sqrMagnitude));
            return a + ab * t;
        }

        static bool Open(PlaceDef p) => Lanes >= p.lane;

        bool InWorld(Vector3 p, float margin)
        {
            p.y = 0f;
            foreach (var pl in Places)
            {
                if (!Open(pl)) continue;
                if (Vector3.Distance(p, pl.centre) < PlaceRadius - margin) return true;
                if (Vector3.Distance(p, Closest(LaneStart(pl), pl.centre, p)) < LaneRadius - margin) return true;
            }
            return false;
        }

        Vector3? WayBack(Vector3 p)
        {
            p.y = 0f;
            Vector3? best = null;
            float bd = float.MaxValue;
            foreach (var pl in Places)
            {
                if (!Open(pl)) continue;
                var c = Closest(LaneStart(pl), pl.centre, p);
                float d = (c - p).sqrMagnitude;
                if (d < bd) { bd = d; best = c; }
            }
            return best;
        }

        static Zone? ZoneAt(Vector3 p)
        {
            p.y = 0f;
            foreach (var pl in Places)
                if (Vector3.Distance(p, pl.centre) < ZoneRadius) return pl.zone;
            return null;
        }

        public static PlaceDef Near(Vector3 p, float within = PlaceRadius)
        {
            p.y = 0f;
            foreach (var pl in Places) if (Open(pl) && Vector3.Distance(p, pl.centre) < within) return pl;
            return null;
        }

        // ------------------------------------------------------------------ building the places

        public void Resync()
        {
            foreach (var p in Places)
            {
                bool open = Open(p);
                if (open && !p.built) Build(p);
                if (p.model != null) p.model.SetActive(open);
                foreach (var b in p.buoys) if (b != null) b.SetActive(open);
            }
        }

        void Build(PlaceDef p)
        {
            p.built = true;
            if (ModelBank.I == null) return;
            var root = ModelBank.I.Spawn("places/" + p.id, p.centre, Quaternion.identity);
            root.name = "Place_" + p.id;
            p.model = root;
            var cm = root.GetComponent<ClayModel>();
            // walkable rock, jetty and ice
            foreach (var t in root.GetComponentsInChildren<Transform>(true)) t.gameObject.layer = 10;
            foreach (var mf in root.GetComponentsInChildren<MeshFilter>(true))
            {
                var mr = mf.GetComponent<MeshRenderer>();
                if (mr == null || mf.sharedMesh == null) continue;
                // solid clay only: no glowing glass, steam, foam or nets (same rule as the importer's colliders)
                if (mr.sharedMaterial != null && mr.sharedMaterial.name != "Clay" && !mr.sharedMaterial.name.StartsWith("Clay ")) continue;
                mf.gameObject.AddComponent<MeshCollider>().sharedMesh = mf.sharedMesh;
            }
            Transform S(string n) => cm != null ? cm.Socket(n) : null;
            p.berth = S("berth"); p.board = S("board_point"); p.post = S("post"); p.land = S("land");
            p.door = S("door"); p.hut = S("hut"); p.queen = S("queen"); p.arch = S("arch_dredge");
            // the boarding step on the jetty
            if (p.board != null)
            {
                var bp = new GameObject("BoardPoint_" + p.id);
                bp.transform.position = p.board.position;
                bp.AddComponent<BoardBoat>().radius = 2.6f;
            }
            if (p.keeper != null && p.post != null) SpawnNpc(p.keeper, p.post.position, p.post.eulerAngles.y);
            // lamps in the windows and over the doors, and Gus's light at the top of the tower
            if (cm != null)
                foreach (var sock in cm.sockets)
                {
                    if (sock == null) continue;
                    bool lamp = sock.name == "lamp";
                    if (!lamp && !sock.name.StartsWith("light_") && !sock.name.StartsWith("win_")) continue;
                    var l = new GameObject("Lamp").AddComponent<Light>();
                    l.transform.SetParent(sock, false);
                    l.type = LightType.Point;
                    l.color = lamp ? new Color(1f, 0.9f, 0.7f) : new Color(1f, 0.74f, 0.45f);
                    l.range = lamp ? 60f : sock.name.StartsWith("win_") ? 5f : 7f;
                    l.intensity = 0f;
                    l.shadows = LightShadows.None;
                    p.lamps.Add(l);
                }
            if (p.hut != null)
            {
                var hut = p.hut.gameObject.AddComponent<SimpleInteractNode>();
                hut.prompt = "Gran's hut";
                hut.node = "ice_hut";
                hut.radius = 2.2f;
            }
            if (p.door != null && p.id == "skerry")
            {
                var d = p.door.gameObject.AddComponent<SimpleInteractNode>();
                d.prompt = "Knock at the keeper's cottage";
                d.node = "gus_hub";
                d.partner = "gus";
                d.radius = 1.8f;
            }
            // the lit buoys that mark the lane
            var a = LaneStart(p);
            float len = Vector3.Distance(a, p.centre) - PlaceRadius * 0.6f;
            var dir = (p.centre - a).normalized;
            var side = Vector3.Cross(Vector3.up, dir);
            for (float s = 0f; s < len; s += 70f)
                for (int k = -1; k <= 1; k += 2)
                {
                    var at = a + dir * s + side * k * (LaneRadius - 12f);
                    var buoy = ModelBank.I.Spawn("town/channel_marker", at, Quaternion.Euler(0f, s * 7f, 0f));
                    var l = new GameObject("BuoyLight").AddComponent<Light>();
                    l.transform.SetParent(buoy.transform, false);
                    l.transform.localPosition = Vector3.up * 2.4f;
                    l.type = LightType.Point;
                    l.color = k < 0 ? new Color(1f, 0.35f, 0.25f) : new Color(0.4f, 1f, 0.5f);
                    l.range = 9f;
                    l.intensity = 1.6f;
                    l.shadows = LightShadows.None;
                    p.buoys.Add(buoy);
                }
            if (p.id == "ice" && p.queen != null) BuildQueen(p);
            if (p.id == "cathedral" && p.arch != null) AddSites(p);
            if (p.id == "skerry") AddSites(p);
        }

        /// <summary>The story finds on the seabed: the Marigold's log off Skerry, the crown and Eider's locket in the lagoon.</summary>
        void AddSites(PlaceDef p)
        {
            var dredge = Dredge.I;
            if (dredge == null) return;
            if (p.id == "skerry")
                // the Marigold's wreck lies off the island's south-west shoulder (places_skerry.py)
                dredge.sites.Add(new Dredge.Site { pos = p.centre + new Vector3(-30f, 0f, -36f), item = "marigold_log", depth = 38f, active = () => F("met_gus") && !Has("marigold_log") && !F("gus_marigold_done") });
            else
            {
                dredge.sites.Add(new Dredge.Site { pos = p.arch.position, item = "sunken_crown", depth = 55f, active = () => F("crown_known") && !Has("sunken_crown") && !F("queen_done") });
                dredge.sites.Add(new Dredge.Site { pos = p.centre + new Vector3(48f, 0f, -36f), item = "eider_locket", depth = 24f, active = () => F("met_eider") && !Has("eider_locket") && !F("eider_locket_done") });
            }
        }

        static bool Has(string id) => ItemPicker.CarriedCount(id) > 0;

        GameObject SpawnNpc(string id, Vector3 pos, float yaw)
        {
            var member = Cast.Get(id);
            var root = new GameObject(member.name);
            root.transform.SetPositionAndRotation(pos, Quaternion.Euler(0f, yaw, 0f));
            root.layer = 15;
            var vis = new GameObject("Visual");
            vis.transform.SetParent(root.transform, false);
            vis.AddComponent<ClayPuppet>();
            var model = ModelBank.I.Spawn(member.model, pos, root.transform.rotation, vis.transform);
            var cm = model.GetComponent<ClayModel>();
            var anim = model.AddComponent<CritterAnimator>();
            anim.model = cm;
            anim.personality = member.personality;
            anim.Bind();
            var face = model.AddComponent<FaceRig>();
            face.model = cm;
            face.Bind();
            root.SetActive(false);
            var npc = root.AddComponent<Npc>();
            npc.id = id;
            npc.anim = anim;
            npc.face = face;
            npc.visual = vis.transform;
            npc.radius = 2.2f;
            var col = root.AddComponent<CapsuleCollider>();
            float h = cm != null ? Mathf.Max(0.6f, cm.VisualBounds().size.y) : 1.2f;
            col.height = h;
            col.radius = 0.32f;
            col.center = new Vector3(0f, h * 0.5f, 0f);
            root.SetActive(true);
            return root;
        }

        // ------------------------------------------------------------------ the day

        void Morning()
        {
            radioLane = false;
            // the Queen's weather: once Pip has the crown and has seen the Ice, a storm gathers over the shelf each evening
            if (QueenReady) GameFlow.ForceFront(16.5f, (int)Weather.Storm);
            Resync();
        }

        static bool QueenReady => Lanes >= 3 && F("visited_ice") && !F("queen_done") && Has("sunken_crown");

        void OnHour(float hour)
        {
            var boat = BoatController.I;
            if (boat == null || !boat.Aboard) return;
            if (QueenReady && hour >= 12f && !F("radio_queen_" + GameState.D.day)) { GameState.SetFlag("radio_queen_" + GameState.D.day); Radio.Play("radio_queen"); }
        }

        void Update()
        {
            var boat = BoatController.I;
            var pl = PlayerController.I;
            if (boat == null || pl == null) return;
            var pos = boat.Aboard ? boat.transform.position : pl.transform.position;
            // a lane opened while ashore: Walter tells Pip on the radio next time aboard
            if (pendingLaneRadio && boat.Aboard && !Radio.Busy) { pendingLaneRadio = false; Radio.Play("radio_fog_lane"); }
            var place = Near(pos);
            if (place != here)
            {
                here = place;
                if (place != null) Arrive(place);
                else if (boat.Aboard && !boat.AtHomeBerth) boat.UseHomeBerth();
            }
            if (here != null && boat.Aboard && here.berth != null && (boat.berthPos - here.berth.position).sqrMagnitude > 1f)
            {
                var bp = here.berth.position;
                bp.y = 0f;
                boat.UseBerth(bp, here.berth.eulerAngles.y, here.board != null ? here.board.position : bp, here.board != null ? here.board.eulerAngles.y : 0f, here.name);
            }
            Cold(boat, pl);
            Queen(boat);
            if (ClayClock.SteppedThisFrame)
            {
                float glow = DayCycle.I != null ? DayCycle.I.NightGlow : 0f;
                foreach (var p in Places)
                    foreach (var l in p.lamps)
                        if (l != null) l.intensity = (l.range > 30f ? 6f : 1.8f) * glow;
            }
        }

        bool pendingLaneRadio;

        void Arrive(PlaceDef p)
        {
            string flag = "visited_" + p.id;
            HUD.I?.Banner(p.name.StartsWith("the ") ? p.name.Substring(4).ToUpperInvariant() : p.name.ToUpperInvariant(), p.id == "skerry" ? "Gus's lighthouse" : p.id == "cathedral" ? "Old Mother Eider's lagoon" : "the far north");
            if (!F(flag))
            {
                GameState.SetFlag(flag);
                if (!GameState.D.visited.Contains(p.id)) GameState.D.visited.Add(p.id);
                AudioDirector.I?.Jingle("jingle_discovery");
                if (p.id == "ice") Scenes.Queue("ice_arrive", null, null);
                GameState.Notify();
            }
        }

        // ------------------------------------------------------------------ the cold

        void Cold(BoatController boat, PlayerController pl)
        {
            var D = GameState.D;
            var at = boat.Aboard ? boat.transform.position : pl.transform.position;
            bool ice = ZoneAt(at) == Zone.Ice;
            if (DialogueRunner.Active || !GameFlow.ClockRunning) return;
            if (!ice) { D.warmth = Mathf.MoveTowards(D.warmth, 1f, Time.deltaTime / 40f); return; }
            bool harsh = D.weather >= (int)Weather.Squalls || (DayCycle.I != null && DayCycle.I.IsNight);
            D.warmth = Mathf.MoveTowards(D.warmth, 0f, Time.deltaTime / (harsh ? 150f : 220f));
            warmthToast -= Time.deltaTime;
            if (D.warmth < 0.35f && Has("chowder_flask"))
            {
                // a flask of Nell's chowder: warm right through
                var lists = new[] { D.pocket, D.stock, D.hold };
                foreach (var l in lists) if (GameState.Count(l, "chowder_flask") > 0) { GameState.Remove(l, "chowder_flask", 1); break; }
                D.warmth = 1f;
                AudioDirector.UI("chowder_slurp", 0.8f);
                GameState.Say("Pip drinks a flask of Nell's chowder. Toasty!");
                return;
            }
            if (D.warmth < 0.5f && warmthToast <= 0f)
            {
                warmthToast = 45f;
                AudioDirector.UI("shiver", 0.7f);
                GameState.Say(D.warmth < 0.2f ? "Pip's frozen to the bone! Head south out of the ice, quick!" : "Brr! Pip's getting cold. A flask of Nell's chowder would help.");
            }
            if (D.warmth <= 0f)
            {
                // too cold to carry on: Pip turns for home and wakes up in bed
                D.warmth = 0.7f;
                GameState.Say("Too cold! Pip turns the Sally Mae for home…");
                GameFlow.Sleep(null);
            }
        }

        // ------------------------------------------------------------------ the Queen

        void BuildQueen(PlaceDef p)
        {
            queenGo = ModelBank.I.Spawn("chars/queen", p.queen.position + Vector3.down * 16f, p.queen.rotation);
            queenModel = queenGo.GetComponent<ClayModel>();
            queenModel?.Show("crown", F("queen_done"));
            queenGo.SetActive(false);
        }

        void Queen(BoatController boat)
        {
            if (queenGo == null) return;
            if (queenUp)
            {
                // the arms move like weather
                if (queenModel != null && ClayClock.SteppedThisFrame)
                    for (int i = 0; i < 8; i++)
                        for (int j = 0; j < 6; j++)
                        {
                            var bone = queenModel.Bone($"arm_{i}_{j}");
                            if (bone == null) continue;
                            float w = Mathf.Sin(Time.time * 0.6f + i * 0.9f + j * 0.55f) * (6f + j * 3f);
                            if (!armRest.TryGetValue(bone, out var rest)) armRest[bone] = rest = bone.localRotation;
                            bone.localRotation = rest * Quaternion.Euler(w, w * 0.4f, 0f);
                        }
                return;
            }
            var D = GameState.D;
            if (!boat.Aboard || F("queen_done") || D.weather < (int)Weather.Storm || queenTriedDay == D.day || !F("crown_known")) return;
            var spot = Places[2].queen;
            if (spot == null || Vector3.Distance(boat.transform.position, spot.position) > 90f || !Scenes.Quiet) return;
            queenTriedDay = D.day;
            StartCoroutine(Rise(boat, spot));
        }

        System.Collections.IEnumerator Rise(BoatController boat, Transform spot)
        {
            queenUp = true;
            boat.Busy = true;
            GameFlow.MusicOverride = "queen";
            AudioDirector.Play("queen_rumble", spot.position, 1f, 0f);
            queenGo.SetActive(true);
            var face = boat.transform.position - spot.position;
            face.y = 0f;
            queenGo.transform.rotation = Quaternion.LookRotation(face.sqrMagnitude > 1f ? face.normalized : Vector3.forward);
            var down = spot.position + Vector3.down * 16f;
            var up = spot.position + Vector3.down * 0.2f;      // her origin is at sea level: arms afloat, mantle up
            for (float t = 0f; t < 1f; t += Time.deltaTime / 6f)
            {
                queenGo.transform.position = Vector3.Lerp(down, up, Mathf.SmoothStep(0f, 1f, t));
                if (ClayClock.SteppedThisFrame) SeaState.AddFoam(spot.position, 22f, 1f);
                yield return null;
            }
            AudioDirector.Play("tentacle_splash", spot.position, 1f);
            DialogueRunner.Register("queen", queenGo.transform, null, null);
            bool done = false;
            DialogueRunner.Play("queen_rise", "queen", () => DialogueRunner.Play("queen_offer", "queen", () => done = true));
            while (!done) yield return null;
            yield return new WaitForSeconds(F("queen_done") ? 3f : 0.5f);
            for (float t = 0f; t < 1f; t += Time.deltaTime / 7f)
            {
                queenGo.transform.position = Vector3.Lerp(up, down, Mathf.SmoothStep(0f, 1f, t));
                yield return null;
            }
            queenGo.SetActive(false);
            queenUp = false;
            GameFlow.MusicOverride = null;
            boat.Busy = false;
        }

        void GiveCrown()
        {
            var D = GameState.D;
            GameState.SetFlag("queen_done");
            queenModel?.Show("crown", true);
            // the storm stops
            D.weather = (int)Weather.Clear;
            D.frontDay = -1;
            if (SeaState.I != null) SeaState.I.storm = 0.1f;
            var pearl = Catalog.Get("queens_pearl");
            if (pearl != null) GameState.Catch(pearl);
            Friends.Add("eider", 10);
            GameState.Notify();
        }

        // ------------------------------------------------------------------ dialogue hooks

        /// <summary>!event fog &lt;n&gt; — a lane opens.</summary>
        public static void OpenLane(int n)
        {
            var D = GameState.D;
            if (D.fog >= n) return;
            D.fog = n;
            GameState.SetFlag("fog" + n);
            var p = System.Array.Find(Places, x => x.lane == n);
            HUD.I?.Banner("A LANE THROUGH THE FOG", p != null ? "to " + p.name : "");
            AudioDirector.I?.Jingle("jingle_discovery");
            if (I != null) { I.Resync(); I.pendingLaneRadio = true; }
            GameState.Notify();
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Register()
        {
            GameFlow.On("chart", (a, done) =>
            {
                GameState.SetFlag("chart_found");
                AudioDirector.UI("chart_unroll", 0.8f);
                OpenLane(1);
                done();
            });
            GameFlow.On("fog", (a, done) =>
            {
                int n = a.Length > 1 && int.TryParse(a[1], out var v) ? v : GameState.D.fog + 1;
                OpenLane(n);
                done();
            });
            GameFlow.On("queen_give", (a, done) => { I?.GiveCrown(); done(); });
            GameFlow.On("grand_opening", (a, done) =>
            {
                GameState.SetFlag("grand_opening_done");
                HUD.I?.Banner("THE GRAND OPENING", "the Tidewrack Museum");
                AudioDirector.I?.Jingle("grand_opening");
                foreach (var who in Friends.Townsfolk) if (who != "gus" && who != "eider") Friends.Add(who, Friends.Festival);
                done();
            });
            // fast passage home along the lanes (offered at the far jetties)
            GameFlow.On("sail", (a, done) => { I?.SailHome(); done(); });
        }

        void SailHome()
        {
            var boat = BoatController.I;
            if (boat == null) return;
            boat.UseHomeBerth();
            GameState.D.hour = Mathf.Min(23.5f, GameState.D.hour + 1.5f);
            boat.ForceDock();
            var pl = PlayerController.I;
            pl?.Disembark(boat.boardPoint, boat.boardYaw);
            if (CameraRig.I != null && pl != null) { CameraRig.I.target = pl.transform; CameraRig.I.boatMode = false; CameraRig.I.distance = 7.5f; }
            if (GameFlow.I != null) GameFlow.I.place = GameFlow.Place.Town;
            Schedules.SnapAll();
        }
    }
}
