using System.Collections;
using System.Collections.Generic;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace Saltmoss
{
    /// <summary>
    /// After the lighthouse is lit: a clay title card that sums up the harbour's comeback (days, catch, sales,
    /// museum) and plays the narrator's <c>epilogue_tier3</c> lines, then hands the game back. Shown once.
    /// </summary>
    public class EpilogueCard : MonoBehaviour
    {
        static EpilogueCard inst;
        public static bool Showing { get; private set; }

        CanvasGroup group;
        TextMeshProUGUI title, stats, line, hint;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot()
        {
            if (inst != null) return;
            var go = new GameObject("EpilogueCard");
            DontDestroyOnLoad(go);
            inst = go.AddComponent<EpilogueCard>();
        }

        void Build()
        {
            var c = ClayUI.Canvas("EpilogueCanvas", 85, transform);
            group = c.gameObject.AddComponent<CanvasGroup>();
            group.alpha = 0f;
            var dim = ClayUI.Fill("Night", c.transform);
            dim.gameObject.AddComponent<Image>().color = new Color(0.07f, 0.09f, 0.18f, 0.92f);
            var card = ClayUI.Panel("Card", c.transform, "panel_paper", new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(1180f, 760f));
            var logo = ClayUI.Panel("Logo", card.transform, "logo", new Vector2(0.5f, 1f), new Vector2(0f, -40f), new Vector2(520f, 250f), null, new Vector2(0.5f, 1f));
            logo.preserveAspect = true;
            title = ClayUI.Text("Title", card.transform, "", 40f, ClayUI.Red, TextAlignmentOptions.Top, true);
            title.margin = new Vector4(40, 300, 40, 0);
            stats = ClayUI.Text("Stats", card.transform, "", 26f, ClayUI.Muted, TextAlignmentOptions.Top);
            stats.margin = new Vector4(60, 360, 60, 0);
            line = ClayUI.Text("Line", card.transform, "", 30f, ClayUI.Ink, TextAlignmentOptions.Center);
            line.margin = new Vector4(90, 440, 90, 110);
            hint = ClayUI.Text("Hint", card.transform, "", 22f, ClayUI.Muted, TextAlignmentOptions.Bottom);
            hint.margin = new Vector4(0, 0, 0, 34);
        }

        /// <summary>Show the card once, when nothing else is on screen.</summary>
        public static void Queue()
        {
            if (inst == null || GameState.Flag("epilogue_seen")) return;
            inst.StartCoroutine(inst.Run());
        }

        IEnumerator Run()
        {
            while (DialogueRunner.Active || CatchReveal.Showing) yield return null;
            yield return new WaitForSecondsRealtime(0.8f);
            if (group == null) Build();
            GameState.SetFlag("epilogue_seen");
            Showing = true;
            PlayerController.LockCount++;
            if (GameFlow.I != null) GameFlow.I.InMenu = true;
            var D = GameState.D;
            title.text = "Saltmoss Harbor shines again";
            int fish = 0, crabs = 0, treasures = 0;
            foreach (var id in D.discovered)
            {
                var d = Catalog.Get(id);
                if (d == null) continue;
                if (d.kind == Kind.Fish) fish++; else if (d.kind == Kind.Crab) crabs++; else if (d.kind == Kind.Treasure) treasures++;
            }
            stats.text = $"{D.day} days  ·  {fish} kinds of fish, {crabs} of crab, {treasures} treasures  ·  {D.totalSales:N0} SD sold to {D.customersServed} customers  ·  {D.donated.Count} gifts to the museum";
            line.text = "";
            hint.text = "";
            AudioDirector.I?.Jingle("jingle_story");
            for (float t = 0; t < 1f; t += Time.unscaledDeltaTime / 1.2f) { group.alpha = t; yield return null; }
            group.alpha = 1f;
            var steps = DialogueScript.Node("epilogue_tier3");
            var lines = new List<string>();
            if (steps != null) foreach (var s in steps) if (s.kind == DialogueScript.StepKind.Line) lines.Add(DialogueScript.Compile(s.text, DialogueRunner.Vars, new List<DialogueScript.Mark>()));
            if (lines.Count == 0) lines.Add("The lighthouse turns, and somewhere out past the fog, the sea turns a page.");
            foreach (var l in lines)
            {
                line.text = l;
                line.maxVisibleCharacters = 0;
                line.ForceMeshUpdate();
                int total = line.textInfo.characterCount;
                for (float v = 0; v < total; v += Time.unscaledDeltaTime * 32f)
                {
                    line.maxVisibleCharacters = (int)v;
                    if (GameInput.Confirm.WasPressedThisFrame()) break;
                    yield return null;
                }
                line.maxVisibleCharacters = total;
                hint.text = GameInput.ConfirmLabel + "  continue";
                yield return null;
                while (!GameInput.Confirm.WasPressedThisFrame()) yield return null;
                AudioDirector.UI("page_turn", 0.6f);
                hint.text = "";
            }
            for (float t = 1; t > 0f; t -= Time.unscaledDeltaTime / 0.8f) { group.alpha = t; yield return null; }
            group.alpha = 0f;
            if (GameFlow.I != null) GameFlow.I.InMenu = false;
            PlayerController.LockCount = Mathf.Max(0, PlayerController.LockCount - 1);
            Showing = false;
        }
    }
}
