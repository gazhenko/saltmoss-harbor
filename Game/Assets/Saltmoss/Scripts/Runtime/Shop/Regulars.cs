using System.Collections.Generic;
using UnityEngine;

namespace Saltmoss
{
    /// <summary>
    /// The Salty Puffin's regulars (Neighbours): twelve named customers, each with a fixed look, a favourite order
    /// and a few lines of their own. They turn up more often as the harbour comes back to life, remember their visits,
    /// and after three happy ones send Pip a thank-you letter (with a little something) by post.
    /// </summary>
    public static class Regulars
    {
        public class Def
        {
            public string id, name, model, favourite;
            public string[] HatPieces;
        }

        static Def R(string id, string name, string model, string hat, string fav) => new Def
        {
            id = id, name = name, model = "chars/cust_" + model, favourite = fav,
            HatPieces = hat == "sou_wester" ? new[] { "acc_sou_wester", "acc_souwester" } : new[] { "acc_" + hat },
        };

        public static readonly Def[] All =
        {
            R("bramble", "Mr Bramble", "seal", "bowler", "halibut"),
            R("kitty", "Kitty Kittiwake", "gull", "beanie", "herring"),
            R("pinch", "Old Pinch", "crab", "flatcap", "dungeness"),
            R("dot", "Dot & Dash", "crab_b", "bowtie", "mackerel"),
            R("marlowe", "Marlowe", "gull_b", "sou_wester", "cod"),
            R("sorrel", "Sorrel", "seal_b", "scarf", "salmon"),
            R("gilly", "Gilly", "gull", "bowler", "smelt"),
            R("hob", "Hob", "seal", "flatcap", "rockfish"),
            R("perpetua", "Lady Perpetua", "crab", "bowler", "red_king"),
            R("skerrit", "Skerrit", "gull_b", "beanie", "lingcod"),
            R("barnaby", "Barnaby", "seal_b", "sou_wester", "snow_crab"),
            R("quill", "Quill", "crab_b", "flatcap", "sablefish"),
        };

        public static Def Get(string id)
        {
            if (string.IsNullOrEmpty(id)) return null;
            foreach (var d in All) if (d.id == id) return d;
            return null;
        }

        public static RegularData Data(string id)
        {
            foreach (var r in GameState.D.regulars) if (r.id == id) return r;
            var n = new RegularData { id = id };
            GameState.D.regulars.Add(n);
            return n;
        }

        /// <summary>Maybe one of the regulars is next in line: more of them as the town recovers.</summary>
        public static Def Pick()
        {
            var D = GameState.D;
            float chance = Mathf.Clamp(0.12f + D.day * 0.025f + D.restoration * 0.08f, 0.12f, 0.55f);
            if (Random.value > chance) return null;
            var inQueue = new HashSet<string>();
            foreach (var c in Object.FindObjectsByType<Customer>(FindObjectsSortMode.None)) if (c.RegularId != null) inQueue.Add(c.RegularId);
            var pool = new List<Def>();
            foreach (var d in All)
            {
                if (inQueue.Contains(d.id)) continue;
                if (d.id == "bramble" && D.day % 5 != 0) continue;            // Fridays only
                if (d.id == "perpetua" && D.restoration < 1) continue;       // she comes once the place looks respectable
                pool.Add(d);
            }
            return pool.Count > 0 ? pool[Random.Range(0, pool.Count)] : null;
        }

        /// <summary>A visit's over: remember it; the third happy one earns a thank-you letter.</summary>
        public static void Visit(string id, bool happy)
        {
            var r = Data(id);
            r.visits++;
            if (happy) r.happy++;
            if (r.happy >= 3 && !r.thanked)
            {
                r.thanked = true;
                GameState.SetFlag("regular_letter_" + id);
            }
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Register()
        {
            GameFlow.DayStarted += Morning;
        }

        /// <summary>Thank-you letters arrive with the morning post.</summary>
        static void Morning()
        {
            foreach (var d in All)
            {
                string flag = "regular_letter_" + d.id;
                if (!GameState.Flag(flag)) continue;
                GameState.D.flags.Remove(flag);
                var def = d;
                Scenes.Queue("letter_regular_" + d.id, null, () => BoatController.I == null || !BoatController.I.Aboard, null, () =>
                {
                    // a little something in the envelope
                    GameState.Earn(30 + Random.Range(0, 4) * 10, false);
                    var gift = Catalog.Get(def.id == "perpetua" ? "pocket_watch" : def.id == "hob" ? "sea_glass" : "cowrie") ?? Catalog.Get("sea_glass");
                    if (gift != null) GameState.Catch(gift);
                    Friends.Add("marge", 2);
                });
                GameState.Say($"A thank-you letter from {d.name} in the morning post!");
            }
        }
    }
}
