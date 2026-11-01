using System.Collections.Generic;
using UnityEngine;

namespace Saltmoss
{
    /// <summary>Who's who: display names, name-tag colours, voices, models and portrait framing.</summary>
    public class CastMember
    {
        public string id, name, model, voice;
        public Color tag;
        public Color backdrop;
        public float personality = 1f;
        public float portraitDistance = 1.0f;   // multiplier on the bust framing distance
    }

    public static class Cast
    {
        static Color C(string hex) { ColorUtility.TryParseHtmlString(hex, out var c); return c; }

        public static readonly Dictionary<string, CastMember> All = new Dictionary<string, CastMember>
        {
            ["pip"] = new CastMember { id = "pip", name = "Pip", model = "chars/pip", voice = "pip", tag = C("#e0a52a"), backdrop = C("#f3d98a"), personality = 1.1f },
            ["walter"] = new CastMember { id = "walter", name = "Walter", model = "chars/walter", voice = "walter", tag = C("#2f3d5c"), backdrop = C("#9db3c9"), personality = 0.8f, portraitDistance = 1.15f },
            ["nell"] = new CastMember { id = "nell", name = "Nell", model = "chars/nell", voice = "nell", tag = C("#3f7f7c"), backdrop = C("#a9d1c6"), personality = 1.2f },
            ["marge"] = new CastMember { id = "marge", name = "Marge", model = "chars/marge", voice = "marge", tag = C("#7a4f8f"), backdrop = C("#d3bfe0"), personality = 1f, portraitDistance = 1.1f },
            ["inkwell"] = new CastMember { id = "inkwell", name = "Professor Inkwell", model = "chars/inkwell", voice = "inkwell", tag = C("#8a3b5c"), backdrop = C("#e3b9c6"), personality = 1f, portraitDistance = 1.1f },
            ["shelby"] = new CastMember { id = "shelby", name = "Shelby", model = "chars/shelby", voice = "shelby", tag = C("#d0612f"), backdrop = C("#f6c9a6"), personality = 1.4f },
            ["tern"] = new CastMember { id = "tern", name = "Captain Tern", model = "chars/tern", voice = "tern", tag = C("#27405f"), backdrop = C("#b9c7d8"), personality = 0.7f, portraitDistance = 1.05f },
            ["gus"] = new CastMember { id = "gus", name = "Gus", model = "chars/gus", voice = "gus", tag = C("#9a7428"), backdrop = C("#efdcae"), personality = 0.6f, portraitDistance = 1.15f },
            ["eider"] = new CastMember { id = "eider", name = "Old Mother Eider", model = "chars/eider", voice = "eider", tag = C("#6b5a3a"), backdrop = C("#e2d4b8"), personality = 0.9f, portraitDistance = 1.1f },
            ["rosa"] = new CastMember { id = "rosa", name = "Rosa", model = "chars/rosa", voice = "rosa", tag = C("#a4553a"), backdrop = C("#f1c9b0"), personality = 1.3f },
            ["rollo"] = new CastMember { id = "rollo", name = "Rollo", model = "chars/rollo", voice = "rollo", tag = C("#4f6f3a"), backdrop = C("#cfe0b4"), personality = 1.3f },
            ["queen"] = new CastMember { id = "queen", name = "The Queen of the Grey Sea", model = "chars/queen", voice = "queen", tag = C("#5b4a8a"), backdrop = C("#c8bde6"), personality = 0.4f, portraitDistance = 2.5f },
            ["gull"] = new CastMember { id = "gull", name = "Customer", model = "chars/cust_gull", voice = "gull", tag = C("#7d8c99"), backdrop = C("#dfe6ec") },
            ["crab"] = new CastMember { id = "crab", name = "Customer", model = "chars/cust_crab", voice = "crab", tag = C("#b8432f"), backdrop = C("#f2c5b8") },
            ["seal"] = new CastMember { id = "seal", name = "Customer", model = "chars/cust_seal", voice = "seal", tag = C("#5d6670"), backdrop = C("#cfd6dc") },
        };

        public static CastMember Get(string id) => id != null && All.TryGetValue(id, out var c) ? c : All["pip"];
    }
}
