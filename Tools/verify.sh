#!/usr/bin/env bash
# Scenario screenshots from the macOS build (Builds/shots/verify/<name>/*.png) for reviewing a build at a glance.
#   Tools/verify.sh [names…]     names: title town dialogue sea pots catch shop journal night storm board tieup
#                                       prompt promptpad map seamap minimap forecast
#                                       (1.2) season tern belle blow crew radio festival shelf beach evening friends
#                                       skerry cathedral ice queen farmap
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
APP="$ROOT/Builds/mac/Saltmoss Harbor.app/Contents/MacOS"
BIN="$APP/$(ls "$APP" | head -1)"
OUT="$ROOT/Builds/shots/verify"
run() {
  local name=$1 times=$2; shift 2
  mkdir -p "$OUT/$name"; rm -f "$OUT/$name"/*.png
  "$BIN" -screen-width 1920 -screen-height 1080 -screen-fullscreen 0 -shots "$OUT/$name" -shotTimes "$times" -logFile "$OUT/$name/player.log" "$@" >/dev/null 2>&1
  echo "$name: $(ls "$OUT/$name" | grep -c png) shots, $(grep -cE 'Exception' "$OUT/$name/player.log") exceptions"
}
want=${*:-title town dialogue sea pots catch shop journal night storm seaplay}
for n in $want; do
  case $n in
    title)    run title 7 ;;
    town)     run town 6,9 -play -hour 10 -freezeClock ;;
    dialogue) run dialogue 5,8 -play -hour 10 -freezeClock -dialogue walter_hub,walter -keys "6.5:enter:tap" ;;
    sea)      run sea 7,10 -play -hour 13 -freezeClock -flags met_walter,met_nell -boatAt 20,180,10,6 ;;
    pots)     run pots 6 -play -hour 15 -freezeClock -flags met_walter,met_nell -boatAt -40,260,40 -pots 3 ;;
    catch)    run catch 5 -play -hour 11 -freezeClock -catch salmon ;;
    shop)     run shop 6,12 -play -hour 11 -freezeClock -flags met_nell -stock herring:4,mackerel:3,cod:2,dungeness:3,salmon:2 -openShop ;;
    journal)  run journal 5 -play -hour 11 -freezeClock -journal ;;
    night)    run night 6 -play -hour 21.5 -freezeClock -restoration 3 ;;
    seaplay)  run seaplay 3,6,9,16,33,40,47 -play -hour 10 -flags met_walter,met_nell -boatAt 10,135,0 -keys "2:e:tap,5:space:tap,14:space:tap,30:e:tap,30.4:space:down,31.1:space:up,31.30:space:down,31.56:space:up,31.76:space:down,32.02:space:up,32.22:space:down,32.48:space:up,32.68:space:down,32.94:space:up,33.14:space:down,33.40:space:up,33.60:space:down,33.86:space:up,34.06:space:down,34.32:space:up,34.52:space:down,34.78:space:up,34.98:space:down,35.24:space:up,35.44:space:down,35.70:space:up,35.90:space:down,36.16:space:up,36.36:space:down,36.62:space:up,36.82:space:down,37.08:space:up,37.28:space:down,37.54:space:up,37.74:space:down,38.00:space:up,38.20:space:down,38.46:space:up,38.66:space:down,38.92:space:up,39.12:space:down,39.38:space:up,39.58:space:down,39.84:space:up,40.04:space:down,40.30:space:up,40.50:space:down,40.76:space:up,40.96:space:down,41.22:space:up,41.42:space:down,41.68:space:up,41.88:space:down,42.14:space:up,42.34:space:down,42.60:space:up,42.80:space:down,43.06:space:up,43.26:space:down,43.52:space:up,43.72:space:down,43.98:space:up" ;;
    # the expansions (Docs/EXPANSION.md)
    season)   run season 6 -play -hour 10 -freezeClock -restoration 1 -season 3 -at season_board_stand ;;
    tern)     run tern 6 -play -hour 17.5 -freezeClock -restoration 1 -season 3 -at season_board_stand -dialogue tern_hub,tern ;;
    belle)    run belle 4,8 -play -hour 7 -restoration 1 -season 2 -cam -16,9,10,-4,1,40,50 ;;
    blow)     run blow 6,12 -play -hour 17.2 -freezeClock -restoration 1 -season 5 -blow -nearBelle ;;
    crew)     run crew 8 -play -hour 11 -freezeClock -restoration 1 -season 2 -crew shelby -flags met_walter,met_nell,met_shelby -boatAt 20,180,10,6 ;;
    radio)    run radio 5,8 -play -hour 7.93 -restoration 1 -season 2 -flags met_walter,met_nell -boatAt 20,180,10,6 ;;
    festival) run festival 6,10 -play -hour 20 -freezeClock -restoration 2 -festival -flags met_walter,met_nell,met_marge,met_inkwell,met_shelby -at festival_2 ;;
    shelf)    run shelf 6 -play -hour 11 -freezeClock -shelf cowrie,sea_glass,ammonite,gran_badge,scallop,message_bottle,sugar_starfish -at pip_door ;;
    beach)    run beach 6 -play -hour 9 -freezeClock -at inkwell_evening ;;
    evening)  run evening 6 -play -hour 18 -freezeClock -cam 2,6,22,0,2,36,45 ;;
    friends)  run friends 5 -play -hour 11 -freezeClock -hearts walter:4,nell:6,marge:2,shelby:9,inkwell:3 -journal 3 ;;
    skerry)   run skerry 6 -play -hour 12 -freezeClock -fog 1 -place skerry ;;
    cathedral) run cathedral 6 -play -hour 12 -freezeClock -fog 2 -place cathedral ;;
    ice)      run ice 6 -play -hour 12 -freezeClock -fog 3 -place ice ;;
    queen)    run queen 10,16 -play -hour 18 -freezeClock -fog 3 -place ice -queen -flags met_eider,crown_known ;;
    farmap)   run farmap 5 -play -hour 12 -freezeClock -fog 3 -map far ;;
    board)    run board 1,5,10 -play -hour 10 -freezeClock -flags met_walter,met_nell -atBoard -keys "3:e:tap" ;;
    tieup)    run tieup 11,17.5,23 -play -hour 10 -freezeClock -flags met_walter,met_nell -atBoard -keys "3:e:tap,4:w:down,8:w:up,12:s:down,17:s:up,18:e:tap" ;;
    prompt)   run prompt 4 -play -hour 10 -freezeClock -flags met_walter -atBoard ;;
    promptpad) run promptpad 4 -play -hour 10 -freezeClock -flags met_walter -atBoard -padGlyphs ps ;;
    map)      run map 4 -play -hour 10 -freezeClock -map town ;;
    seamap)   run seamap 5 -play -hour 11 -freezeClock -flags met_walter,met_nell -boatAt 60,300,30 -pots 3 -map sea ;;
    minimap)  run minimap 5 -play -hour 11 -freezeClock -flags met_walter,met_nell,map_tip -boatAt 60,300,30 -pots 3 ;;
    forecast) run forecast 5 -play -hour 10 -freezeClock -noHud -cam 10.35,3.25,-11.2,10.35,3.1,-8.45,40 ;;
    storm)    run storm 7 -play -hour 15 -freezeClock -weather 5 -flags met_walter -boatAt -60,560,30,4 ;;
  esac
done
