using UnityEngine;

namespace Saltmoss
{
    /// <summary>
    /// The first days' gentle tutorial as a chain of little tasks (shown on the HUD), then the harbour restoration
    /// goal; plus the morning routine (Marge's letters, Walter's forecast, Nell's sales while Pip was out).
    /// </summary>
    public class Story : MonoBehaviour
    {
        public static Story I { get; private set; }
        float seaHoursAway;
        bool wasAtSea;

        void Awake() { I = this; }

        void OnEnable() { GameFlow.DayStarted += Morning; }
        void OnDisable() { GameFlow.DayStarted -= Morning; }

        void Update()
        {
            HUD.Task = CurrentTask();
            // Nell keeps the counter while Pip is out at sea
            var boat = BoatController.I;
            bool atSea = boat != null && boat.Aboard;
            if (atSea && GameFlow.ClockRunning && !DialogueRunner.Active) seaHoursAway += Time.deltaTime * GameFlow.GameMinutesPerSecond / 60f;
            if (wasAtSea && !atSea && seaHoursAway > 0.5f && GameState.Flag("met_nell"))
            {
                ShopCounter.NellSales(seaHoursAway);
                seaHoursAway = 0f;
            }
            wasAtSea = atSea;
        }

        public static string CurrentTask()
        {
            bool F(string f) => GameState.Flag(f);
            string use = GameInput.Label(Bind.UseTool), act = GameInput.Label(Bind.Interact);
            if (!F("intro_done") && !F("met_walter")) return "Say hello to Walter at the harbour office.";
            if (!F("met_nell")) return "Visit the Salty Puffin on the pier and meet Nell.";
            if (!F("met_walter")) return "Ask Walter about the Sally Mae at the harbour office.";
            if (!F("dropped_pot")) return $"Board the Sally Mae and sail out past the harbour mouth. Drop a crab pot ({act}).";
            if (!F("caught_fish")) return $"Stop near a fish shadow and cast a line ({use}).";
            if (!F("hauled_pot")) return "Go back to your buoy and haul the pot.";
            if (!F("dredged")) return "Look for glimmering water and lower the dredge.";
            if (!F("unloaded_once")) return "Sail home and tie up at the berth.";
            if (!F("first_sale")) return "Open the Salty Puffin and serve a customer.";
            if (!F("met_inkwell")) return "Take your find to Professor Inkwell's museum on the beach.";
            if (GameState.Flag("ceremony_pending")) return "Walter's waiting for you on the pier!";
            // King Crab Season
            if (Rival.Towing) return "Tow the Belle to the harbour mouth — keep her bow into the waves!";
            if (Rival.Stranded.HasValue) return "The Belle's dead in the Grey Deep! Follow the red flares and throw Tern a tow line.";
            if (F("blow_rescued") && !F("blow_done")) return "Tie up at the berth — everyone's waiting on the pier.";
            if (Festival.On && !F("lantern_released")) return "It's Lantern Night! Join everyone on the pier.";
            if (F("season_ready") && !F("season_open")) return "Walter's chalked something on the board by the harbour office.";
            if (F("season_finale_ready") && !F("season_finale_seen")) return "Fish fry on the pier! Find Walter.";
            if (Season.Day > 0) return $"Crab season, day {Season.Day}/7: {Season.PipToday}/{Season.Quota} crabs (Tern {Season.TernToday}). Strings of pots land more!";
            // Beyond the Fog
            if (F("chart_ready") && !F("chart_found")) return "Tern said Gran kept a chart. Search the shack (Pip's front door).";
            int lanes = GameState.D.fog;
            bool Has(string id) => ItemPicker.CarriedCount(id) > 0;
            if (lanes >= 1 && !F("visited_skerry")) return "Follow the lit buoys through the fog bank to Skerry Point.";
            if (Has("marigold_log") && !F("gus_marigold_done")) return "Take the Marigold's logbook to Gus at Skerry Point.";
            if (lanes == 1 && F("met_gus")) return "Dredge the glimmer off Skerry Point for the wreck of the Marigold.";
            if (lanes >= 2 && !F("visited_cathedral")) return "A new lane is open: sail to the Kelp Cathedral.";
            if (F("crown_known") && !Has("sunken_crown") && !F("queen_done")) return "Dredge under the sunken arch in the Kelp Cathedral for the crown.";
            if (Has("sunken_crown") && lanes < 3) return "Show Old Mother Eider the crown.";
            if (lanes >= 3 && !F("visited_ice")) return "Sail the last lane north to the Ice Shelf. Take Nell's chowder — it's cold!";
            if (lanes >= 3 && !F("queen_done")) return Has("sunken_crown") ? "Wait at the Ice Shelf for a storm, with the crown aboard." : "Bring the crown to the Ice Shelf.";
            if (F("queen_done") && !F("grand_opening_done")) return "Professor Inkwell has news: visit the museum!";
            return Restoration.Progress();
        }

        void Morning()
        {
            var D = GameState.D;
            AudioDirector.I?.Jingle("jingle_day_start");
            HUD.I?.Banner($"DAY {D.day}", GameFlow.WeatherName(D.weather) + (D.weather >= (int)Weather.Squalls ? " · rough out past the harbour" : ""));
            // a letter from Marge's post bag every other morning once you've met her
            if (GameState.Flag("met_marge") && D.day % 2 == 0) Letters.NewOrder();
        }
    }
}
