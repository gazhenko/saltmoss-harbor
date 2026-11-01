using UnityEngine;

namespace Saltmoss
{
    /// <summary>
    /// A friend aboard for the day (King Crab Season): Shelby spots glimmers and fish shadows, Nell sorts the catch so
    /// fewer go back over the side. They ride on the after deck as a clay puppet, chatter in speech bubbles, shout when
    /// a rogue wave comes, and go home when the Sally Mae ties up. One outing a day; it counts towards friendship.
    /// </summary>
    public class Crew : MonoBehaviour
    {
        public static Crew I { get; private set; }

        /// <summary>Who's crewing today ("" for nobody).</summary>
        public static string Today => GameState.D.crewDay == GameState.D.day ? GameState.D.crew ?? "" : "";

        GameObject puppet;
        CritterAnimator anim;
        FaceRig face;
        string aboardId;
        float chatter = 30f;
        bool counted;

        void Awake() { I = this; }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Register()
        {
            GameFlow.On("crew", (a, done) =>
            {
                string who = a.Length > 1 ? a[1] : "none";
                if (who == "none") End(); else Hire(who);
                done();
            });
        }

        /// <summary>!event crew &lt;who&gt; — they'll come out on the next trip today.</summary>
        public static void Hire(string who)
        {
            var D = GameState.D;
            D.crew = who;
            D.crewDay = D.day;
            if (I != null) I.counted = false;
            // they head down to the berth (out of town until the boat ties up)
            Schedules.SetOverride(who, "crew_wait");
            GameState.Say($"{Cast.Get(who).name} will meet you at the Sally Mae!");
            GameState.Notify();
        }

        /// <summary>The trip's over: they go home (or back to work).</summary>
        public static void End()
        {
            var D = GameState.D;
            if (!string.IsNullOrEmpty(D.crew)) Schedules.ClearOverride(D.crew);
            D.crew = "";
            I?.Remove();
            GameState.Notify();
        }

        void Update()
        {
            var boat = BoatController.I;
            if (boat == null) return;
            string who = Today;
            bool shouldRide = !string.IsNullOrEmpty(who) && boat.Aboard;
            if (shouldRide && aboardId != who) Board(boat, who);
            else if (!shouldRide && aboardId != null)
            {
                Remove();
                // tied up after an outing: the day's crewing is done
                if (!string.IsNullOrEmpty(who) && boat.Docked) End();
            }
            if (aboardId == null || puppet == null) return;
            // idle chatter, now and then
            chatter -= Time.deltaTime;
            if (chatter <= 0f && !DialogueRunner.Active && !Radio.Busy)
            {
                chatter = Random.Range(45f, 80f);
                Bark("idle");
            }
            if (face != null && PlayerController.I != null) face.lookTarget = PlayerController.I.transform;
        }

        void Board(BoatController boat, string who)
        {
            Remove();
            var parent = boat.puppet != null ? boat.puppet.transform : boat.transform;
            var member = Cast.Get(who);
            var spotPos = boat.transform.TransformPoint(new Vector3(0.6f, 0f, -2.6f));
            float deckY = boat.helm != null ? boat.helm.position.y : boat.transform.position.y + 1.2f;
            puppet = ModelBank.I.Spawn(member.model, new Vector3(spotPos.x, deckY, spotPos.z), boat.transform.rotation * Quaternion.Euler(0f, 160f, 0f), parent);
            if (puppet == null) return;
            var cm = puppet.GetComponent<ClayModel>();
            anim = puppet.AddComponent<CritterAnimator>();
            anim.model = cm;
            anim.personality = member.personality;
            anim.Bind();
            face = puppet.AddComponent<FaceRig>();
            face.model = cm;
            face.Bind();
            aboardId = who;
            // the townsperson rides along: off the dock while they're aboard
            Schedules.SetOverride(who, "crew_wait", true);
            chatter = Random.Range(12f, 25f);
            if (!counted) { counted = true; Friends.Add(who, Friends.Crew); }
            Bark("idle");
        }

        void Remove()
        {
            if (aboardId != null && Today == aboardId) Schedules.SetOverride(aboardId, "crew_wait");
            if (puppet != null) Destroy(puppet);
            puppet = null;
            anim = null;
            face = null;
            aboardId = null;
        }

        /// <summary>A line in a bubble from whoever's aboard (bark_crew_&lt;who&gt;_&lt;kind&gt;).</summary>
        public static void Bark(string kind)
        {
            if (I == null || I.aboardId == null || I.puppet == null) return;
            string fam = $"bark_crew_{I.aboardId}_{kind}";
            if (!Barks.Has(fam)) return;
            Barks.Say(fam, I.puppet.transform, 1.5f, Cast.Get(I.aboardId).voice);
            I.face?.Bounce();
            if (I.anim != null) I.anim.Play(kind == "wave" ? Gesture.Point : kind == "glimmer" ? Gesture.Point : Gesture.Cheer, 1.2f);
        }

        /// <summary>A haul came up: Nell has something to say about the sorting.</summary>
        public static void OnHaul(bool any)
        {
            if (Today == "nell" && any) Bark("sort");
        }
    }
}
