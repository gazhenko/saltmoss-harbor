using UnityEngine;

namespace Saltmoss
{
    /// <summary>
    /// A townsfolk puppet at their post: turns to watch Pip come near, mumbles a hello, fidgets with little gestures,
    /// optionally potters about a small area (Shelby), and opens their dialogue hub ("&lt;id&gt;_hub") when spoken to.
    /// </summary>
    public class Npc : Interactable
    {
        public string id;
        public string hub;
        public CritterAnimator anim;
        public FaceRig face;
        public Transform visual;
        public float wanderRadius;
        public Vector3 home;
        public float homeYaw;

        float greetCooldown, fidget = 4f, wanderTimer = 3f;
        Vector3 wanderTarget;
        bool near;

        /// <summary>Walking between places on their timetable (Schedules moves them).</summary>
        [System.NonSerialized] public bool walking;
        /// <summary>Indoors: not visible, not talkable.</summary>
        [System.NonSerialized] public bool hiddenAway;
        /// <summary>In a conversation started by talking to them.</summary>
        public bool Talking { get; private set; }

        /// <summary>Where they stand now (after walking somewhere): idle facing and Shelby's wandering use it.</summary>
        public void SetHome(Vector3 pos, float yaw)
        {
            home = pos;
            homeYaw = yaw;
            wanderTarget = pos;
        }

        public override string Prompt => "Talk to " + Cast.Get(id).name;

        static readonly System.Collections.Generic.Dictionary<string, Npc> all = new System.Collections.Generic.Dictionary<string, Npc>();

        /// <summary>The townsperson with this id, if they're in the scene.</summary>
        public static Npc Find(string id) => id != null && all.TryGetValue(id, out var n) && n != null ? n : null;

        void Awake() { if (!string.IsNullOrEmpty(id)) all[id] = this; }
        void OnDestroy() { if (id != null && all.TryGetValue(id, out var n) && n == this) all.Remove(id); }

        void Start()
        {
            home = transform.position;
            homeYaw = transform.eulerAngles.y;
            wanderTarget = home;
            if (string.IsNullOrEmpty(hub)) hub = id + "_hub";
            DialogueRunner.Register(id, transform, face, anim);
            VoiceBlips.I?.Warm(Cast.Get(id).voice);
        }

        public override bool CanInteract(PlayerController p) => !DialogueRunner.Active && isActiveAndEnabled && !hiddenAway;

        /// <summary>The node talking to them starts at (festivals route everyone to their festival lines).</summary>
        public string EntryNode => Festival.On && DialogueScript.Has("lantern_" + id) ? "lantern_" + id : hub;

        public override void Interact(PlayerController p)
        {
            AudioDirector.UI("ui_open", 0.3f);
            var agent = GetComponent<UnityEngine.AI.NavMeshAgent>();
            if (agent != null && agent.isOnNavMesh) agent.isStopped = true;
            Talking = true;
            DialogueRunner.Play(EntryNode, id, () =>
            {
                greetCooldown = 20f;
                Talking = false;
                if (agent != null && agent.isOnNavMesh) agent.isStopped = false;
            });
        }

        void Update()
        {
            var p = PlayerController.I;
            float dt = Time.deltaTime;
            greetCooldown -= dt;
            if (p == null || DialogueRunner.Active || hiddenAway) { if (anim) anim.speed = 0f; return; }
            if (walking)
            {
                // on their way somewhere: the agent steers; just animate the walk (a quick nod if Pip's close)
                var agent = GetComponent<UnityEngine.AI.NavMeshAgent>();
                if (anim) anim.speed = agent != null ? agent.velocity.magnitude : 0f;
                if (face) face.lookTarget = (p.transform.position - transform.position).sqrMagnitude < 25f ? p.transform : null;
                return;
            }
            var to = p.transform.position - transform.position;
            to.y = 0f;
            float dist = to.magnitude;
            bool nowNear = dist < 6f;
            if (nowNear && !near && greetCooldown <= 0f && !p.Aboard)
            {
                VoiceBlips.I?.Mumble(Cast.Get(id).voice);
                face?.Bounce();
                if (anim && Random.value < 0.5f) anim.Play(Gesture.Wave, 1.2f);
                greetCooldown = 45f;
            }
            near = nowNear;
            if (face) face.lookTarget = nowNear ? p.transform : null;

            float speed = 0f;
            if (nowNear)
            {
                var want = Quaternion.LookRotation(to.sqrMagnitude > 0.01f ? to : transform.forward);
                transform.rotation = Quaternion.RotateTowards(transform.rotation, want, 160f * dt);
            }
            else if (wanderRadius > 0f)
            {
                wanderTimer -= dt;
                var d = wanderTarget - transform.position;
                d.y = 0f;
                if (d.magnitude > 0.2f)
                {
                    speed = 0.9f;
                    transform.rotation = Quaternion.RotateTowards(transform.rotation, Quaternion.LookRotation(d), 200f * dt);
                    var ag = GetComponent<UnityEngine.AI.NavMeshAgent>();
                    if (ag != null && ag.isOnNavMesh) ag.Move(transform.forward * speed * dt);
                    else transform.position += transform.forward * speed * dt;
                }
                else if (wanderTimer <= 0f)
                {
                    var r = Random.insideUnitCircle * wanderRadius;
                    wanderTarget = home + new Vector3(r.x, 0f, r.y);
                    wanderTimer = Random.Range(3f, 7f);
                }
                // stick to the ground
                if (Physics.Raycast(transform.position + Vector3.up * 1.5f, Vector3.down, out var hit, 4f, 1 << 10))
                    transform.position = new Vector3(transform.position.x, hit.point.y, transform.position.z);
            }
            else
            {
                transform.rotation = Quaternion.RotateTowards(transform.rotation, Quaternion.Euler(0f, homeYaw, 0f), 60f * dt);
            }
            if (anim) anim.speed = speed;

            fidget -= dt;
            if (fidget <= 0f && anim != null && !anim.Busy)
            {
                fidget = Random.Range(6f, 14f);
                var g = Random.value;
                anim.Play(g < 0.3f ? Gesture.Nod : g < 0.5f ? Gesture.Think : g < 0.65f ? Gesture.Shrug : Gesture.None, 1.4f);
            }
        }
    }
}
