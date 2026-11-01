using System.Collections.Generic;
using UnityEngine;

namespace Saltmoss
{
    public enum Kind { Fish, Crab, Treasure, Junk, Keepsake }
    /// <summary>Fishing grounds: the three rings round the harbour mouth, then the places past the fog.</summary>
    public enum Zone { Shallows = 0, Kelp = 1, Deep = 2, Skerry = 3, Cathedral = 4, Ice = 5 }
    public enum ShadowSize { Tiny, Small, Medium, Large, Huge, Long }

    [System.Flags]
    public enum ZoneMask { Shallows = 1, Kelp = 2, Deep = 4, All = 7, Beach = 8, Skerry = 16, Cathedral = 32, Ice = 64 }

    /// <summary>Everything that can be caught, hauled or dredged — with prices, where/when it turns up, and its lines.</summary>
    public class ItemDef
    {
        public string id, name, model;
        public Kind kind;
        public ZoneMask zones;
        public int price;
        public float weight;          // relative spawn weight within its zones
        public ShadowSize shadow;
        public bool night, day = true, storm, rare, legendary;
        public string caught;          // "You caught a …!" quip
        public string lore;            // Professor Inkwell's museum line
        public Color tint = Color.white;

        public bool Sellable => kind == Kind.Fish || kind == Kind.Crab;
        public bool Donatable => kind != Kind.Junk && kind != Kind.Keepsake;
    }

    public static class Catalog
    {
        public static readonly List<ItemDef> All = new List<ItemDef>();
        static readonly Dictionary<string, ItemDef> map = new Dictionary<string, ItemDef>();

        static ItemDef Add(ItemDef d)
        {
            if (d.model == null) d.model = (d.kind == Kind.Fish ? "fish/" : d.kind == Kind.Crab ? "crabs/" : d.kind == Kind.Treasure ? "treasure/" : d.kind == Kind.Keepsake ? "keepsake/" : "junk/") + d.id;
            All.Add(d);
            map[d.id] = d;
            return d;
        }

        public static ItemDef Get(string id) => id != null && map.TryGetValue(id, out var d) ? d : null;

        public static IEnumerable<ItemDef> OfKind(Kind k)
        {
            foreach (var d in All) if (d.kind == k) yield return d;
        }

