using System.Collections.Generic;
using UnityEngine;

namespace Saltmoss
{
    /// <summary>
    /// The Brinecliff Belle and Captain Tern (King Crab Season). On season days she leaves her berth west of the pier at
    /// half past six, works a string of pots on a ground out in the Kelp or the Deep, and is back by four; her route is
    /// a function of the clock, so she's always where the day says. On the first season's fifth day — the Big Blow —
    /// she stays out late, her engine dies in the Grey Deep at dusk, and she fires flares until Pip throws Tern a tow
    /// line and brings her home (or Walter does, in the night).
    /// </summary>
    public class Rival : MonoBehaviour
    {
        public static Rival I { get; private set; }

        const float Depart = 6.5f, OnGround = 7.5f, HeadHome = 15f, Home = 16f, EngineDies = 16.6f;
        const float LoopRadius = 36f, RopeLength = 13f;

        static SeasonData S => GameState.D.season;
        static bool F(string f) => GameState.Flag(f);

        /// <summary>Tern has a boat in Saltmoss right now (the season, its fish fry, or for good after his story).</summary>
        public static bool Present => S.number > 0 && (S.active || F("tern_story3") || GameState.D.day <= S.startDay + Season.Length);

        /// <summary>The Big Blow is under way: the call's gone out and nobody has brought her in yet.</summary>
        public static bool BlowOn => F("blow_call") && !F("blow_done") && !F("blow_rescued");

        /// <summary>Tern's aboard the Belle (at sea, or stranded): not on the pier.</summary>
        public static bool TernAtSea => I != null && I.belle != null && I.belle.activeSelf && I.mode != Mode.Moored;

        public static bool Towing => I != null && I.mode == Mode.Towed;

        /// <summary>Where the stranded Belle is (for the map and the task line), if she's waiting for a tow.</summary>
        public static Vector3? Stranded => I != null && I.mode == Mode.Stranded && I.belle != null ? I.belle.transform.position : (Vector3?)null;

        public Vector3 Position => belle != null ? belle.transform.position : Vector3.zero;
        public bool Visible => belle != null && belle.activeSelf;

        enum Mode { Moored, Route, Stranded, Towed, Homing }
        Mode mode = Mode.Moored;

        GameObject belle, tern;
        ClayPuppet puppet;
        Transform bow, stern, helm;
        Vector3 berth;
        float berthYaw;
        float heave, pitch, roll;
        AudioSource engine;
        readonly List<GameObject> rope = new List<GameObject>();
        Light flareLight;
        float flareTimer, barkSea, barkDock, foamTimer;
        bool callPending, homeCalled;
        List<Vector3> homePath;
        float homeT, homeLen;
        Vector3 lastPos;

        void Awake() { I = this; }

        void Start()
        {
            if (Schedules.Spots.TryGetValue("belle_berth", out var b) && b != null) { berth = b.position; berthYaw = b.eulerAngles.y; }
            else { berth = new Vector3(-4.8f, 0f, 24f); berthYaw = 0f; }
            berth.y = 0f;
            Build();
            Resync();
        }

        // ------------------------------------------------------------------ the boat

