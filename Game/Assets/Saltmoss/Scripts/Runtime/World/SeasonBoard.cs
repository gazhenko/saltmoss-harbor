using System.Collections.Generic;
using UnityEngine;

namespace Saltmoss
{
    /// <summary>The chalk tallies on the season board by the harbour office.</summary>
    public class SeasonBoard : MonoBehaviour
    {
        public TMPro.TextMeshPro text;
        static readonly List<SeasonBoard> boards = new List<SeasonBoard>();
        string shown;

        void OnEnable() => boards.Add(this);
        void OnDisable() => boards.Remove(this);

        public static void RefreshAll() { foreach (var b in boards) b.shown = null; }

        void Update()
        {
            if (text == null || !ClayClock.SteppedThisFrame) return;
            var S = GameState.D.season;
            string t;
            if (Season.Day > 0)
                t = $"<size=120%>SEASON {S.number} · DAY {Season.Day}/7</size>\nQuota today: {Season.Quota}\nPip {Season.PipToday}   Tern {Season.TernToday}\n<size=85%>Week: Pip {Season.PipTotal} – Tern {Season.TernTotal}</size>";
            else if (S.nextStart >= 0)
                t = $"<size=120%>CRAB SEASON</size>\nOpens day {S.nextStart}\n<size=85%>Cups won: {S.cups}</size>";
            else
                t = "<size=120%>CRAB SEASON</size>\n<size=90%>Closed till the lanterns are lit</size>";
            if (t == shown) return;
            shown = t;
            text.text = t;
        }
    }
}