        static Catalog()
        {
            const ZoneMask S = ZoneMask.Shallows, K = ZoneMask.Kelp, D = ZoneMask.Deep, B = ZoneMask.Beach;
            const ZoneMask SK = ZoneMask.Skerry, CA = ZoneMask.Cathedral, IC = ZoneMask.Ice;
            // ---------------------------------------------------------------- fish
            Add(new ItemDef { id = "herring", name = "Herring", kind = Kind.Fish, zones = S | K, price = 12, weight = 10, shadow = ShadowSize.Small,
                caught = "A herring! Silver as Gran's teaspoons.", lore = "Herring travel in schools so big they once paid this harbour's wages. Every one of these little fellows was a coin to someone." });
            Add(new ItemDef { id = "smelt", name = "Smelt", kind = Kind.Fish, zones = S, price = 10, weight = 8, shadow = ShadowSize.Tiny,
                caught = "A smelt! It smells a bit like cucumber. Odd.", lore = "Fresh smelt really do smell of cucumber. Nobody knows why. I have written three letters to the fish about it." });
            Add(new ItemDef { id = "mackerel", name = "Mackerel", kind = Kind.Fish, zones = S | K, price = 18, weight = 8, shadow = ShadowSize.Small,
                caught = "A mackerel! Stripy, speedy and very pleased with itself.", lore = "Mackerel never stop swimming. Not once. I find that exhausting just to say." });
            Add(new ItemDef { id = "flounder", name = "Flounder", kind = Kind.Fish, zones = S, price = 30, weight = 5, shadow = ShadowSize.Medium,
                caught = "A flounder! Both eyes on one side, like it's sharing a secret.", lore = "A young flounder swims upright, then one eye wanders over the top of its head. Growing up is strange for everyone." });
            Add(new ItemDef { id = "cod", name = "Cod", kind = Kind.Fish, zones = S | K | SK, price = 45, weight = 5, shadow = ShadowSize.Medium,
                caught = "A cod! It has a little chin whisker. Distinguished.", lore = "The cod's chin barbel tastes the seabed. Imagine licking the floor for a living, and being proud of it." });
            Add(new ItemDef { id = "salmon", name = "Salmon", kind = Kind.Fish, zones = K, price = 70, weight = 5, shadow = ShadowSize.Large,
                caught = "A salmon! It looks like it has somewhere very important to be.", lore = "Salmon remember the stream they hatched in and swim home years later. I can't remember where I put my monocle." });
            Add(new ItemDef { id = "rockfish", name = "Rockfish", kind = Kind.Fish, zones = K | CA, price = 55, weight = 5, shadow = ShadowSize.Medium,
                caught = "A rockfish! Spiny, orange and grumpy about it.", lore = "Some rockfish live past two hundred years. This one may well be older than the harbour. Do be polite." });
            Add(new ItemDef { id = "lingcod", name = "Lingcod", kind = Kind.Fish, zones = K | D | SK, price = 90, weight = 3, shadow = ShadowSize.Large,
                caught = "A lingcod! All mouth and mottles.", lore = "Neither a ling nor a cod, the lingcod is a greenling with an identity problem and an enormous appetite." });
            Add(new ItemDef { id = "halibut", name = "Halibut", kind = Kind.Fish, zones = K | D | SK, price = 140, weight = 2, shadow = ShadowSize.Huge,
                caught = "A halibut! It's the size of a door. A whole door!", lore = "Halibut can grow bigger than a walrus. Walter insists this is not true. Walter has not met the large ones." });
            Add(new ItemDef { id = "wolf_eel", name = "Wolf Eel", kind = Kind.Fish, zones = K | CA, price = 120, weight = 2, shadow = ShadowSize.Long,
                caught = "A wolf eel! Face only a mother could love. And I love it.", lore = "Wolf eels pair for life and share a cosy den. Under that frightful face beats a very domestic heart." });
            Add(new ItemDef { id = "sablefish", name = "Sablefish", kind = Kind.Fish, zones = D, price = 110, weight = 4, shadow = ShadowSize.Medium,
                caught = "A sablefish! Black velvet, buttery and fancy.", lore = "Also called black cod, though it is no cod. Chefs in faraway cities pay a fortune for its buttery flesh." });
            Add(new ItemDef { id = "lumpsucker", name = "Lumpsucker", kind = Kind.Fish, zones = D | IC, price = 160, weight = 2, shadow = ShadowSize.Small,
                caught = "A lumpsucker! A tiny round bouncy ball of a fish! Oh, I could cry.", lore = "The lumpsucker clings to rocks with a sucker on its belly. A small, round, stubborn little marvel." });
            Add(new ItemDef { id = "ratfish", name = "Ratfish", kind = Kind.Fish, zones = D, price = 150, weight = 2, shadow = ShadowSize.Medium, night = true,
                caught = "A ratfish! Big green eyes like a ghost's lantern.", lore = "Ratfish are cousins of the sharks, older than the dinosaurs. Those great eyes glow green in the dark. Spooky and sweet." });
            Add(new ItemDef { id = "anglerfish", name = "Anglerfish", kind = Kind.Fish, zones = D, price = 260, weight = 1, shadow = ShadowSize.Large, night = true, rare = true,
                caught = "An anglerfish! It brought its own lamp. How thoughtful.", lore = "In the black deep, the anglerfish dangles a glowing lure. Every light down there is a promise, and not all promises are kind." });
            Add(new ItemDef { id = "sunfish", name = "Ocean Sunfish", kind = Kind.Fish, zones = K | D | CA, price = 600, weight = 0.4f, shadow = ShadowSize.Huge, rare = true,
                caught = "An ocean sunfish! It's mostly face! A great, flat, puzzled face!", lore = "The mola basks at the surface to warm up after deep dives. It looks like a fish that forgot to finish being made. I adore it." });
            Add(new ItemDef { id = "oarfish", name = "Oarfish", kind = Kind.Fish, zones = D, price = 1200, weight = 0.15f, shadow = ShadowSize.Long, storm = true, legendary = true,
                caught = "THE OARFISH! The sea serpent of the old stories! Gran won't believe— well. Gran would believe it.", lore = "Sailors once took the oarfish for a sea serpent. It is said to rise only when the sea is angry. You have brought me a legend, Pip." });
            // ---------------------------------------------------------------- crabs (crab pots)
            Add(new ItemDef { id = "dungeness", name = "Dungeness Crab", kind = Kind.Crab, zones = S | K | SK, price = 40, weight = 10,
                caught = "A Dungeness crab! Sweet as anything and twice as pinchy.", lore = "The Dungeness crab is the pride of every chowder pot from here to the cape. Handle with respect, and from behind." });
            Add(new ItemDef { id = "sea_urchin", name = "Sea Urchin", kind = Kind.Crab, zones = S | K | D | CA, price = 25, weight = 5,
                caught = "A sea urchin! A pincushion that walks.", lore = "Urchins mow the kelp forests with five little teeth. A garden needs its gardeners, even spiky ones." });
            Add(new ItemDef { id = "snow_crab", name = "Snow Crab", kind = Kind.Crab, zones = K | D | SK | IC, price = 60, weight = 8,
                caught = "A snow crab! All legs, like a spider wearing stilts.", lore = "Snow crabs gather in their thousands on the cold seabed. Their long legs are the sweetest part, I'm told." });
            Add(new ItemDef { id = "red_king", name = "Red King Crab", kind = Kind.Crab, zones = D | IC, price = 150, weight = 6,
                caught = "A red king crab! A real king! Bow, everyone!", lore = "The king crab of the cold north. Crews have braved the worst seas in the world for these spiny monarchs." });
            Add(new ItemDef { id = "golden_king", name = "Golden King Crab", kind = Kind.Crab, zones = D | IC, price = 400, weight = 1, rare = true,
                caught = "A GOLDEN king crab! It practically glows!", lore = "Golden king crabs live deeper than their red cousins. A crew that hauls one is a crew with luck to spare." });
            // ---------------------------------------------------------------- treasures (dredge)
            Add(new ItemDef { id = "sea_glass", name = "Sea Glass", kind = Kind.Treasure, zones = S | K | D | B | SK, price = 20, weight = 12,
                caught = "Sea glass! Frosted little jewels. Shelby will flip.", lore = "Broken bottles tumbled smooth by a hundred years of tide. The sea takes our litter and gives back jewels. Generous, really." });
            Add(new ItemDef { id = "message_bottle", name = "Message in a Bottle", kind = Kind.Treasure, zones = S | K | B, price = 60, weight = 6,
                caught = "A message in a bottle! Someone wrote to the sea, and the sea wrote back to me.", lore = "'To whoever finds this: I hope your nets are full and your boots are dry.' What a lovely thing to send into the world." });
            Add(new ItemDef { id = "brass_compass", name = "Brass Compass", kind = Kind.Treasure, zones = S | K, price = 90, weight = 5,
                caught = "A brass compass! The needle still points home.", lore = "A ship's compass, gimballed so it reads true however the deck rolls. It still points north. Some things simply know their way." });
            Add(new ItemDef { id = "pocket_watch", name = "Pocket Watch", kind = Kind.Treasure, zones = S | K, price = 110, weight = 4,
                caught = "A pocket watch! Stopped at ten past four. I wonder what happened then.", lore = "Stopped at ten past four, forever. Tea time, I suspect. A fine time to stop, if one must." });
            Add(new ItemDef { id = "ship_bell", name = "Ship's Bell", kind = Kind.Treasure, zones = K | D | SK, price = 140, weight = 4,
                caught = "A ship's bell! Ding! Oh, it still rings!", lore = "Every ship's bell is cast with her name. This one says 'MARIGOLD, 1889'. She has come home to a harbour, at last." });
            Add(new ItemDef { id = "spyglass", name = "Spyglass", kind = Kind.Treasure, zones = K, price = 100, weight = 4,
                caught = "A spyglass! Now I can see… the inside of a spyglass. Needs a polish.", lore = "A brass telescope that once watched for storms and sweethearts. I'll give the lenses a good clean." });
            Add(new ItemDef { id = "ammonite", name = "Ammonite", kind = Kind.Treasure, zones = K | D | CA, price = 120, weight = 4,
                caught = "An ammonite! A seashell older than old!", lore = "The ammonite swam these seas long before fish had faces worth mentioning. Its spiral is a perfect little clock of growth." });
            Add(new ItemDef { id = "pearl", name = "Giant Pearl", kind = Kind.Treasure, zones = K | D | CA, price = 300, weight = 2, rare = true,
                caught = "A giant pearl! It's like holding the moon.", lore = "An oyster makes a pearl by wrapping an annoyance in beauty, layer upon layer. There's a lesson in that for all of us." });
            Add(new ItemDef { id = "gold_doubloon", name = "Gold Doubloons", kind = Kind.Treasure, zones = K | D, price = 250, weight = 2,
                caught = "Gold doubloons! Pirates! There were PIRATES!", lore = "Spanish gold, two centuries under the waves. How it reached our cold northern sea is a mystery I intend to enjoy for years." });
            Add(new ItemDef { id = "diving_helmet", name = "Diving Helmet", kind = Kind.Treasure, zones = K | D, price = 220, weight = 2,
                caught = "A diving helmet! Hello? Anyone in there? …No. Good.", lore = "Brass and glass, bolted to a canvas suit. The divers who wore these walked the seabed on lead boots. Brave, brave souls." });
            Add(new ItemDef { id = "megalodon_tooth", name = "Megalodon Tooth", kind = Kind.Treasure, zones = D, price = 260, weight = 2,
                caught = "A megalodon tooth! It's as big as my head! Bigger!", lore = "The tooth of a shark the size of a fishing boat. Gone for millions of years, thank goodness. Its smile must have been something." });
            Add(new ItemDef { id = "grand_conch", name = "Grand Conch", kind = Kind.Treasure, zones = K | D | CA, price = 200, weight = 2,
                caught = "A grand conch! It's big enough to live in! Oh — Shelby!", lore = "Hold it to your ear and you'll hear the sea. Hold it to a hermit crab and you may hear 'MINE!'" });
            Add(new ItemDef { id = "figurehead", name = "Figurehead", kind = Kind.Treasure, zones = D | IC, price = 350, weight = 1, rare = true,
                caught = "A figurehead! A carved mermaid, a bit chipped and very dignified.", lore = "Sailors believed the figurehead's eyes found the way through fog. She has the look of someone who has seen a great deal and forgiven most of it." });
            Add(new ItemDef { id = "porcelain_teapot", name = "Porcelain Teapot", kind = Kind.Treasure, zones = S | K, price = 130, weight = 3,
                caught = "A teapot! Not a single chip! Who drops a teapot in the ocean?", lore = "Blue willow pattern, not a crack on it. Somewhere, someone has been missing their tea for a hundred years. I shall make one in its honour." });
            Add(new ItemDef { id = "ship_lantern", name = "Ship's Lantern", kind = Kind.Treasure, zones = K | D, price = 160, weight = 3,
                caught = "A ship's lantern! Still has a bit of oil in it.", lore = "Red to port, green to starboard. This lantern kept a ship from harm on many a dark night. Let it rest in a lit room now." });
            Add(new ItemDef { id = "sextant", name = "Sextant", kind = Kind.Treasure, zones = D | IC, price = 240, weight = 2,
                caught = "A sextant! For measuring stars. Or for looking clever.", lore = "With a sextant and the noon sun, a navigator could find her place on the whole round world. I still get lost in the museum." });
            Add(new ItemDef { id = "music_box", name = "Music Box", kind = Kind.Treasure, zones = K | D, price = 280, weight = 1, rare = true,
                caught = "A music box! It still plays… a little sea shanty!", lore = "It plays the old Saltmoss shanty. Your gran used to hum it on the pier, you know. Fancy that, after all these years." });
            Add(new ItemDef { id = "ship_in_bottle", name = "Ship in a Bottle", kind = Kind.Treasure, zones = S | K, price = 180, weight = 2,
                caught = "A ship in a bottle, in the sea, in my net! It's bottles all the way down!", lore = "Built with tweezers and patience on long voyages. A tiny ship that never sank, inside the sea that sank so many." });
            Add(new ItemDef { id = "sunken_crown", name = "Sunken Crown", kind = Kind.Treasure, zones = D, price = 800, weight = 0f, rare = true, legendary = true,
                caught = "A CROWN! A real crown! With seaweed on it! I'm a QUEEN of the SEA!", lore = "The lost crown of the Queen of the Grey Sea, from the old tale. I always said it was true. Well — I said it quietly." });
            Add(new ItemDef { id = "treasure_chest", name = "Treasure Chest", kind = Kind.Treasure, zones = D, price = 600, weight = 0.5f, rare = true,
                caught = "A TREASURE CHEST! Full of— well, full of sand mostly, but ALSO TREASURE!", lore = "Every child who ever played pirates dreamed of this exact moment, Pip. You've done it for all of them." });
            // ---------------------------------------------------------------- junk
            Add(new ItemDef { id = "old_boot", name = "Old Boot", kind = Kind.Junk, zones = S | K | D, price = 2, weight = 6,
                caught = "An old boot. A crab was living in it. Sorry, crab.", lore = "" });
            Add(new ItemDef { id = "tin_can", name = "Tin Can", kind = Kind.Junk, zones = S | K | D, price = 2, weight = 6,
                caught = "A tin can. 'Grandma Gull's Pickled Herring'. Tasty once, probably.", lore = "" });
            Add(new ItemDef { id = "tangled_net", name = "Tangled Net", kind = Kind.Junk, zones = S | K | D, price = 3, weight = 5,
                caught = "A tangled old net. Better in my hold than wrapped round a seal.", lore = "" });

            // ---------------------------------------------------------------- beach finds (beachcombing)
            Add(new ItemDef { id = "cowrie", name = "Cowrie Shell", kind = Kind.Treasure, zones = B, price = 25, weight = 8,
                caught = "A cowrie shell! Glossy as a boiled sweet.", lore = "Cowries were once money in half the ports of the world. This one has clearly been saving up." });
            Add(new ItemDef { id = "scallop", name = "Scallop Shell", kind = Kind.Treasure, zones = B, price = 15, weight = 10,
                caught = "A scallop shell! A little pink fan.", lore = "A live scallop has dozens of tiny blue eyes along its edge. It sees you coming. It has opinions." });
            Add(new ItemDef { id = "sugar_starfish", name = "Sugar Starfish", kind = Kind.Treasure, zones = B, price = 30, weight = 7,
                caught = "A sugar starfish! It looks like it's been dipped in frosting.", lore = "Starfish have no brain at all, and yet they never get lost. I find that encouraging and slightly insulting." });
            Add(new ItemDef { id = "sea_bean", name = "Sea Bean", kind = Kind.Treasure, zones = B, price = 45, weight = 4,
                caught = "A sea bean! A shiny seed that sailed here all by itself.", lore = "A seed from a tropical vine, carried across the whole ocean by the currents. Sailors kept them for luck. It certainly had a lucky trip." });
            Add(new ItemDef { id = "mermaid_purse", name = "Mermaid's Purse", kind = Kind.Treasure, zones = B, price = 35, weight = 5,
                caught = "A mermaid's purse! Curly horns, no money inside.", lore = "The egg case of a skate. The little one inside hatched long ago and swam off without so much as a thank-you note." });
            Add(new ItemDef { id = "driftwood_seahorse", name = "Driftwood Seahorse", kind = Kind.Treasure, zones = B, price = 90, weight = 1, rare = true,
                caught = "A seahorse carved from driftwood! Somebody made this with love.", lore = "Whittled by a patient sailor and lost overboard, I expect. The sea kept it safe and gave it back smoother than it was taken." });
            // ---------------------------------------------------------------- Skerry Point
            Add(new ItemDef { id = "john_dory", name = "John Dory", kind = Kind.Fish, zones = SK, price = 85, weight = 5, shadow = ShadowSize.Medium,
                caught = "A John Dory! It's got a thumbprint on its side, like someone checked it was done.", lore = "Legend says the spot is a saint's thumbprint. The fish says nothing; it's too busy being flat and dignified." });
            Add(new ItemDef { id = "gurnard", name = "Red Gurnard", kind = Kind.Fish, zones = SK, price = 60, weight = 6, shadow = ShadowSize.Medium,
                caught = "A gurnard! It walks on its fins! And it grunts!", lore = "Gurnards stroll along the seabed on three little finger-fins and grumble to each other. Very sociable fish. Very grumbly." });
            Add(new ItemDef { id = "pollock", name = "Pollock", kind = Kind.Fish, zones = SK, price = 40, weight = 8, shadow = ShadowSize.Medium,
                caught = "A pollock! A sensible, hard-working fish.", lore = "The pollock is the cod's quieter cousin. Never boasts, never sulks, always turns up. We could all learn from the pollock." });
            Add(new ItemDef { id = "velvet_crab", name = "Velvet Swimming Crab", kind = Kind.Crab, zones = SK, price = 70, weight = 8,
                caught = "A velvet crab! Soft as a jacket, and very cross about it.", lore = "Velvet crabs swim with paddle legs and fight with everything else. Those red eyes are not for show." });
            Add(new ItemDef { id = "marigold_log", name = "Marigold's Logbook", kind = Kind.Treasure, zones = SK, price = 300, weight = 0,
                caught = "A logbook! It says MARIGOLD, 1889 on the cover!", lore = "The Marigold's own log, a hundred and thirty years under Skerry Point. Her last entry mentions a crown glimpsed beneath the northern arches. Gracious." });
            Add(new ItemDef { id = "lighthouse_prism", name = "Lighthouse Prism", kind = Kind.Treasure, zones = SK, price = 220, weight = 3,
                caught = "A lighthouse prism! It throws little rainbows everywhere.", lore = "A ring from an old lighthouse lens. A light behind glass like this can be seen thirty miles out. It turns a candle into a promise." });
            Add(new ItemDef { id = "brass_foghorn", name = "Brass Fog Horn", kind = Kind.Treasure, zones = SK, price = 160, weight = 4,
                caught = "A fog horn! HOOONK! …Oh, it still works.", lore = "When the fog came down, a keeper would pump one of these for hours. Gus tells me his arms still remember the rhythm." });
            // ---------------------------------------------------------------- the Kelp Cathedral
            Add(new ItemDef { id = "kelp_greenling", name = "Kelp Greenling", kind = Kind.Fish, zones = CA, price = 65, weight = 6, shadow = ShadowSize.Medium,
                caught = "A kelp greenling! Spotted like a ladybird that went swimming.", lore = "The males guard the eggs and change colour to show off. A proud father in a party shirt." });
            Add(new ItemDef { id = "garibaldi", name = "Garibaldi", kind = Kind.Fish, zones = CA, price = 95, weight = 4, shadow = ShadowSize.Small,
                caught = "A garibaldi! It's SO orange. It's the orangest thing I've ever held.", lore = "The garibaldi tends a little garden of red algae and chases off anything that comes near. Bright, bossy and house-proud." });
            Add(new ItemDef { id = "opah", name = "Opah", kind = Kind.Fish, zones = CA, price = 380, weight = 0.6f, shadow = ShadowSize.Huge, rare = true,
                caught = "An opah! A great round moon of a fish! It's warm!", lore = "The opah is the only fish that keeps its whole body warm, like we do. A moonfish with a hot water bottle for a heart." });
            Add(new ItemDef { id = "decorator_crab", name = "Decorator Crab", kind = Kind.Crab, zones = CA, price = 90, weight = 6,
                caught = "A decorator crab! It's wearing a little hat made of seaweed!", lore = "It glues sponges and kelp to its shell to hide, then redecorates whenever it moves house. A crab after my own heart." });
            Add(new ItemDef { id = "mermaid_comb", name = "Mermaid's Comb", kind = Kind.Treasure, zones = CA, price = 240, weight = 2,
                caught = "A mermaid's comb! Somebody's very tidy hair is very far away.", lore = "Mother-of-pearl, carved with a scallop crest. Every sailor's tale has a comb like this in it. Now so does ours." });
            Add(new ItemDef { id = "scrimshaw", name = "Scrimshaw Tooth", kind = Kind.Treasure, zones = CA, price = 260, weight = 2,
                caught = "A carved tooth! There's a tiny ship on it, sailing home.", lore = "Sailors scratched pictures into whale teeth on long voyages and rubbed soot into the lines. This one is of a ship coming home. They always are." });
            Add(new ItemDef { id = "eider_locket", name = "Eider's Locket", kind = Kind.Treasure, zones = CA, price = 150, weight = 0,
                caught = "A little silver locket! There's a picture inside…", lore = "" });
            // ---------------------------------------------------------------- the Ice Shelf
            Add(new ItemDef { id = "arctic_char", name = "Arctic Char", kind = Kind.Fish, zones = IC, price = 120, weight = 5, shadow = ShadowSize.Medium,
                caught = "An arctic char! Red tummy, cold nose.", lore = "The most northerly freshwater fish in the world wanders down to the ice to visit the sea. A tourist, like us." });
            Add(new ItemDef { id = "icefish", name = "Crocodile Icefish", kind = Kind.Fish, zones = IC, price = 200, weight = 3, shadow = ShadowSize.Long,
                caught = "An icefish! I can see right through it! It's like a ghost made of jelly!", lore = "Its blood is clear as water: no red at all. It lives where the sea is colder than ice and simply refuses to freeze. Remarkable stubbornness." });
            Add(new ItemDef { id = "snailfish", name = "Snailfish", kind = Kind.Fish, zones = IC, price = 170, weight = 3, shadow = ShadowSize.Small,
                caught = "A snailfish! A soft pink tadpole of a fish!", lore = "Snailfish live deeper than almost any fish, and they're made mostly of jelly. The deep sea is full of very soft, very brave things." });
            Add(new ItemDef { id = "blue_king", name = "Blue King Crab", kind = Kind.Crab, zones = IC, price = 260, weight = 5,
                caught = "A blue king crab! The colour of a cold morning!", lore = "The blue king is rarer than the red and grumpier than both. A crown worth hauling through the ice for." });
            Add(new ItemDef { id = "frozen_lantern", name = "Frozen Lantern", kind = Kind.Treasure, zones = IC, price = 280, weight = 2,
                caught = "A lantern frozen in ice! It looks like it's still lit inside.", lore = "Whoever lit it, the ice kept the moment. I shall let it thaw slowly, and see if anything else comes out of the past." });
            Add(new ItemDef { id = "narwhal_tusk", name = "Narwhal Tusk", kind = Kind.Treasure, zones = IC, price = 480, weight = 0.8f, rare = true,
                caught = "A narwhal tusk! It's a unicorn's horn! It's a SEA unicorn!", lore = "It is really a tooth, grown long and spiralled. Sailors sold them as unicorn horns for a king's ransom. I shan't tell the unicorns." });
            Add(new ItemDef { id = "queens_pearl", name = "The Queen's Pearl", kind = Kind.Treasure, zones = IC, price = 2000, weight = 0, legendary = true,
                caught = "The Queen's Pearl. It's warm, and it hums like the sea in a shell.", lore = "A gift from the Queen of the Grey Sea herself, for bringing her crown home. I am not crying. It's the humidity in the hull." });
            // ---------------------------------------------------------------- keepsakes (kept, never sold or donated)
            Add(new ItemDef { id = "gran_marker", name = "Gran's String Marker", kind = Kind.Keepsake, price = 0, weight = 0,
                caught = "Gran's string marker. S.M., carved by her own beak.", lore = "" });
            Add(new ItemDef { id = "gran_chart", name = "Gran's Chart", kind = Kind.Keepsake, price = 0, weight = 0,
                caught = "Gran's chart! Three red X's past the fog.", lore = "" });
            Add(new ItemDef { id = "gran_badge", name = "Gran's Sou'wester Badge", kind = Kind.Keepsake, price = 0, weight = 0,
                caught = "Gran's puffin badge. Walter kept it polished.", lore = "" });
            Add(new ItemDef { id = "chowder_flask", name = "Flask of Chowder", kind = Kind.Keepsake, price = 25, weight = 0,
                caught = "A flask of Nell's chowder. Warm hands, warm heart.", lore = "" });
            Add(new ItemDef { id = "paper_lantern", name = "Paper Lantern", kind = Kind.Keepsake, price = 0, weight = 0,
                caught = "A paper lantern from Lantern Night.", lore = "" });

            // shadow sizes for the pot catch are irrelevant; give fish defaults where unset
            foreach (var d in All) if (d.kind != Kind.Fish) d.shadow = ShadowSize.Medium;
        }

