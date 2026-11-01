using System;
using System.Collections.Generic;
using UnityEngine;

namespace Saltmoss
{
    /// <summary>
    /// Scenes the game starts by itself rather than from a hub (the Big Blow's aftermath, Lantern Night's release,
    /// arriving at a place past the fog): queued with a readiness test and played at the next quiet moment — no other
    /// dialogue, menu, catch reveal or title card on screen and Pip free to move.
    /// </summary>
    public class Scenes : MonoBehaviour
    {
        class Pending
        {
            public string node, partner;
            public Func<bool> ready, wanted;
            public Action before, after;
        }

        static readonly List<Pending> queue = new List<Pending>();
        static Scenes inst;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot()
        {
            if (inst != null) return;
            var go = new GameObject("Scenes");
            DontDestroyOnLoad(go);
            inst = go.AddComponent<Scenes>();
        }

        /// <summary>
        /// Play <paramref name="node"/> when <paramref name="ready"/> says so (once; re-queueing is ignored). If
        /// <paramref name="wanted"/> turns false first (a hub played the scene already), it's dropped.
        /// </summary>
        public static void Queue(string node, string partner = null, Func<bool> ready = null, Action before = null, Action after = null, Func<bool> wanted = null)
        {
            if (Queued(node) || !DialogueScript.Has(node)) return;
            queue.Add(new Pending { node = node, partner = partner, ready = ready, before = before, after = after, wanted = wanted });
        }

        public static bool Queued(string node) => queue.Exists(p => p.node == node);

        public static void Cancel(string node) => queue.RemoveAll(p => p.node == node);

        /// <summary>Nothing else is happening: a scene may start now.</summary>
        public static bool Quiet => !DialogueRunner.Active && !PlayerController.Locked && !TitleScreen.Showing && !CatchReveal.Showing
                                    && !EpilogueCard.Showing && (GameFlow.I == null || !GameFlow.I.InMenu);

        void Update()
        {
            if (queue.Count == 0 || !Quiet) return;
            for (int i = 0; i < queue.Count; i++)
            {
                var p = queue[i];
                bool ok;
                if (p.wanted != null && !p.wanted()) { queue.RemoveAt(i--); continue; }
                try { ok = p.ready == null || p.ready(); }
                catch (Exception e) { Debug.LogException(e); ok = false; }
                if (!ok) continue;
                queue.RemoveAt(i);
                p.before?.Invoke();
                DialogueRunner.Play(p.node, p.partner, p.after);
                return;
            }
        }
    }
}
