using System.Collections;
using System.Collections.Generic;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace Saltmoss
{
    /// <summary>
    /// The Sally Mae's ship's radio: crackly voices from the harbour and the other boats while Pip is at sea, in a small
    /// box with the speaker's clay portrait, a typewriter crawl and their voice blips — and it never stops play.
    /// Lines come from <c>radio_*</c> dialogue nodes; a family name (radio_tern_morning) picks one of its numbered
    /// variants (radio_tern_morning_1, _2 …) at random. The radio only works aboard and gives way to conversations.
    /// </summary>
    public class Radio : MonoBehaviour
    {
        public static Radio I { get; private set; }
        public static bool Busy => I != null && I.playing;

        readonly Queue<string> queue = new Queue<string>();
        CanvasGroup group;
        RawImage portrait;
        Image nameTag;
        TextMeshProUGUI nameText, body;
        bool playing;
        AudioSource hiss;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot()
        {
            if (I != null) return;
            var go = new GameObject("Radio");
            DontDestroyOnLoad(go);
            I = go.AddComponent<Radio>();
        }

        /// <summary>Queue a radio node, or a random variant of a family. Ignored unless Pip is aboard.</summary>
        public static void Play(string nodeOrFamily)
        {
            if (I == null || string.IsNullOrEmpty(nodeOrFamily)) return;
            var boat = BoatController.I;
            if (boat == null || !boat.Aboard) return;
            string node = Resolve(nodeOrFamily);
            if (node == null) { Debug.LogWarning("[Radio] no node for " + nodeOrFamily); return; }
            if (I.queue.Count < 3) I.queue.Enqueue(node);
        }

        /// <summary>An exact node, else one of node_1, node_2 … at random.</summary>
        public static string Resolve(string name)
        {
            if (DialogueScript.Has(name)) return name;
            var found = new List<string>();
            for (int i = 1; i <= 12; i++) if (DialogueScript.Has(name + "_" + i)) found.Add(name + "_" + i);
            return found.Count > 0 ? found[Random.Range(0, found.Count)] : null;
        }

        void Build()
        {
            var c = ClayUI.Canvas("RadioCanvas", 14, transform);
            group = c.gameObject.AddComponent<CanvasGroup>();
            group.alpha = 0f;
            group.blocksRaycasts = false;
            var box = ClayUI.Panel("Box", c.transform, "panel_navy", new Vector2(1f, 1f), new Vector2(-30f, -250f), new Vector2(560f, 150f), null, new Vector2(1f, 1f));
            var frame = ClayUI.Panel("Frame", box.transform, "panel_sand", new Vector2(0f, 0.5f), new Vector2(-34f, 0f), new Vector2(150f, 150f));
            var mask = ClayUI.Panel("Mask", frame.transform, "panel_paper", new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(118f, 118f));
            mask.gameObject.AddComponent<Mask>().showMaskGraphic = true;
            portrait = ClayUI.Fill("Portrait", mask.transform, 6f).gameObject.AddComponent<RawImage>();
            portrait.raycastTarget = false;
            nameTag = ClayUI.Panel("Tag", box.transform, "tag", new Vector2(0f, 1f), new Vector2(150f, 22f), new Vector2(230f, 54f), Color.white, new Vector2(0f, 0.5f));
            nameText = ClayUI.Text("Name", nameTag.transform, "", 24f, ClayUI.Cream, TextAlignmentOptions.Center, true);
            nameText.margin = new Vector4(10, 2, 10, 8);
            var crackle = ClayUI.Text("Crackle", box.transform, "((·)) RADIO", 16f, new Color(0.85f, 0.9f, 1f, 0.65f), TextAlignmentOptions.TopRight, true);
            crackle.margin = new Vector4(0, 12, 22, 0);
            body = ClayUI.Text("Text", box.transform, "", 23f, ClayUI.Cream, TextAlignmentOptions.TopLeft);
            body.margin = new Vector4(150, 46, 24, 14);
            hiss = gameObject.AddComponent<AudioSource>();
            hiss.loop = true;
            hiss.playOnAwake = false;
            hiss.volume = 0f;
        }

        void Update()
        {
            if (playing || queue.Count == 0) return;
            if (DialogueRunner.Active) return;
            var boat = BoatController.I;
            if (boat == null || !boat.Aboard) { queue.Clear(); return; }
            StartCoroutine(PlayNode(queue.Dequeue()));
        }

        IEnumerator PlayNode(string node)
        {
            if (group == null) Build();
            playing = true;
            var steps = DialogueScript.Node(node);
            AudioDirector.UI("radio_on", 0.6f);
            var clip = AudioDirector.Bank != null ? AudioDirector.Bank.Get("radio_static") : null;
            if (clip != null) { hiss.clip = clip; hiss.volume = 0.12f * Settings.Sfx; hiss.Play(); }
            for (float t = 0; t < 1f; t += Time.unscaledDeltaTime / 0.2f) { group.alpha = t; yield return null; }
            group.alpha = 1f;
            if (steps != null)
                foreach (var s in steps)
                {
                    if (s.kind == DialogueScript.StepKind.Command && s.cmd == "wait" && s.args.Length > 0)
                    {
                        float.TryParse(s.args[0], System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out var w);
                        yield return new WaitForSecondsRealtime(w);
                        continue;
                    }
                    if (s.kind != DialogueScript.StepKind.Line) continue;
                    yield return Line(s);
                    // a conversation on deck takes over; the rest of this call is lost to static
                    if (DialogueRunner.Active) break;
                }
            for (float t = 1; t > 0f; t -= Time.unscaledDeltaTime / 0.25f) { group.alpha = t; yield return null; }
            group.alpha = 0f;
            hiss.Stop();
            AudioDirector.UI("radio_off", 0.5f);
            if (!DialogueRunner.Active) PortraitStage.I?.Hide();
            playing = false;
        }

        IEnumerator Line(DialogueScript.Step s)
        {
            var member = Cast.Get(s.speaker);
            bool narr = s.speaker == "narrator";
            nameText.text = narr ? "" : member.name;
            nameTag.color = member.tag;
            nameTag.gameObject.SetActive(!narr);
            var stage = PortraitStage.Ensure();
            if (!narr && !DialogueRunner.Active)
            {
                stage.Show(s.speaker);
                stage.Face(s.speaker).expression = FaceRig.Parse(s.expr);
                portrait.texture = stage.Texture;
            }
            portrait.transform.parent.parent.gameObject.SetActive(!narr);
            var marks = new List<DialogueScript.Mark>();
            body.text = DialogueScript.Compile(s.text, DialogueRunner.Vars, marks);
            body.ForceMeshUpdate();
            int total = body.textInfo.characterCount;
            body.maxVisibleCharacters = 0;
            var anim = narr ? null : stage.Anim(s.speaker);
            if (anim != null) anim.talking = true;
            float acc = 0f;
            int vis = 0;
            while (vis < total)
            {
                acc += Time.unscaledDeltaTime * 30f * Settings.TextSpeed;
                while (acc >= 1f && vis < total)
                {
                    acc -= 1f;
                    char ch = body.textInfo.characterInfo[vis].character;
                    vis++;
                    if (char.IsLetter(ch) && !narr && VoiceBlips.I != null && VoiceBlips.I.Speak(member.voice, ch))
                        stage.Face(s.speaker)?.Syllable(ch, 0.6f);
                    else if (ch == '.' || ch == '!' || ch == '?') acc -= 6f;
                }
                body.maxVisibleCharacters = vis;
                if (DialogueRunner.Active) yield break;
                yield return null;
            }
            if (anim != null) anim.talking = false;
            yield return new WaitForSecondsRealtime(1.4f + total * 0.025f);
        }
    }

    /// <summary>
    /// Barks: one-line speech bubbles over someone's head (the crew on deck, Tern on the pier, regulars at the counter),
    /// drawn at random from the lines of <c>bark_*</c> dialogue nodes, with a mumble in their voice.
    /// </summary>
    public static class Barks
    {
        static readonly Dictionary<string, List<DialogueScript.Step>> cache = new Dictionary<string, List<DialogueScript.Step>>();

        /// <summary>All lines of bark_&lt;family&gt; and its numbered variants.</summary>
        static List<DialogueScript.Step> Lines(string family)
        {
            if (!family.StartsWith("bark_")) family = "bark_" + family;
            if (cache.TryGetValue(family, out var l)) return l;
            l = new List<DialogueScript.Step>();
            var names = new List<string> { family };
            for (int i = 1; i <= 12; i++) names.Add(family + "_" + i);
            foreach (var name in names)
            {
                var steps = DialogueScript.Node(name);
                if (steps == null) continue;
                foreach (var s in steps) if (s.kind == DialogueScript.StepKind.Line) l.Add(s);
            }
            cache[family] = l;
            return l;
        }

        public static bool Has(string family) => Lines(family).Count > 0;

        /// <summary>Say a random line of a family above <paramref name="who"/>. Returns the text, or null.</summary>
        public static string Say(string family, Transform who, float height, string voice = null, float seconds = 3.2f, string title = null)
        {
            var lines = Lines(family);
            if (lines.Count == 0 || who == null) return null;
            var s = lines[Random.Range(0, lines.Count)];
            string text = DialogueScript.Compile(s.text, DialogueRunner.Vars, new List<DialogueScript.Mark>());
            BubbleText.Speech(title != null ? $"<b>{title}:</b> {text}" : text, who, Vector3.up * height, seconds);
            VoiceBlips.I?.Mumble(voice ?? Cast.Get(s.speaker).voice);
            return text;
        }
    }
}