        public static ZoneMask MaskOf(Zone z) => z switch
        {
            Zone.Shallows => ZoneMask.Shallows, Zone.Kelp => ZoneMask.Kelp, Zone.Skerry => ZoneMask.Skerry,
            Zone.Cathedral => ZoneMask.Cathedral, Zone.Ice => ZoneMask.Ice, _ => ZoneMask.Deep,
        };

        public static string ZoneName(Zone z) => z switch
        {
            Zone.Shallows => "the Shallows", Zone.Kelp => "Kelp Reach", Zone.Skerry => "Skerry Point",
            Zone.Cathedral => "the Kelp Cathedral", Zone.Ice => "the Ice Shelf", _ => "the Grey Deep",
        };

        /// <summary>Weighted pick of a fish/crab/treasure for a zone and conditions.</summary>
        public static ItemDef Roll(Kind kind, Zone zone, bool night, float storm, System.Random rng, float luck = 0f)
        {
            float total = 0f;
            var pool = new List<(ItemDef d, float w)>();
            var zm = MaskOf(zone);
            foreach (var d in All)
            {
                if (d.kind != kind || (d.zones & zm) == 0 || d.weight <= 0f) continue;   // weight 0: story finds only
                if (d.night && !night) continue;
                if (d.storm && storm < 0.5f) continue;
                float w = d.weight * (d.rare ? 1f + luck : 1f) * (d.legendary ? 1f + luck * 2f : 1f);
                pool.Add((d, w));
                total += w;
            }
            if (pool.Count == 0) return null;
            double r = rng.NextDouble() * total;
            foreach (var p in pool)
            {
                r -= p.w;
                if (r <= 0) return p.d;
            }
            return pool[pool.Count - 1].d;
        }
    }
}
