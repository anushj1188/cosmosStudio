#!/usr/bin/env bash
# run.sh — single entry point for cosmosStudio.
#
#   ./run.sh <episode-id>          render an episode (requires authored.yaml + recipe.json)
#   ./run.sh new <episode-id>      scaffold stub authored.yaml + recipe.json for a new episode
#   ./run.sh list                  list episodes under content/gita/
#   ./run.sh web                   launch the web dashboard at http://localhost:3000
#   ./run.sh --help                this message
#
# Examples:
#   ./run.sh new bg-01-04          # creates empty authored.yaml + recipe.json
#   # ... edit those two files ...
#   ./run.sh bg-01-04              # render it
#   ./run.sh web                   # browse channels + render from the browser
set -euo pipefail

REPO="$(cd "$(dirname "$0")" && pwd)"
CHANNEL="gita"   # TODO: make this an arg once a second channel ships

usage() {
  sed -n '2,/^set -euo pipefail/p' "$0" | sed 's/^# \?//; /set -euo/d'
  exit 0
}

cmd="${1:-}"
case "$cmd" in
  ""|--help|-h|help) usage ;;

  web)
    if [ ! -x "$REPO/.venv/bin/python" ]; then
      echo "no .venv found — run: uv pip install -e \".[web]\"" >&2
      exit 1
    fi
    if ! "$REPO/.venv/bin/python" -c "import fastapi, uvicorn" 2>/dev/null; then
      echo "web deps missing — installing fastapi + uvicorn..."
      uv pip install -e ".[web]"
    fi
    PORT="${PORT:-3000}" exec "$REPO/.venv/bin/python" -m web.app
    ;;

  list)
    echo "Episodes in content/$CHANNEL/:"
    for d in "$REPO/content/$CHANNEL"/*/; do
      [ -d "$d" ] || continue
      id=$(basename "$d")
      [[ "$id" == _* ]] && continue   # skip _slokas and other underscore-prefix dirs
      has_mp4="  "
      [ -f "$d/remotion.mp4" ] && has_mp4="✓ "
      has_auth="  "
      [ -f "$d/authored.yaml" ] && has_auth="A"
      has_recipe="  "
      [ -f "$REPO/remotion/public/recipes/$id.json" ] && has_recipe="R"
      printf "  %s %s%s  %s\n" "$has_mp4" "$has_auth" "$has_recipe" "$id"
    done
    echo ""
    echo "  Legend: ✓ rendered mp4 · A authored.yaml · R recipe.json"
    exit 0
    ;;

  new)
    id="${2:-}"
    if [ -z "$id" ]; then
      echo "usage: ./run.sh new <episode-id>" >&2
      exit 2
    fi
    AUTH="$REPO/content/$CHANNEL/$id/authored.yaml"
    RECIPE="$REPO/remotion/public/recipes/$id.json"
    if [ -f "$AUTH" ] || [ -f "$RECIPE" ]; then
      echo "already exists:"
      [ -f "$AUTH" ] && echo "  $AUTH"
      [ -f "$RECIPE" ] && echo "  $RECIPE"
      echo "refusing to overwrite. Edit them in place or rm them first."
      exit 1
    fi
    mkdir -p "$(dirname "$AUTH")" "$(dirname "$RECIPE")"
    cat > "$AUTH" <<EOF
# $AUTH
# Edit, then: ./run.sh $id
topic: "<episode title>"
opener: "<spoken over the title card, ~2 sec>"

facts:
  - claim: "<one-sentence claim>"
    source: "<citation / URL>"
    verified: true

script:
  hook_variants:
    - {text: "<under 12 words, period at end>", score: 8.5}
  setup: >-
    <2–3 sentences setting the scene>
  beats:
    - >-
      <sentence 1 of the argument>
    - >-
      <sentence 2 — the twist>
    - >-
      <sentence 3 — the implication>
  payoff: "<one-sentence conclusion>"
  loop_line: "<~8-word callback>"
  keywords: [kw1, kw2, kw3]

metadata:
  title: "<YouTube title under 60 chars>"
  tags: [tag1, tag2]
EOF
    cat > "$RECIPE" <<EOF
{
  "verse_id": "$id",
  "channel_bug": "G",
  "audio": "$id/voice.wav",
  "timings": "$id/timings.json",
  "scenes": [
    { "type": "title", "from": 0.0, "to": 3.5,
      "props": { "book_chip": "<BOOK · ID>", "deva": ["<line 1>"], "latin": "<Latin subtitle>" } },
    { "type": "hook", "from": 3.5, "to": 8.0,
      "props": { "eyebrow": "<small line>", "headline": "<BIG>", "chip": "<chip>" } },
    { "type": "outro", "from": 40.0, "to": 46.0,
      "props": { "left_char": "krishna", "right_char": "arjuna", "halo_svg": "lotus",
                 "headline": "<final line>", "chips": ["<chip 1>", "<chip 2>"] } }
  ]
}
EOF
    echo "created:"
    echo "  $AUTH"
    echo "  $RECIPE"
    echo ""
    echo "edit both, then: ./run.sh $id"
    exit 0
    ;;

  *)
    # anything else → treat as an episode id and render
    exec "$REPO/bin/render-verse" "$cmd"
    ;;
esac
