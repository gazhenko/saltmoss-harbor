using System.Collections.Generic;
using UnityEngine;

namespace Saltmoss
{
    /// <summary>
    /// King Crab Season (Docs/EXPANSION.md §4.7): seven days of crab quotas against Captain Tern and the Brinecliff
    /// Belle, chalked up on the season board; a ship's radio full of banter; a storm night (the Big Blow) on day 5 of
    /// the first season; and a fish fry on the pier on day 7 with the King Crab Cup. A new season opens every ten days.
    /// </summary>
    public class Season : MonoBehaviour
    {
        public static Season I { get; private set; }
        public const int Length = 7, Interval = 10, BlowDay = 5;

        static SeasonData S => GameState.D.season;

        /// <summary>Season day 1–7 (0 when no season is running).</summary>
        public static int Day => S.active ? Mathf.Clamp(GameState.D.day - S.startDay + 1, 1, Length) : 0;
        public static int Quota => Day > 0 && S.quota.Count >= Day ? S.quota[Day - 1] : 0;
        public static int PipToday => Day > 0 && S.pip.Count >= Day ? S.pip[Day - 1] : 0;
        public static bool QuotaMetToday => Day > 0 && PipToday >= Quota;
        public static int PipTotal { get { int n = 0; foreach (var v in S.pip) n += v; return n; } }
        public static int TernTotal { get { int n = 0; for (int i = 0; i < S.tern.Count; i++) n += i < Day - 1 ? S.tern[i] : i == Day - 1 ? TernToday : 0; return n; } }

        /// <summary>Tern's tally so far today: his day's catch, landed steadily from dawn to late afternoon.</summary>
        public static int TernToday
        {
            get
            {
                if (Day == 0 || S.tern.Count < Day) return 0;
                float f = Mathf.Clamp01((GameState.D.hour - 7f) / 9f);
                if (S.blowDay && GameState.D.hour >= 17f) f = Mathf.Min(f, 0.85f);   // he never got his last string up
                return Mathf.RoundToInt(S.tern[Day - 1] * f);
            }
        }

        readonly HashSet<string> radioDone = new HashSet<string>();
        int radioDay = -1;

        void Awake() { I = this; }
        void OnEnable() { GameFlow.DayStarted += Morning; GameFlow.HourChanged += OnHour; }
        void OnDisable() { GameFlow.DayStarted -= Morning; GameFlow.HourChanged -= OnHour; }

        // ------------------------------------------------------------------ the calendar

        /// <summary>The lanterns are relit: Walter opens the first season the next morning.</summary>
        public static void ScheduleFirst()
        {
            if (S.number == 0 && S.nextStart < 0) S.nextStart = GameState.D.day + 1;
        }

        void Morning()
        {
            var D = GameState.D;
            // a season's due: Walter's chalked it on the board
            if (!S.active && S.nextStart >= 0 && D.day >= S.nextStart && !GameState.Flag("season_ready"))
            {
                GameState.SetFlag("season_ready");
                GameState.Say(S.number == 0 ? "Walter's chalked something big on the board by the harbour office…" : "Crab season again! Walter's waiting by the season board.");
            }
            S.blowDay = false;
            if (S.active)
            {
                if (D.day - S.startDay >= Length)
                {
                    // the week's over: if the fish fry never happened, Walter holds it this morning
                    GameState.SetFlag("season_finale_ready");
                }
                else
                {
                    if (Day == BlowDay && S.number == 1 && !GameState.Flag("blow_done"))
                    {
                        // the Big Blow: a storm rolls in late this afternoon
                        S.blowDay = true;
                        GameFlow.ForceFront(15.5f, (int)Weather.Storm);
                    }
                    if (Day == Length) GameState.Say("Last day of the season! Fish fry on the pier this evening.");
                }
            }
            // the Big Blow ended without a rescue: Walter brought the Belle home in the night
            if (GameState.Flag("blow_call") && !GameState.Flag("blow_done") && !GameState.Flag("blow_rescued"))
                GameState.SetFlag("blow_missed_pending");
            Resync();
        }

        void OnHour(float hour)
        {
            var D = GameState.D;
            // the finale: Walter lights the fryer at six on the last day
            if (S.active && Day == Length && hour >= 18f && !GameState.Flag("season_finale_ready")) GameState.SetFlag("season_finale_ready");
            // everyone gathers on the pier for the fry (in the morning too, if the week ran out without one), and
            // stays a while after the cup's handed over
            bool overdue = S.active && D.day - S.startDay >= Length;
            bool on = (GameState.Flag("season_finale_ready") && (hour >= 18f || overdue)) || (fryHeldDay == D.day && hour < 21.5f);
            GatherForFishFry(on);
            Radio(hour);
        }

        // ------------------------------------------------------------------ opening and closing

        /// <summary>!event season_open — the season starts today.</summary>
        public static void Open()
        {
            var D = GameState.D;
            S.number++;
            S.active = true;
            S.startDay = D.day;
            S.pip = new List<int>(new int[Length]);
            S.tern = new List<int>();
            S.quota = new List<int>();
            float scale = 1f + (S.number - 1) * 0.2f;
            int[] base1 = { 6, 7, 8, 9, 10, 11, 12 };
            var r = new System.Random(S.number * 977);
            for (int i = 0; i < Length; i++)
            {
                int q = Mathf.RoundToInt(base1[i] * scale) + (GameState.Has("string_gear") ? 2 : 0);
                S.quota.Add(q);
                // Tern's crew is good: he lands about his quota, sometimes a lot more
                S.tern.Add(Mathf.RoundToInt(q * (0.85f + (float)r.NextDouble() * 0.4f)));
            }
            S.nextStart = -1;
            GameState.D.flags.Remove("season_ready");
            GameState.D.flags.Remove("season_finale_ready");
            GameState.D.flags.Remove("season_finale_seen");
            GameState.SetFlag("season_open");
            HUD.I?.Banner($"KING CRAB SEASON {Roman(S.number)}", "seven days · daily quotas · beat the Brinecliff Belle");
            AudioDirector.I?.Jingle("jingle_quota");
            GameState.Notify();
            I?.Resync();
        }