        void Build()
        {
            var root = new GameObject("Brinecliff Belle");
            root.transform.SetPositionAndRotation(berth, Quaternion.Euler(0f, berthYaw, 0f));
            var vis = new GameObject("Visual");
            vis.transform.SetParent(root.transform, false);
            puppet = vis.AddComponent<ClayPuppet>();
            var model = ModelBank.I != null ? ModelBank.I.Spawn("boat/brinecliff_belle", berth, root.transform.rotation, vis.transform) : null;
            if (model != null)
            {
                var cm = model.GetComponent<ClayModel>();
                bow = cm.Socket("bow");
                stern = cm.Socket("stern");
                helm = cm.Socket("helm");
                var plate = cm.Socket("name_plate");
                if (plate != null)
                {
                    var tgo = new GameObject("Name");
                    tgo.transform.SetParent(plate, false);
                    tgo.transform.localPosition = new Vector3(0f, 0f, 0.03f);
                    tgo.transform.localRotation = Quaternion.Euler(0f, 180f, 0f);
                    var t = tgo.AddComponent<TMPro.TextMeshPro>();
                    if (UIBank.I != null && UIBank.I.display != null) t.font = UIBank.I.display;
                    t.text = "BRINECLIFF BELLE";
                    t.rectTransform.sizeDelta = new Vector2(1.3f, 0.26f);
                    t.textWrappingMode = TMPro.TextWrappingModes.NoWrap;
                    t.enableAutoSizing = true;
                    t.fontSizeMin = 0.6f;
                    t.fontSizeMax = 3.2f;
                    t.alignment = TMPro.TextAlignmentOptions.Center;
                    t.color = new Color(0.96f, 0.86f, 0.55f);
                }
            }
            engine = root.AddComponent<AudioSource>();
            engine.loop = true;
            engine.spatialBlend = 1f;
            engine.minDistance = 5f;
            engine.maxDistance = 70f;
            engine.playOnAwake = false;
            var clip = AudioDirector.Bank != null ? AudioDirector.Bank.Get("engine_idle") : null;
            if (clip != null) { engine.clip = clip; engine.volume = 0f; engine.pitch = 0.9f; engine.Play(); }
            var fl = new GameObject("Flare");
            fl.transform.SetParent(root.transform, false);
            fl.transform.localPosition = new Vector3(0f, 9f, 0f);
            flareLight = fl.AddComponent<Light>();
            flareLight.type = LightType.Point;
            flareLight.color = new Color(1f, 0.25f, 0.15f);
            flareLight.range = 60f;
            flareLight.intensity = 0f;
            flareLight.shadows = LightShadows.None;
            belle = root;
            lastPos = root.transform.position;
        }

        void SetTern(bool aboard)
        {
            if (aboard == (tern != null) || belle == null) return;
            if (!aboard) { Destroy(tern); tern = null; return; }
            var member = Cast.Get("tern");
            var at = helm != null ? helm.position : belle.transform.position + Vector3.up;
            tern = ModelBank.I.Spawn(member.model, at, belle.transform.rotation, puppet.transform);
            if (tern == null) return;
            var cm = tern.GetComponent<ClayModel>();
            var anim = tern.AddComponent<CritterAnimator>();
            anim.model = cm;
            anim.personality = member.personality;
            anim.Bind();
            var face = tern.AddComponent<FaceRig>();
            face.model = cm;
            face.Bind();
        }

        // ------------------------------------------------------------------ where she is

        /// <summary>Put her where the clock says (after loading, sleeping or a new season).</summary>
        public void Resync()
        {
            if (belle == null) return;
            bool here = Present;
            belle.SetActive(here);
            ClearRope();
            if (!here) { mode = Mode.Moored; SetTern(false); return; }
            if (mode == Mode.Towed || mode == Mode.Homing) mode = Mode.Route;
            if (BoatController.I != null) BoatController.I.speedScale = 1f;
            SeaHazards.RogueRate = 1f;
            Place(true);
            QueueAftermath();
        }

        bool WorkingToday => S.active && Season.Day > 0 && GameState.D.day - S.startDay < Season.Length;
        bool BlowToday => S.blowDay && !F("blow_done") && !F("blow_rescued");

        /// <summary>Today's pot ground: somewhere new each day, out in the Grey Deep on the day of the Big Blow.</summary>
        Vector3 Ground()
        {
            var boat = BoatController.I;
            var mouth = boat != null ? boat.harbourMouth : new Vector2(0f, 75f);
            var r = new System.Random(S.number * 7919 + GameState.D.day * 104729);
            float ang = Mathf.Lerp(-65f, 65f, (float)r.NextDouble()) * Mathf.Deg2Rad;
            float dist = BlowToday ? Mathf.Lerp(470f, 560f, (float)r.NextDouble()) : Mathf.Lerp(220f, 400f, (float)r.NextDouble());
            return new Vector3(mouth.x + Mathf.Sin(ang) * dist, 0f, mouth.y + Mathf.Cos(ang) * dist);
        }

