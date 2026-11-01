using TMPro;
using UnityEngine;

namespace Saltmoss
{
    /// <summary>
    /// Walter's chalk board outside the harbour office: today's and tomorrow's weather, rewritten each morning, and a
    /// line for the afternoon when a front is on its way.
    /// </summary>
    public class ForecastBoard : MonoBehaviour
    {
        public TextMeshPro text;
        int shownDay = -1, shownWeather = -1, shownForecast = -1;
        bool shownFront;

        void Update()
        {
            var D = GameState.D;
            bool front = GameFlow.FrontComing;
            if (text == null || (shownDay == D.day && shownWeather == D.weather && shownForecast == D.forecast && shownFront == front)) return;
            shownDay = D.day;
            shownWeather = D.weather;
            shownForecast = D.forecast;
            shownFront = front;
            string pm = front ? $"\nFrom {GameFlow.Clock(D.frontHour)}: {GameFlow.WeatherName(D.frontWeather)}!" : "";
            text.text = $"<size=130%>FORECAST</size>\nToday: {GameFlow.WeatherName(D.weather)}{pm}\nTomorrow: {GameFlow.WeatherName(D.forecast)}";
        }
    }
}
