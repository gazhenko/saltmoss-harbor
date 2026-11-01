using System.Collections.Generic;
using UnityEngine;

namespace Saltmoss
{
    /// <summary>
    /// Neighbours: friendship with the townsfolk (and the folk past the fog). Ten points make a heart, ten hearts at
    /// most. A chat a day, a gift a day, a trip out on the Sally Mae and finishing their story scenes all count; each
    /// new heart gets a little sting and a toast. Likes and dislikes decide how a gift goes down (Docs/EXPANSION.md §4.1).
    /// </summary>
    public static class Friends
    {
        public const int PointsPerHeart = 10, MaxPoints = 100;
        public const int Chat = 4, Crew = 6, Loved = 12, Liked = 6, Neutral = 2, Disliked = -3, Festival = 8;

        public static readonly string[] Townsfolk = { "walter", "nell", "marge", "inkwell", "shelby", "tern", "gus", "eider" };

        class Taste { public string[] loves; public System.Func<ItemDef, bool> likes, dislikes; }

        static bool Treasure(ItemDef d) => d.kind == Kind.Treasure;
        static bool Sea(ItemDef d) => d.kind == Kind.Fish || d.kind == Kind.Crab;
        static bool Junk(ItemDef d) => d.kind == Kind.Junk;
        static bool Beachy(ItemDef d) => (d.zones & ZoneMask.Beach) != 0 || d.id == "grand_conch" || d.id == "pearl";

        static readonly Dictionary<string, Taste> tastes = new Dictionary<string, Taste>
        {
            ["walter"] = new Taste { loves = new[] { "ship_lantern", "brass_compass", "sextant" }, likes = Treasure, dislikes = Junk },
            ["nell"] = new Taste { loves = new[] { "cod", "dungeness", "halibut" }, likes = Sea, dislikes = Junk },
            ["marge"] = new Taste { loves = new[] { "message_bottle", "pocket_watch", "sea_glass" }, likes = Treasure, dislikes = d => d.kind == Kind.Fish || Junk(d) },
            ["inkwell"] = new Taste { loves = new[] { "ammonite", "megalodon_tooth", "diving_helmet" }, likes = d => true, dislikes = d => false },
            ["shelby"] = new Taste { loves = new[] { "sea_glass", "cowrie", "grand_conch" }, likes = Beachy, dislikes = d => d.kind == Kind.Fish },
            ["tern"] = new Taste { loves = new[] { "red_king", "gold_doubloon", "sextant" }, likes = d => d.kind == Kind.Crab && d.id != "sea_urchin", dislikes = d => d.id == "sea_urchin" || Junk(d) },
            ["gus"] = new Taste { loves = new[] { "lighthouse_prism", "brass_foghorn", "ship_lantern" }, likes = Treasure, dislikes = Junk },
            ["eider"] = new Taste { loves = new[] { "eider_locket", "music_box", "porcelain_teapot" }, likes = d => true, dislikes = Junk },
        };

        public static Friend Get(string id)
        {
            var list = GameState.D.friends;
            foreach (var f in list) if (f.id == id) return f;
            var n = new Friend { id = id };
            list.Add(n);
            return n;
        }

        public static int Hearts(string id) => Mathf.Clamp(Get(id).points / PointsPerHeart, 0, 10);
        public static bool TalkedToday(string id) => Get(id).talkedDay == GameState.D.day;

        /// <summary>Change a friendship; a new heart gets a sting and a toast (quietly when taken away).</summary>
        public static void Add(string id, int delta)
        {
            var f = Get(id);
            int before = f.points / PointsPerHeart;
            f.points = Mathf.Clamp(f.points + delta, 0, MaxPoints);
            int after = f.points / PointsPerHeart;
            if (after > before)
            {
                AudioDirector.I?.Jingle("jingle_heart");
                GameState.Say($"{Cast.Get(id).name} ♥ {after}");
            }
            GameState.Notify();
        }

        /// <summary>Today's chat: points once a day. Returns true the first time today.</summary>
        public static bool Daily(string id)
        {
            var f = Get(id);
            if (f.talkedDay == GameState.D.day) return false;
            f.talkedDay = GameState.D.day;
            Add(id, Chat);
            return true;
        }

        public enum Reaction { Loved, Liked, Neutral, Disliked }

        public static Reaction React(string id, ItemDef d)
        {
            if (d == null || !tastes.TryGetValue(id, out var t)) return Reaction.Neutral;
            if (System.Array.IndexOf(t.loves, d.id) >= 0) return Reaction.Loved;
            if (t.dislikes != null && t.dislikes(d)) return Reaction.Disliked;
            if (t.likes != null && t.likes(d)) return Reaction.Liked;
            return Reaction.Neutral;
        }

        public static bool GaveToday(string id) => Get(id).giftDay == GameState.D.day;

        /// <summary>A gift changes hands: the item goes, the points come.</summary>
        public static Reaction Give(string id, ItemDef d)
        {
            var r = React(id, d);
            var f = Get(id);
            f.giftDay = GameState.D.day;
            var D = GameState.D;
            foreach (var list in new[] { D.pocket, D.stock, D.hold })
                if (GameState.Count(list, d.id) > 0) { GameState.Remove(list, d.id, 1); break; }
            Add(id, r == Reaction.Loved ? Loved : r == Reaction.Liked ? Liked : r == Reaction.Disliked ? Disliked : Neutral);
            return r;
        }

        // ------------------------------------------------------------------ dialogue hooks

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Register()
        {
            // !event daily <who> — today's chat counts; {hearts} for the lines that follow
            GameFlow.On("daily", (a, done) =>
            {
                string who = a.Length > 1 ? a[1] : DialogueRunner.Partner;
                if (!string.IsNullOrEmpty(who))
                {
                    Daily(who);
                    DialogueRunner.Vars["hearts"] = Hearts(who).ToString();
                }
                done();
            });
            // !event gift <who> — the picker; {gift} {gift_id} {gift_reaction}
            GameFlow.On("gift", (a, done) =>
            {
                string who = a.Length > 1 ? a[1] : DialogueRunner.Partner;
                var V = DialogueRunner.Vars;
                V["gift"] = "";
                V["gift_id"] = "";
                if (string.IsNullOrEmpty(who)) { V["gift_reaction"] = "none"; done(); return; }
                if (GaveToday(who)) { V["gift_reaction"] = "again"; done(); return; }
                var ids = ItemPicker.Carried(d => d.kind != Kind.Keepsake);
                ItemPicker.Open($"A gift for {Cast.Get(who).name}", "Pick something from your pocket, the hold or the cold store.", ids, "Never mind", id =>
                {
                    var def = id != null ? Catalog.Get(id) : null;
                    if (def == null) { V["gift_reaction"] = "none"; done(); return; }
                    var r = Give(who, def);
                    V["gift"] = def.name;
                    V["gift_id"] = def.id;
                    V["gift_reaction"] = r.ToString().ToLowerInvariant();
                    AudioDirector.UI(r == Reaction.Loved ? "heart_pop" : "item_get", 0.7f);
                    done();
                });
            });
        }
    }
}