        /// <summary>!event season_close — the fish fry's verdict: prizes, the cup, the next season's date.</summary>
        public static void Close()
        {
            var D = GameState.D;
            var V = DialogueRunner.Vars;
            // the last day counts in full
            int pip = PipTotal, tern = 0;
            foreach (var t in S.tern) tern += t;
            string winner = pip > tern ? "pip" : pip < tern ? "tern" : "tie";
            if (winner == "pip") { S.cups++; GameState.Earn(400 + 100 * S.number, false); AudioDirector.I?.Jingle("jingle_season_win"); }
            else { GameState.Earn(winner == "tie" ? 250 : 150, false); AudioDirector.I?.Jingle(winner == "tie" ? "jingle_season_win" : "jingle_season_lose"); }
            V["winner"] = winner;
            V["pip_total"] = pip.ToString();
            V["tern_total"] = tern.ToString();
            V["cup"] = S.cups.ToString();
            V["season"] = S.number.ToString();
            S.active = false;
            S.nextStart = S.startDay + Interval;
            D.flags.Remove("season_open");
            D.flags.Remove("season_finale_ready");
            if (D.crewDay == D.day) Crew.End();
            fryHeldDay = D.day;
            GameState.Notify();
        }

        static int fryHeldDay = -1;

        /// <summary>!event season_tally — the numbers for the board and the dialogue.</summary>
        public static void Tally()
        {
            var V = DialogueRunner.Vars;
            V["season"] = S.number.ToString();
            V["sday"] = Day.ToString();
            V["quota"] = Quota.ToString();
            V["pip_today"] = PipToday.ToString();
            V["tern_today"] = TernToday.ToString();
            V["pip_total"] = PipTotal.ToString();
            V["tern_total"] = TernTotal.ToString();
            V["leader"] = PipTotal >= TernTotal ? "pip" : "tern";
            V["next_season"] = S.nextStart >= 0 ? S.nextStart.ToString() : "";
        }

        /// <summary>Crabs landed from a haul (the pots call this).</summary>
        public static void Landed(int crabs)
        {
            if (Day == 0 || crabs <= 0) return;
            bool before = QuotaMetToday;
            S.pip[Day - 1] += crabs;
            if (!before && QuotaMetToday)
            {
                int bonus = 8 * Quota;
                GameState.Earn(bonus, false);
                AudioDirector.I?.Jingle("jingle_quota");
                GameState.Say($"Quota met! {PipToday}/{Quota} crabs — Walter's paying a {bonus} SD bonus.");
                global::Saltmoss.Radio.Play("radio_quota");
            }
            GameState.Notify();
        }

        // ------------------------------------------------------------------ the fish fry

        static readonly string[] FryCrowd = { "walter", "nell", "marge", "inkwell", "shelby", "tern" };

        void GatherForFishFry(bool on)
        {
            if (on == fry) return;
            fry = on;
            for (int i = 0; i < FryCrowd.Length; i++)
                if (on) Schedules.SetOverride(FryCrowd[i], "fry_" + i); else Schedules.ClearOverride(FryCrowd[i]);
        }

        bool fry;

        // ------------------------------------------------------------------ radio

        void Radio(float hour)
        {
            var D = GameState.D;
            if (radioDay != D.day) { radioDay = D.day; radioDone.Clear(); }
            var boat = BoatController.I;
            if (boat == null || !boat.Aboard) return;
            void Once(string key, float at, string family, bool when = true)
            {
                if (!when || hour < at || radioDone.Contains(key)) return;
                radioDone.Add(key);
                global::Saltmoss.Radio.Play(family);
            }
            bool season = Day > 0;
            Once("morning", 8f, "radio_tern_morning", season);
            Once("weather", 11f, GameFlow.FrontComing ? "radio_walter_front" : "radio_walter_clear", GameFlow.FrontComing || season);
            Once("market", 13f, "radio_nell_market", season && GameState.Flag("met_nell"));
            Once("midday", 14f, "radio_tern_midday", season && !S.blowDay);
            Once("evening", 18f, "radio_tern_evening", season && !S.blowDay);
        }

        // ------------------------------------------------------------------ state

        /// <summary>Put the season's world back (the Belle, Tern, the board) after loading or a new day.</summary>
        public void Resync()
        {
            // a save from before the expansion that's already past the lanterns: the first season opens tomorrow
            if (GameState.D.restoration >= 1) ScheduleFirst();
            Rival.I?.Resync();
            SeasonBoard.RefreshAll();
        }

        static string Roman(int n) => n switch { 1 => "I", 2 => "II", 3 => "III", 4 => "IV", 5 => "V", 6 => "VI", 7 => "VII", 8 => "VIII", 9 => "IX", 10 => "X", _ => n.ToString() };

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Register()
        {
            GameFlow.On("season_open", (a, done) => { Open(); done(); });
            GameFlow.On("season_close", (a, done) => { Close(); done(); });
            GameFlow.On("season_tally", (a, done) => { Tally(); done(); });
            GameFlow.On("give_marker", (a, done) =>
            {
                GameState.Add(GameState.D.pocket, "gran_marker");
                GameState.SetFlag("chart_ready");
                AudioDirector.UI("item_get", 0.8f);
                done();
            });
        }
    }
}