        /// <summary>Out of the basin west of the pier, round the pier head and through the harbour mouth.</summary>
        List<Vector3> HarbourWay()
        {
            var boat = BoatController.I;
            var m = boat != null ? new Vector3(boat.harbourMouth.x, 0f, boat.harbourMouth.y) : new Vector3(0f, 0f, 75f);
            return new List<Vector3> { berth, berth + new Vector3(-2.2f, 0f, 7f), new Vector3(berth.x - 2.4f, 0f, 41f), new Vector3(m.x - 3f, 0f, m.z - 20f), m + new Vector3(0f, 0f, 6f) };
        }

        Vector3 LoopPoint(Vector3 c, float hour, out Vector3 dir)
        {
            // a slow circuit round the string of pots, ~100 m an hour
            float a = (hour - OnGround) * (100f / LoopRadius);
            var p = c + new Vector3(Mathf.Sin(a), 0f, Mathf.Cos(a)) * LoopRadius;
            dir = new Vector3(Mathf.Cos(a), 0f, -Mathf.Sin(a));
            return p;
        }

        static Vector3 Along(List<Vector3> pts, float t01, out Vector3 dir)
        {
            float total = 0f;
            for (int i = 1; i < pts.Count; i++) total += Vector3.Distance(pts[i - 1], pts[i]);
            float want = Mathf.Clamp01(t01) * total;
            for (int i = 1; i < pts.Count; i++)
            {
                float seg = Vector3.Distance(pts[i - 1], pts[i]);
                if (want <= seg || i == pts.Count - 1)
                {
                    dir = (pts[i] - pts[i - 1]).normalized;
                    return Vector3.Lerp(pts[i - 1], pts[i], seg > 0f ? Mathf.Clamp01(want / seg) : 1f);
                }
                want -= seg;
            }
            dir = Vector3.forward;
            return pts[pts.Count - 1];
        }

