# Saltmoss Harbor — the three expansions (spec)

This is the shared contract for **King Crab Season (A)**, **Neighbours (B)** and **Beyond the Fog (C)**, plus the quick
wins that ship with them. Writers, modellers and the composer work from this file in parallel; the orchestrator
implements the game code and wires everything in. IDs in this file are binding: if you need a change, say so in your
hand-back instead of silently renaming.

Everything in the game is generated from code: dialogue lives in `Game/Assets/Saltmoss/Resources/Dialogue/*.txt`,
clay models in `Tools/clay/models/*.py` (built to `Game/Assets/Saltmoss/Models/**.claymesh`), audio in `Tools/audio`.

---------------------------------------------------------------------------------------------------------------------

## 1. The shape of the game after the expansions

One long arc instead of separate modes. Day numbers are rough, for pacing.

| When | What happens |
|---|---|
| Day 1 → | Tutorial as today. **Neighbours** runs from the start: daily chats and gifts raise friendship hearts, townsfolk keep daily routines, named regulars start coming to the shop, Pip can beachcomb and fill a display shelf on the porch. |
| Restoration 1 (lanterns relit, ~day 3–4) | Next morning Walter chalks **CRAB SEASON OPENS**. Captain Tern arrives with the *Brinecliff Belle*. **King Crab Season** begins: 7 season days with daily crab quotas, a rival tally, ship's radio, a crew member aboard, pot strings. |
| Season day 5 | **The Big Blow**: a scripted storm night; Tern's engine dies in the Grey Deep; Pip tows the Belle home. |
| Season day 7 evening | **Fish fry on the pier**: final tally, the King Crab Cup. Tern reveals he crewed with Gran and gives Pip **Gran's String Marker**, and mentions Gran's old chart. A new season starts every 10 days after that (harder quotas): the replayable endgame. |
| After season 1 | Pip finds **Gran's Chart** in the shack → **Beyond the Fog** chapter 1: a clear lane through the fog bank to **Skerry Point** (keeper Gus, the *Marigold* wreck). |
| Restoration 2 (fresh paint) | Marge announces **Lantern Night** for two days later: a festival on the pier at night where each townsperson's story pays off. Lantern Night then comes back every 10 days. |
| After Skerry Point | Chapter 2: lane to the **Kelp Cathedral** (Old Mother Eider, the sunken crown's real resting place). |
| After the Cathedral | Chapter 3: lane to the **Ice Shelf** (cold, golden king crab, the Queen of the Grey Sea). Returning the crown to the Queen in a storm ends the arc → the museum's **Grand Opening**. |
| Restoration 3 (lighthouse) | Unchanged trigger, but now with real tier-3 dressing in town and an **epilogue card**. |

### Quick wins (ship with A)
1. **Pots soak for real**: 45 game minutes per crab (was 14). A pot left overnight comes up *heaving* (+3 over the normal maximum).
2. **Deck Lights do something**: at night without lights, fewer fish shadows show and night-only fish never appear; with lights the deck is lit and night fish come to the light.
3. **Weather can change during the day** (a front moving in by mid-afternoon), announced by Walter on the radio and on the forecast board.
4. **Tier 3 changes the town** (boats back in the harbour, the smokehouse smoking, flags on the lighthouse) and ends with an **epilogue card**.

---------------------------------------------------------------------------------------------------------------------

## 2. Cast bible

Voice: cosy, warm, funny, a little melancholy about Gran. British-flavoured English ("harbour", "colour"). Short lines
(one or two sentences per box, max ~170 characters). Pip is earnest, brave, a bit goofy. Nobody is cruel. Drama is
weather and pride, never villains.

Existing (keep their voices exactly as in the current files):
- **pip** — young puffin, Gran's grandchild. Yellow sou'wester, red scarf.
- **walter** — walrus harbourmaster. Gruff, kind, all moustache, says "HAR!" and "skipper". Was Gran's first mate on the
  Sally Mae for years (new fact, revealed in B). Polishes his cap every morning since Pip arrived.
- **nell** — sea otter who minds the Salty Puffin. Chatty, thinks in chowder. Her rivals: the Otter Twins.
- **marge** — pelican postmistress. Prim, gossipy, proud of her semicolons. Secretly answers Shelby's letters to the sea.
- **inkwell** — octopus professor, curator of the Tidewrack Museum (inside the upturned trawler *Persistence*). Eight
  arms, one monocle. Has written to the Royal Society of Marine Curiosities eleven times.
- **shelby** — hermit-crab kid. Loud, joyful, collects sea glass. Rival: a tide-pool hermit crab called **Clawdius**
  with a better shell (Clawdius is a small prop / off-screen character; he never speaks, Shelby narrates him).
- **narrator** — no voice blips; used for signs, boards, actions.

New characters:
- **tern** — **Captain Tern**, an Arctic tern skipper (~1.25 m). White with grey back and wings, the black cap tern
  plumage, blood-red bill and feet. Battered navy reefer jacket, a red neckerchief, a brass whistle on a lanyard,
  sea-boots. Gruff, clipped, competitive, terrible at compliments; secretly sentimental. Skippers the *Brinecliff Belle*
  out of Brinecliff (he sent letters as "Captain Tern (retired)" — he came out of retirement for crab season "to see if
  Gran's grandkid has the salt"). Crewed with Gran on the Belle's first season, forty-odd years ago.
- **gus** — **Gus**, keeper of the light at **Skerry Point**, a northern gannet (~1.4 m): white, buttery-yellow head,
  black wingtips, pale blue bill with dark lines, blue eye-ring. Cream fisherman's jumper, half-moon spectacles. Slow,
  dry, kind; talks about fog like an old friend. Taught Gran to "read the fog" when she was young. Knows the story of the
  *Marigold* (wrecked off Skerry in 1889).
- **eider** — **Old Mother Eider**, a common eider duck (~1.0 m), mottled brown, a patchwork shawl, a little bonnet,
  knitting needles. Lives on a houseboat moored inside the **Kelp Cathedral**. Grandmotherly storyteller, mischievous,
  knew Gran best of anyone. Knows the true tale of the Queen of the Grey Sea and her crown.
- **twins** — **Rosa and Rollo, the Otter Twins** (two characters: **rosa**, **rollo**), sea otters, darker brown than
  Nell, cream faces, white chef hats and red-checked aprons. Run a travelling chowder stall; Nell's friendly rivals in
  the Lantern Night chowder contest. Finish each other's sentences.
- **queen** — **the Queen of the Grey Sea**, a gentle giant octopus (head ~5 m, arms ~12 m), storm-grey and violet with
  pale spots, huge kind golden eyes. Never speaks in words: narrator lines describe her, `!mumble queen` gives a deep
  rumble.

Named regular customers (B) — existing customer models (gull / crab / seal, `_b` variants) with a fixed hat:

| id | name | species model | hat | favourite | personality |
|---|---|---|---|---|---|
| bramble | Mr Bramble | seal | bowler | halibut | formal, punctual, Fridays (every 5th day) |
| kitty | Kitty Kittiwake | gull | beanie | herring | breathless, always late for something |
| pinch | Old Pinch | crab | flatcap | dungeness | grumbling, secretly fond |
| dot | Dot & Dash | crab_b | bowtie | mackerel | (two crabs, one hat between them — speak as "we") |
| marlowe | Marlowe | gull_b | sou_wester | cod | retired fisherman, tells tall tales |
| sorrel | Sorrel | seal_b | scarf | salmon | poet, slightly dramatic |
| gilly | Gilly | gull | bowler | smelt | child, saving pocket money |
| hob | Hob | seal | flatcap | rockfish | lighthouse-fan, asks about the light |
| perpetua | Lady Perpetua | crab | bowler | red_king | grand, tips enormously |
| skerrit | Skerrit | gull_b | beanie | lingcod | gossip, Marge's best customer |
| barnaby | Barnaby | seal_b | sou_wester | snow_crab | huge, gentle, shy |
| quill | Quill | crab_b | flatcap | sablefish | food critic, writes reviews |

---------------------------------------------------------------------------------------------------------------------

## 3. Dialogue system reference (for writers)

File format (see `Scripts/Runtime/Dialogue/DialogueScript.cs`):
```
=== node_id
@walter happy: Ahoy there, {name}!{p} Welcome home.      speaker expression: text
!gesture walter Wave                                       commands
!if flag:met_walter -> walter_again                        conditional jump
? Ask about the boat -> walter_boat                       choices (consecutive ? lines form one menu)
? Never mind -> end | if flag:x                            choice with condition (if / unless)
-> other_node                                              jump
# comment
```
Inline markup: `[expr]` change expression mid-line · `{p}` short pause · `{pp}` long pause · `{w}wavy{/w}` ·
`{s}shaky{/s}` · `{b}big{/b}` · `{c=#c24a3a}colour{/c}` · `{spd=0.5}` speed · variables `{name}` `{money}` `{day}` and
any set by events (below).

- **Expressions**: neutral, happy, laugh, surprised, sad, worried, angry, smug, thinking, sleepy, determined.
- **Gestures** (`!gesture <who> <Gesture> [seconds]`): Wave, Hop, Shrug, Nod, Shake, Think, Cheer, Droop, Point, Bow.
- **Commands**: `!flag x`, `!unflag x`, `!money n` (negative = pay), `!give item [n]`, `!take item [n]`,
  `!gesture`, `!expr who e`, `!mumble who [words]`, `!jingle name`, `!sfx name`, `!wait secs`, `!set var text`,
  `!if cond -> node`, `!end`, `!event name [args]`.
  **New**: `!hearts <who> <delta>` (friendship points, see §4), `!random nodeA nodeB …` (jump to one at random),
  `!radio <node>` (play a radio node, non-blocking; only works at sea).
- **Conditions** (`!if` and `? … | if …`, combine with ` and `, negate with `!` or `unless`):
  `flag:x`, `upgrade:x`, `found:item`, `donated:item`, `has:item[:n]`, `night`, `storm`, `money>=n`, `day>=n`,
  `restoration>=n`, `donated>=n`, `sales>=n`, `hour>=n`, `stock>=n`, `hold>=n`, `orders>=n`, `var:name==value`.
  **New**: `hearts:<who>>=n` (0–10 hearts), `talked:<who>` (already had today's chat), `season>=n` (seasons started),
  `sday==n` (season day 1–7; 0 off-season), `quota` (today's quota met), `crew:<who>` (`crew:none`), `fog>=n` (fog
  lanes open, 0–3), `visited:<place>` (skerry/cathedral/ice), `festival` (Lantern Night is on right now),
  `atpost:<who>` (that NPC is at their workplace right now), `seasonwon>=n` (cups won).
- Speakers must be cast ids: pip walter nell marge inkwell shelby tern gus eider rosa rollo queen narrator, and the
  customer voices gull crab seal (regulars speak only in barks, §6).

Two special node families are not conversations:
- **Radio nodes** `radio_*`: played line by line in a small radio box while Pip sails; no choices, no commands except
  `!wait`. Keep them to 1–3 lines. Families are picked at random by prefix: e.g. the code calls
  `radio_tern_morning` and picks any of `radio_tern_morning_1`, `_2`, …
- **Bark nodes** `bark_*`: each `@speaker expr: text` line is one possible bubble line (≤ 60 characters), picked at
  random. Same prefix rule.

Flags set by code you can test (don't set these yourself unless the contract says so): `intro_done met_walter met_nell
met_marge met_inkwell met_shelby dropped_pot caught_fish hauled_pot dredged unloaded_once first_sale ceremony_pending
shelby_home shelby_glass shelby_sticker` and the new ones listed per system below.

---------------------------------------------------------------------------------------------------------------------

## 4. Systems and their dialogue hooks

### 4.1 Friendship (B)
- Hearts 0–10 per character (walter nell marge inkwell shelby tern, later gus eider). 10 points = 1 heart.
- Code gives: first chat of the day +4 points, crew outing +6, loved gift +12, liked +6, neutral +2, disliked −3, story
  scene finished +10 (via `!hearts who 10` in the scene), Lantern Night +8.
- `!event daily <who>` marks today's chat done and awards the daily points (no-op if already talked today); sets
  `{hearts}` to the current heart count.
- `!event gift <who>` opens the gift picker (pocket + cold store). Sets `{gift}` (item name), `{gift_id}`,
  `{gift_reaction}` = loved | liked | neutral | disliked | none (picker closed) | again (already gave a gift today).
  Points are awarded by the code. One gift per character per day.
- Likes (code table, writers may reference):
  - walter — loves ship_lantern, brass_compass, sextant; likes treasures; dislikes junk.
  - nell — loves cod, dungeness, halibut; likes fish and crabs; dislikes junk.
  - marge — loves message_bottle, pocket_watch, sea_glass; likes treasures; dislikes fish (smell!).
  - inkwell — loves ammonite, megalodon_tooth, diving_helmet; likes everything (he's thrilled); dislikes nothing.
  - shelby — loves sea_glass, cowrie, grand_conch; likes shells and beach finds; dislikes fish.
  - tern — loves red_king, gold_doubloon, sextant; likes crabs; dislikes sea_urchin.
  - gus — loves lighthouse_prism, brass_foghorn, ship_lantern; likes treasures. eider — loves eider_locket, music_box,
    porcelain_teapot; likes everything.

### 4.2 Schedules (B)
Townsfolk now walk about: Walter at the harbour office 06–17, strolls the end of the main pier 17–21; Nell at the shop
07–19, on the bench by the lighthouse walk 19–21; Marge at the post office 08–17, gossiping at the shop 17–20; Inkwell
at the museum 08–18, stargazing on the beach 19–22; Shelby at the tide pools 07–12, roams the street and pier 12–17,
back to the tide pools till 19. Everyone is home (inside, not talkable) 21/22–06. Use `atpost:<who>` when a line only
makes sense at their workplace.

### 4.3 Named regulars (B)
12 regulars (table in §2) appear in the shop queue more and more. Each remembers visits. After three happy visits they
send a thank-you by post (a small gift). Needed barks per regular: `bark_regular_<id>_hello` (3 lines, when they reach
the counter), `bark_regular_<id>_thanks` (3), `bark_regular_<id>_shrug` (2, when they leave without their order).
Thank-you letters: node `letter_regular_<id>` with one or two `@narrator neutral:` lines (the letter text, signed).

### 4.4 Display shelf and beachcombing (B)
- A shelf on Pip's porch with 12 places. Interact → `pip_shelf` (one Pip line, then `!event shelf`).
- Every morning 3–5 finds wash up on the beach and in the tide pools (sparkle). New beach items (§5).

### 4.5 Lantern Night (B)
- `lantern_soon` flag is set by code two days before; Marge announces it (hub trigger `lantern_announce`).
- On the night (`festival` condition true from 19:00), everyone gathers on the pier. Talking to each townsperson during
  the festival plays `lantern_<who>` (the code routes their hub there while `festival` is on). At 21:00 the code plays
  `lantern_release` (a group scene: everyone sends a paper lantern out to sea; `!event lantern_release` runs the
  lanterns-on-the-water moment mid-scene). `lantern_twins` for the Otter Twins' stall.
- The first Lantern Night is where story chains pay off: if a character's story 3 is done, their `lantern_<who>` line
  should reflect it.

### 4.6 Story chains (B)
Three scenes per townsperson, triggered at the start of their hub when the condition is met, each ends with
`!flag <who>_story<N>` and `!hearts <who> 10`:

| who | story1 (hearts ≥ 2) | story2 (hearts ≥ 5) | story3 (hearts ≥ 8) |
|---|---|---|---|
| walter | Why he polishes his cap: he was Gran's first mate on the Sally Mae. | The night of the great storm: Gran brought the *Persistence*'s crew home (that's why the trawler is ashore). Needs restoration ≥ 1. | Gran's last run, and why the cannery shut. Gives Pip Gran's old sou'wester badge (`!give gran_badge`). Needs restoration ≥ 2. |
| nell | Nell admits the Otter Twins beat her chowder every year. Asks Pip for 2 cod (`has:cod:2`, `!take cod 2`). | Secret ingredient hunt: 1 dungeness + 1 sea_urchin. | Contest is on at Lantern Night; story3 is the pep talk before it (needs `flag:lantern_soon` or `festival`). |
| marge | Marge confesses she answers Shelby's letters to the sea, signed "The Sea". | Pip helps deliver a reply in a bottle: needs a message_bottle (`!take message_bottle`). | Marge and Shelby meet as "the Sea" and "the Captain" — needs `flag:shelby_home`. |
| inkwell | The eleven letters to the Royal Society. | The Society writes back: they will visit if the museum shows 25 items (`donated>=25`… use story2 for the news, no requirement). | The Society's verdict at Lantern Night or on the Grand Opening (needs `donated>=25`). |
| shelby | Clawdius the rival and his better shell. | A shell race in the tide pools (Pip cheers; Shelby loses, laughs). | Shelby lets Clawdius have her old shell (needs `flag:shelby_home`). |
| tern | (from A) Tern softens after the Big Blow — story1 needs `flag:blow_done`. | Gran's first season on the Belle. | Tern decides to stay in Saltmoss (needs `seasonwon>=1` or season ≥ 2). |

### 4.7 King Crab Season (A)
Flags/vars from code: `season_ready` (set the morning after restoration 1), `season_open` (season running),
`met_tern`, `blow_done`, `blow_rescued` (Pip towed the Belle) / `blow_missed`, `season1_done`, `chart_ready`.
Events: `!event season_open` (starts season 1, or the next season), `!event season_tally` (sets `{season}` `{sday}`
`{quota}` `{pip_today}` `{tern_today}` `{pip_total}` `{tern_total}`), `!event season_close` (sets `{winner}` = pip | tern
| tie, `{pip_total}`, `{tern_total}`, `{cup}` = number of cups won; pays prizes), `!event crew <who|none>`,
`!event give_marker` (gives gran_marker and sets `chart_ready`).
Entry nodes the code calls:
- `season_announce` — Walter, hub trigger when `flag:season_ready` and not `flag:season_open`. Season 1: introduces
  Tern (Tern is on the pier, speaks in the scene), explains quotas, the board, the radio, crew, pot strings (Walter now
  sells "String Gear"). Ends `!event season_open`. Later seasons: `season_announce_again` (short).
- `tern_hub` / `tern_first` — Tern on the pier by the season board (when not at sea).
- `season_board` — narrator reading the chalk tallies (use the tally vars; call `!event season_tally` first).
- `crew_ask_shelby`, `crew_ask_nell` — reached from their hubs ("Want to crew today?"); they accept (`!event crew
  <who>`) or decline if already busy (`crew:<who>`) / it's late (`hour>=17`).
- `blow_rescued` — on the pier after Pip tows the Belle home (Tern, Walter, Nell). `blow_missed` — next morning if Pip
  didn't (Walter towed him; Tern grumbles but is fine).
- `season_finale` — Walter's fish fry, day 7 evening; uses `!event season_close`; season 1 includes Tern's reveal about
  Gran, `!event give_marker`, and Tern mentioning Gran kept a chart "of places past the fog". Later seasons shorter.
- Radio families (2–6 variants each): `radio_tern_morning`, `radio_tern_midday`, `radio_tern_evening`,
  `radio_walter_front` (a front moving in this afternoon), `radio_walter_clear` (fine afternoon), `radio_nell_market`,
  `radio_quota` (Walter: quota met), `radio_blow_call` (Walter + Tern: the Belle's engine is dead in the Deep, storm
  rising — single node), `radio_blow_hooked` (Tern when the tow line is on), `radio_blow_home` (Walter when they reach
  the harbour mouth), `radio_crew_shelby`, `radio_crew_nell` (crew chatter on the radio? no — crew are aboard; skip).
- Bark families: `bark_crew_shelby_glimmer`, `bark_crew_shelby_idle`, `bark_crew_shelby_wave`, `bark_crew_nell_sort`,
  `bark_crew_nell_idle`, `bark_crew_nell_wave`, `bark_tern_dock` (Tern on the pier), `bark_tern_sea` (passing at sea).

### 4.8 Beyond the Fog (C)
Flags: `chart_found`, `fog1` `fog2` `fog3` (lanes open), `visited_skerry` `visited_cathedral` `visited_ice`,
`met_gus`, `met_eider`, `crown_known` (Eider told the tale), `queen_done`, `grand_opening_done`.
Events: `!event chart` (shows Gran's chart; opens lane 1), `!event fog <n>` (opens lane n), `!event sail <place>` (fast
travel), `!event queen_give` (the crown is returned: storm calms, `!give queens_pearl`), `!event grand_opening`.
Entry nodes:
- `chart_found` — at Pip's door when `flag:chart_ready` and not `flag:chart_found`: Pip searches the shack, finds the
  chart with three X's and notes in Gran's hand. Ends `!event chart`.
- `walter_chart`, `inkwell_chart` — hub topics after the chart is found (Walter worried but proud; Inkwell thrilled).
- Skerry Point: `gus_first`, `gus_hub`, `gus_marigold` (when `has:marigold_log`: the wreck's logbook; opens lane 2 with
  `!event fog 2`), `gus_fog` (the fog-reading lesson).
- Kelp Cathedral: `eider_first`, `eider_hub`, `eider_queen` (the tale; sets `crown_known`; points to the crown in the
  sunken arch — the dredge spot there now always gives the sunken_crown once), `eider_locket` (when `has:eider_locket`:
  her lost locket with Gran's photo), `eider_crown` (when `has:sunken_crown`: opens lane 3 with `!event fog 3`).
- Ice Shelf: `ice_arrive` (narrator, first landing), `ice_hut` (Gran's old hut: a note in a tin), `queen_rise`
  (narrator: storm, the sea bulges, she rises), `queen_offer` (choice: offer the crown → `!event queen_give`; or
  "not yet" → she sinks, comes back next storm), `queen_after`.
- `grand_opening` — Inkwell's hub trigger after `queen_done`: everyone at the museum, the Royal Society's letter, the
  crown and pearl on display, a toast to Gran. Ends `!event grand_opening`, `!flag grand_opening_done`.
- Radio: `radio_fog_lane` (Walter when a lane opens), `radio_ice_cold` (Walter: mind the cold), `radio_queen` (Tern or
  Walter: a storm over the Ice Shelf tonight…).

### 4.9 Quick wins hooks
- `epilogue_tier3` — narrator lines for the epilogue card (shown after the lighthouse ceremony; 4–6 lines, a quiet
  summing-up that points onward: the season, the fog, the neighbours).
- `walter_tip_lights` — Walter's tip about Deck Lights and night fish.

---------------------------------------------------------------------------------------------------------------------

## 5. New items (C# `Catalog` ids — models at the default path `<kind>/<id>`)

Beach finds (Treasure, found by beachcombing; `zones` = Beach):
| id | name | price | look |
|---|---|---|---|
| cowrie | Cowrie Shell | 25 | glossy speckled cowrie, cream with brown spots, slit underside |
| scallop | Scallop Shell | 15 | ribbed fan scallop, coral-pink |
| sugar_starfish | Sugar Starfish | 30 | dried pale-orange starfish, sugary bumps |
| sea_bean | Sea Bean | 45 | glossy dark-brown heart-shaped drift seed |
| mermaid_purse | Mermaid's Purse | 35 | black skate egg case with four curly horns |
| driftwood_seahorse | Driftwood Seahorse | 90 (rare) | a little seahorse carved from silver driftwood |

Skerry Point (zone Skerry):
| id | name | kind | price | look |
|---|---|---|---|---|
| john_dory | John Dory | Fish | 85 | tall flat golden-olive fish with a dark thumbprint spot, long dorsal spines |
| gurnard | Red Gurnard | Fish | 60 | red armoured head, big blue-edged pectoral "wings", walking fins |
| pollock | Pollock | Fish | 40 | olive-backed silver cod-shape |
| velvet_crab | Velvet Swimming Crab | Crab | 70 | blue-black velvety crab with red eyes and paddle back legs |
| marigold_log | Marigold's Logbook | Treasure | 300 | waterlogged leather logbook, brass corners, a ribbon, "MARIGOLD 1889" |
| lighthouse_prism | Lighthouse Prism | Treasure | 220 | a ring of stepped glass from a Fresnel lens, sea-green |
| brass_foghorn | Brass Fog Horn | Treasure | 160 | hand-pump brass fog horn, dented trumpet |

Kelp Cathedral (zone Cathedral):
| id | name | kind | price | look |
|---|---|---|---|---|
| kelp_greenling | Kelp Greenling | Fish | 65 | mottled brown-orange with blue spots |
| garibaldi | Garibaldi | Fish | 95 | bright tangerine damselfish |
| opah | Opah | Fish | 380 (rare) | round red-and-silver moonfish with white spots, crimson fins |
| decorator_crab | Decorator Crab | Crab | 90 | spider crab wearing bits of kelp and sponge |
| mermaid_comb | Mermaid's Comb | Treasure | 240 | carved mother-of-pearl comb with a shell crest |
| scrimshaw | Scrimshaw Tooth | Treasure | 260 | whale tooth engraved with a little ship |
| eider_locket | Eider's Locket | Treasure | 150 | small silver heart locket on a chain |

Ice Shelf (zone Ice):
| id | name | kind | price | look |
|---|---|---|---|---|
| arctic_char | Arctic Char | Fish | 120 | red-bellied, pale spots, green back |
| icefish | Crocodile Icefish | Fish | 200 | translucent pale fish with a long snout, ghostly white |
| snailfish | Snailfish | Fish | 170 | soft pink tadpole-shaped fish |
| blue_king | Blue King Crab | Crab | 260 | king crab in dusty blue |
| frozen_lantern | Frozen Lantern | Treasure | 280 | ship's lantern locked in a block of ice |
| narwhal_tusk | Narwhal Tusk | Treasure | 480 (rare) | long spiral ivory tusk |
| queens_pearl | The Queen's Pearl | Treasure | 2000 (legendary, gift) | a fist-sized grey-violet pearl with an inner glow |

Keepsakes (new kind **Keepsake**: not sold or donated; shown in the journal and on the shelf):
| id | name | look |
|---|---|---|
| gran_marker | Gran's String Marker | small painted wooden pot-marker flag, red and white, "S.M." carved on it |
| gran_chart | Gran's Chart | rolled sea chart tied with twine, inked coast, three red X's |
| gran_badge | Gran's Sou'wester Badge | brass badge shaped like a puffin |
| chowder_flask | Flask of Chowder | dented tin flask with a cork, steam curl (consumable, from Nell, 25 SD) |
| paper_lantern | Paper Lantern | round cream paper lantern with a red band (Lantern Night) |

---------------------------------------------------------------------------------------------------------------------

## 6. Models (modellers)

Follow the existing modules (`Tools/clay/models/marge.py`, `walter.py`, `cust_gull.py`, `catch_fish.py`,
`catch_treasure_a.py`, `town_props.py`, `town_office.py`) and kits (`kit.py`, `kit_chars.py`, `kit_catch.py`,
`kit_props.py`, `kit_town.py`). Build with `Tools/.venv/bin/python Tools/clay/build.py <module> [--only ids] [--preview]`.
Check previews in `Tools/clay/previews/` and keep the hyper-real plasticine look: thumb dents, tool marks, mottling,
slightly lumpy silhouettes, matching the palette of the existing cast. Keep triangle budgets in line with existing
models of the same kind.

**Characters** (`chars/<id>`, rigged like the existing cast so FaceRig, CritterAnimator and PortraitStage work: same
bone names, face pieces, `bust` and `talk` sockets, `prop_R`): `tern`, `gus`, `eider`, `rosa`, `rollo`.

**The Queen** (`chars/queen`): a big octopus head/mantle + 8 arms, each arm a bone chain `arm_<i>_<j>` (i 0–7, j 0–5,
root to tip) under a `body` bone, plus `eye_L`/`eye_R` pieces and a `crown` piece (hidden by default; the code shows it
when the crown is returned). Model at real size (mantle ~5 m across). No face rig needed.

**Props** (`town/<id>`):
- `season_board` — a tall chalkboard on two posts with a little roof, "CRAB SEASON" painted on a plank above; socket
  `board_text` (centre of the slate, facing +z), slate ~1.6 × 1.1 m.
- `porch_shelf` — a weathered three-tier shelf for Pip's porch, 12 sockets `slot_0`…`slot_11` (items sit on them).
- `paper_lantern_string` — a 6 m string of 7 round paper lanterns (cream, red bands), like `bunting` (origin at the
  chord midpoint, spans local X) with sockets `light_0…6` at the lantern centres.
- `floating_lantern` — a single paper lantern on a little wooden float (for the release), socket `light`.
- `chowder_stall` — the Otter Twins' cart: wheels, striped awning, a steaming pot; socket `stand` in front.
- `flare` — a red distress flare stick (small, held), socket `tip`.
- `beach_sparkle` — not needed (code effect).

**Places** (`places/<id>`, one composite model each, built in world-ready orientation, origin at the place centre at
sea level, +z = north/out to sea; existing kit pieces may be reused inside the module):
- `skerry` — a rocky islet ~70 × 50 m rising to ~8 m, a short stone jetty on its south side, a stubby white lighthouse
  (~14 m) with a red lantern room, the keeper's cottage, a few gulls' nests. Sockets: `berth` (in the water at the
  jetty end, where the boat ties up, facing along the jetty), `board_point` (on the jetty beside the berth), `post`
  (Gus's spot), `door` (cottage door), `lamp` (lantern room centre), `land` (where Pip appears when landing).
- `cathedral` — a ring of three tall sea arches (~25 m) of dark rock with kelp towers (giant kelp stalks rising out of
  the water, ~18 m, swaying bones optional), a calm lagoon in the middle with Old Mother Eider's houseboat moored to a
  rock shelf. Sockets: `berth`, `board_point`, `post` (Eider on the houseboat deck), `land`, `arch_dredge` (sea surface
  above the sunken arch where the crown lies).
- `ice` — an ice-shelf cliff face ~120 m wide and ~15 m high with a lower floe platform at sea level, an ice jetty, and
  Gran's old wooden hut (snow on the roof, a rusty stovepipe). Sockets: `berth`, `board_point`, `land`, `hut` (hut
  door), `queen` (sea surface ~40 m in front of the cliff where the Queen rises).

**Items**: all ids in §5 at `fish/`, `crabs/`, `treasure/`, `keepsake/` (create `keepsake` for the keepsakes) with the
same conventions as existing catch models (size, orientation, origin) so the catch reveal, journal, museum and shelf
can show them.

---------------------------------------------------------------------------------------------------------------------

## 7. Audio (composer)

Extend `Tools/audio` (keep its style: accordion, ukulele, whistle, fiddle, glockenspiel, plus new colour where noted;
same loudness targets and file formats; add to `build_all.py` and `manifest.json`).

Music (`Audio/Music/*.ogg`, looping unless noted):
| file | length | brief |
|---|---|---|
| season_sea | 100 s | working-day sea shanty, brisk 6/8, fiddle + accordion, the season's theme |
| big_blow | 90 s | storm night: driving low strings, timpani-ish thumps, the season theme in a minor key, hopeful turns |
| lantern_night | 120 s | festival waltz, warm, glockenspiel and ukulele, crowd-friendly |
| fog_sea | 120 s | mysterious calm for the fog lanes: sustained whistle, harp-like plucks, sparse |
| ice_shelf | 90 s | glassy and cold: celesta/glock, bowed glass pads, slow |
| queen | 70 s (no loop) | awe: rising low choir-like pads, the Saltmoss shanty motif slowed and huge, resolving warm |
| grand_opening | 60 s (no loop) | celebratory finale: all the themes together, brass-band-ish accordion |
| jingle_quota, jingle_season_win, jingle_season_lose, jingle_heart, jingle_discovery, jingle_story | 2–5 s | stingers |

SFX (`Audio/Sfx/*.wav`): `radio_on`, `radio_off`, `radio_static` (3 s loop), `tow_creak` (4 s loop), `flare_launch`,
`flare_burn` (3 s loop), `lantern_whoosh`, `amb_festival` (30 s loop, cosy crowd and laughter), `amb_ice` (30 s loop,
wind and ice creaks), `shiver`, `chowder_slurp`, `shell_pickup`, `heart_pop`, `tentacle_splash`, `queen_rumble`,
`chart_unroll`, `crowd_cheer`.

---------------------------------------------------------------------------------------------------------------------

## 8. Ownership while working in parallel

| Owner | Files |
|---|---|
| Writer 1 (Neighbours + hubs) | all existing dialogue files (`walter.txt`, `nell.txt`, `townsfolk.txt`) and new `friends_*.txt`, `regulars.txt`, `lantern.txt` |
| Writer 2 (Season + Fog) | new `season.txt`, `radio.txt`, `fog.txt`, `epilogue.txt` |
| Modeller 1 (characters) | `Tools/clay/models/{tern,gus,eider,otter_twins,queen}.py`, `Models/chars/{tern,gus,eider,rosa,rollo,queen}` |
| Modeller 2 (items) | `Tools/clay/models/catch_beach.py`, `catch_far.py`, `keepsakes.py`, their models |
| Modeller 3 (props + places) | `Tools/clay/models/expansion_props.py`, `places_*.py`, their models |
| Composer | `Tools/audio/*`, `Audio/Music/*`, `Audio/Sfx/*` (new files; regenerate only what you add) |
| Orchestrator | all C#, `town_layout.py`, `Catalog.cs`, this spec, builds |

Nobody runs Unity or touches the build machines; nobody commits. Hand back a short list of what you made, any
deviations from this spec, and anything the orchestrator must wire up.