        /// <summary>The scheduled pose for this hour.</summary>
        void Scheduled(float h, out Vector3 pos, out Vector3 dir, out Mode m)
        {
            dir = Quaternion.Euler(0f, berthYaw, 0f) * Vector3.forward;
            pos = berth;
            m = Mode.Moored;
            if (!WorkingToday) return;
            var c = Ground();
            bool blow = BlowToday;
            float back = blow ? EngineDies : HeadHome;
            if (h < Depart || (!blow && h >= Home)) return;
            m = Mode.Route;
            if (h < OnGround)
            {
                var way = HarbourWay();
                var start = LoopPoint(c, OnGround, out _);
                way.Add(Vector3.Lerp(way[way.Count - 1], start, 0.5f));
                way.Add(start);
                pos = Along(way, Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(Depart, OnGround, h)), out dir);
                return;
            }
            if (h < back) { pos = LoopPoint(c, h, out dir); return; }
            if (blow) { pos = LoopPoint(c, EngineDies, out dir); m = Mode.Stranded; return; }
            var home = HarbourWay();
            home.Reverse();
            home.Insert(0, LoopPoint(c, HeadHome, out _));
            home.Insert(1, Vector3.Lerp(home[0], home[1], 0.5f));
            pos = Along(home, Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(HeadHome, Home, h)), out dir);
            // tie up facing her berth's way
            if (h > Home - 0.05f) dir = Quaternion.Euler(0f, berthYaw, 0f) * Vector3.forward;
        }

        void Place(bool snap)
        {
            if (mode == Mode.Towed || mode == Mode.Homing) return;
            Scheduled(GameState.D.hour, out var pos, out var dir, out var m);
            if (m == Mode.Stranded && !BlowOn && !F("blow_call")) Call();
            mode = m;
            var t = belle.transform;
            dir.y = 0f;
            var rot = dir.sqrMagnitude > 0.001f ? Quaternion.LookRotation(dir) : t.rotation;
            if (snap) t.SetPositionAndRotation(pos, rot);
            else
            {
                t.position = pos;
                t.rotation = Quaternion.Slerp(t.rotation, rot, 1f - Mathf.Exp(-Time.deltaTime * 2.5f));
            }
            SetTern(mode != Mode.Moored);
        }

        // ------------------------------------------------------------------ update

        void Update()
        {
            if (belle == null) return;
            if (belle.activeSelf != Present) { Resync(); return; }
            if (!belle.activeSelf) return;
            var boat = BoatController.I;
            switch (mode)
            {
                case Mode.Towed: Tow(boat); break;
                case Mode.Homing: GoHome(); break;
                default: Place(false); break;
            }
            if (mode == Mode.Stranded) Flares();
            else if (flareLight != null) flareLight.intensity = Mathf.MoveTowards(flareLight.intensity, 0f, Time.deltaTime * 4f);
            if (callPending && boat != null && boat.Aboard && !Radio.Busy) { callPending = false; Radio.Play("radio_blow_call"); }
            Waves();
            Wake();
            Banter(boat);
        }

        void Waves()
        {
            if (!ClayClock.SteppedThisFrame || SeaState.I == null || puppet == null) return;
            var s = SeaState.I;
            var t = belle.transform;
            Vector3 p = t.position, f = t.forward * 4.2f, r = t.right * 1.5f;
            float hb = s.HeightAt(p.x + f.x, p.z + f.z), hs = s.HeightAt(p.x - f.x, p.z - f.z);
            float hp = s.HeightAt(p.x - r.x, p.z - r.z), hst = s.HeightAt(p.x + r.x, p.z + r.z);
            heave = Mathf.Lerp(heave, (hb + hs + hp + hst) * 0.25f, 0.55f);
            pitch = Mathf.Lerp(pitch, Mathf.Atan2(hs - hb, 8.4f) * Mathf.Rad2Deg, 0.45f);
            roll = Mathf.Lerp(roll, Mathf.Atan2(hp - hst, 3f) * Mathf.Rad2Deg * (mode == Mode.Stranded ? 1.4f : 0.8f), 0.4f);
            puppet.offsetPos = new Vector3(0f, heave, 0f);
            puppet.offsetRot = Quaternion.Euler(pitch, 0f, roll);
        }

        void Wake()
        {
            var p = belle.transform.position;
            float speed = Time.deltaTime > 0f ? Vector3.Distance(p, lastPos) / Time.deltaTime : 0f;
            lastPos = p;
            bool running = mode == Mode.Route || mode == Mode.Towed || mode == Mode.Homing;
            if (engine != null) engine.volume = Mathf.Lerp(engine.volume, (running && mode != Mode.Towed ? 0.28f : 0f) * Settings.Sfx, Time.deltaTime * 2f);
            foamTimer -= Time.deltaTime;
            if (speed > 1f && foamTimer <= 0f)
            {
                foamTimer = 0.25f;
                var at = stern != null ? stern.position : p - belle.transform.forward * 4.5f;
                at.y = 0f;
                SeaState.AddFoam(at, 1.8f, Mathf.Clamp01(speed / 8f));
            }
        }

        void Banter(BoatController boat)
        {
            barkSea -= Time.deltaTime;
            barkDock -= Time.deltaTime;
            if (DialogueRunner.Active || boat == null) return;
            var member = Cast.Get("tern");
            // passing at sea: Tern calls across
            if (boat.Aboard && tern != null && (mode == Mode.Route) && barkSea <= 0f && Vector3.Distance(boat.transform.position, belle.transform.position) < 32f)
            {
                barkSea = 150f;
                if (Barks.Has("bark_tern_sea")) Barks.Say("bark_tern_sea", tern.transform, 1.7f, member.voice, 4f);
            }
            // on the pier: a gruff word when Pip passes
            var pl = PlayerController.I;
            var at = Schedules.Where("tern");
            if (!boat.Aboard && pl != null && at.HasValue && barkDock <= 0f && Vector3.Distance(pl.transform.position, at.Value) < 5f)
            {
                barkDock = 120f;
                var npc = Npc.Find("tern");
                if (npc != null && Barks.Has("bark_tern_dock")) Barks.Say("bark_tern_dock", npc.transform, 1.6f, member.voice);
            }
        }

        // ------------------------------------------------------------------ the Big Blow

        void Call()
        {
            GameState.SetFlag("blow_call");
            var boat = BoatController.I;
            if (boat != null && boat.Aboard) Radio.Play("radio_blow_call");
            else
            {
                callPending = true;
                GameState.Say("Walter's shouting from the harbour office: the Belle's engine has died out in the Grey Deep!");
                AudioDirector.UI("radio_static", 0.6f);
            }
            GameState.Notify();
        }

        void Flares()
        {
            flareTimer -= Time.deltaTime;
            if (flareLight != null) flareLight.intensity = Mathf.MoveTowards(flareLight.intensity, 0.6f, Time.deltaTime * 2f);
            if (flareTimer > 0f) return;
            flareTimer = Random.Range(18f, 26f);
            StartCoroutine(FlareCo());
        }

        System.Collections.IEnumerator FlareCo()
        {
            var p = belle.transform.position + Vector3.up * 3f;
            AudioDirector.Play("flare_launch", p, 1f, 0.05f);
            float h = 0f;
            for (float t = 0f; t < 4.5f; t += Time.deltaTime)
            {
                h = Mathf.Min(70f, h + Time.deltaTime * (t < 1.2f ? 50f : 4f));
                var at = p + Vector3.up * h;
                if (flareLight != null) { flareLight.transform.position = at; flareLight.intensity = Mathf.Lerp(30f, 6f, t / 4.5f); }
                if (ClayClock.SteppedThisFrame) CottonPuff.Emit(at, new Color(2.6f, 0.5f, 0.3f), 1.4f, Vector3.down * 2f, 1.6f);
                yield return null;
            }
            if (flareLight != null) flareLight.transform.localPosition = new Vector3(0f, 9f, 0f);
        }

        /// <summary>Close enough, slow enough, and she needs it: Pip can throw the line.</summary>
        public bool CanHook(BoatController boat)
        {
            return mode == Mode.Stranded && boat != null && Mathf.Abs(boat.Speed) < 3f && Vector3.Distance(boat.transform.position, belle.transform.position) < 15f;
        }

        public void Hook()
        {
            mode = Mode.Towed;
            homeCalled = false;
            var boat = BoatController.I;
            if (boat != null) boat.speedScale = 0.6f;
            SeaHazards.RogueRate = 1.8f;
            AudioDirector.Play("tow_creak", belle.transform.position, 0.9f);
            AudioDirector.Play("chain_rattle", belle.transform.position, 0.7f);
            GameState.Say("The line's on! Tow the Belle back to the harbour mouth — bow into the waves!");
            Radio.Play("radio_blow_hooked");
            GameState.SetFlag("blow_hooked");
            BuildRope();
        }

        void Tow(BoatController boat)
        {
            if (boat == null) return;
            var t = belle.transform;
            var hitch = boat.stern != null ? boat.stern.position : boat.transform.position - boat.transform.forward * 4.5f;
            hitch.y = 0f;
            var me = t.position;
            var to = hitch - me;
            to.y = 0f;
            float d = to.magnitude;
            // she trails at the end of the rope, swinging round behind
            if (d > RopeLength) t.position = me + to.normalized * (d - RopeLength);
            if (to.sqrMagnitude > 0.01f) t.rotation = Quaternion.Slerp(t.rotation, Quaternion.LookRotation(to.normalized), 1f - Mathf.Exp(-Time.deltaTime * 1.5f));
            UpdateRope(hitch);
            if (Random.value < Time.deltaTime * 0.08f) AudioDirector.Play("tow_creak", hitch, 0.6f);
            // home: the harbour mouth
            var mouth = new Vector3(boat.harbourMouth.x, 0f, boat.harbourMouth.y);
            if (!homeCalled && Vector3.Distance(boat.transform.position, mouth) < 45f)
            {
                homeCalled = true;
                Release();
            }
        }

        void Release()
        {
            var boat = BoatController.I;
            if (boat != null) boat.speedScale = 1f;
            SeaHazards.RogueRate = 1f;
            ClearRope();
            GameState.SetFlag("blow_rescued");
            GameState.D.flags.Remove("blow_call");
            Radio.Play("radio_blow_home");
            AudioDirector.I?.Jingle("jingle_quota");
            GameState.Say("You brought the Belle home! Tie up at the berth — everyone's on the pier.");
            Friends.Add("tern", 10);
            // Walter's tug takes her the last bit to her berth
            var way = HarbourWay();
            way.Reverse();
            way.Insert(0, belle.transform.position);
            homePath = way;
            homeLen = 0f;
            for (int i = 1; i < way.Count; i++) homeLen += Vector3.Distance(way[i - 1], way[i]);
            homeT = 0f;
            mode = Mode.Homing;
            GameState.Notify();
            QueueAftermath();
        }

        void GoHome()
        {
            homeT += Time.deltaTime * 4f / Mathf.Max(1f, homeLen);
            var pos = Along(homePath, Mathf.SmoothStep(0f, 1f, homeT), out var dir);
            var t = belle.transform;
            t.position = pos;
            if (homeT >= 1f) dir = Quaternion.Euler(0f, berthYaw, 0f) * Vector3.forward;
            t.rotation = Quaternion.Slerp(t.rotation, Quaternion.LookRotation(dir), 1f - Mathf.Exp(-Time.deltaTime * 2f));
            if (homeT >= 1f) { t.SetPositionAndRotation(berth, Quaternion.Euler(0f, berthYaw, 0f)); mode = Mode.Moored; SetTern(false); }
        }

        /// <summary>The scenes after the Big Blow: on the pier once Pip's tied up, or Walter's account in the morning.</summary>
        void QueueAftermath()
        {
            if (F("blow_rescued") && !F("blow_done"))
                Scenes.Queue("blow_rescued", "tern", () => BoatController.I == null || (BoatController.I.Docked && !BoatController.I.Aboard),
                    () =>
                    {
                        Schedules.SetOverride("walter", "fry_0");
                        Schedules.SetOverride("nell", "fry_1");
                        Schedules.SetOverride("tern", "fry_2");
                        Schedules.SnapAll();
                    },
                    () => { Schedules.ClearOverride("walter"); Schedules.ClearOverride("nell"); Schedules.ClearOverride("tern"); },
                    () => !F("blow_done"));
            else if (F("blow_missed_pending") && !F("blow_done"))
            {
                GameState.SetFlag("blow_missed");
                Scenes.Queue("blow_missed", "walter", () => BoatController.I == null || !BoatController.I.Aboard, wanted: () => F("blow_missed_pending") && !F("blow_done"));
            }
        }

        // ------------------------------------------------------------------ the rope

        void BuildRope()
        {
            ClearRope();
            for (int i = 0; i < 10; i++)
            {
                var seg = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
                Destroy(seg.GetComponent<Collider>());
                var mr = seg.GetComponent<MeshRenderer>();
                var mpb = new MaterialPropertyBlock();
                mpb.SetColor("_BaseColor", new Color(0.78f, 0.66f, 0.42f));
                mr.SetPropertyBlock(mpb);
                mr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                rope.Add(seg);
            }
        }

        void UpdateRope(Vector3 hitch)
        {
            if (rope.Count == 0) return;
            var a = hitch + Vector3.up * 1.4f;
            var b = (bow != null ? bow.position : belle.transform.position + belle.transform.forward * 4.5f);
            float span = Vector3.Distance(a, b);
            float sag = Mathf.Clamp(RopeLength - span, 0f, 3f) * 0.5f + 0.25f;
            Vector3 P(float u) => Vector3.Lerp(a, b, u) + Vector3.down * (sag * 4f * u * (1f - u));
            for (int i = 0; i < rope.Count; i++)
            {
                Vector3 p0 = P(i / (float)rope.Count), p1 = P((i + 1) / (float)rope.Count);
                var seg = rope[i].transform;
                var mid = (p0 + p1) * 0.5f;
                var d = p1 - p0;
                seg.position = mid;
                if (d.sqrMagnitude > 1e-4f) seg.rotation = Quaternion.FromToRotation(Vector3.up, d.normalized);
                seg.localScale = new Vector3(0.07f, d.magnitude * 0.5f, 0.07f);
            }
        }

        void ClearRope()
        {
            foreach (var r in rope) if (r != null) Destroy(r);
            rope.Clear();
        }
    }
}
