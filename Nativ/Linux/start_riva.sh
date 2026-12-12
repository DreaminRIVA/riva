#!/usr/bin/env bash
# ===========================================================================
# Startskript fuer Das Schwarze Auge: Schatten ueber Riva (Nativer Linux-Port)
# ===========================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PORT_BIN_NAME="${PORT_BIN_NAME:-RIVA_PORT_WICHTIG}"
PROBENLOG="${PROBENLOG:-0}"

EXTRA_ARGS=()
SPIELPFAD="${SPIELPFAD:-${DSA_GAMEDIR:-${DSA_GAME_DIR:-}}}"

has_riva_data() {
    local d="$1"
    [[ -d "$d" ]] || return 1
    if [[ -f "$d/DATA/RIVA.ALF" || -f "$d/data/riva.alf" || -f "$d/DATA/riva.alf" || -f "$d/RIVA.EXE" || -f "$d/riva.exe" ]]; then
        return 0
    fi
    return 1
}

while [[ $# -gt 0 ]]; do
    case "$1" in
        --probenlog|log)
            PROBENLOG=1
            shift
            ;;
        --kein-intro|--skip-intro)
            export RIVA_SKIP_INTRO=1
            EXTRA_ARGS+=("$1")
            shift
            ;;
        *)
            if [[ -z "$SPIELPFAD" ]] && has_riva_data "$1"; then
                SPIELPFAD="$(cd "$1" && pwd)"
            else
                EXTRA_ARGS+=("$1")
            fi
            shift
            ;;
    esac
done

# 1. Gemerkten Pfad aus SPIELPFAD.txt pruefen
if [[ -z "$SPIELPFAD" ]]; then
    for sp_file in "$SCRIPT_DIR/SPIELPFAD.txt" "$SCRIPT_DIR/../SPIELPFAD.txt" "$SCRIPT_DIR/../../SPIELPFAD.txt" "$SCRIPT_DIR/../../../SPIELPFAD.txt"; do
        if [[ -f "$sp_file" ]]; then
            raw_line="$(grep -v '^[[:space:]]*[#;]' "$sp_file" | head -n 1 | tr -d '\r\n' || true)"
            raw_line="${raw_line#gamedir=}"
            if [[ "$raw_line" =~ ^([A-Za-z]):[\\/](.*)$ ]]; then
                drv="$(printf '%s' "${BASH_REMATCH[1]}" | tr 'A-Z' 'a-z')"
                rest="${BASH_REMATCH[2]//\\//}"
                raw_line="/mnt/$drv/$rest"
            fi
            if [[ -n "$raw_line" ]] && has_riva_data "$raw_line"; then
                SPIELPFAD="$(cd "$raw_line" && pwd)"
                break
            fi
        fi
    done
fi

# 2. Automatische Erkennung ueblicher GOG-, Steam-, Lutris-, Heroic- und Projekt-Orte
if [[ -z "$SPIELPFAD" ]]; then
    for cand in \
        "$PWD" \
        "$SCRIPT_DIR" \
        "$SCRIPT_DIR/Original" \
        "$SCRIPT_DIR/../Original" \
        "$SCRIPT_DIR/../../Original" \
        "$SCRIPT_DIR/../../../Original" \
        "$HOME/GOG Games/Realms of Arkania 3" \
        "$HOME/GOG Games/Realms of Arkania - Shadows over Riva" \
        "$HOME/GOG Games/Das Schwarze Auge - Schatten ueber Riva" \
        "$HOME/.local/share/Steam/steamapps/common/Realms of Arkania 3" \
        "$HOME/.local/share/Steam/steamapps/common/Realms of Arkania - Shadows over Riva" \
        "$HOME/.steam/steam/steamapps/common/Realms of Arkania 3" \
        "$HOME/Games/Heroic/Realms of Arkania 3" \
        "$HOME/Games/Realms of Arkania 3" \
        "$HOME/Spiele/Realms of Arkania 3" \
        "$HOME/.wine/drive_c/GOG Games/Realms of Arkania 3"; do
        if has_riva_data "$cand"; then
            SPIELPFAD="$(cd "$cand" && pwd)"
            break
        fi
    done
fi

if [[ -z "$SPIELPFAD" ]]; then
    echo "[FEHLER] DATA/RIVA.ALF bzw. RIVA.EXE wurde nicht gefunden!" >&2
    echo "Bitte setzen Sie die Umgebungsvariable SPIELPFAD auf den Ordner Ihres Originalspiels" >&2
    echo "oder uebergeben Sie den Pfad als Parameter:" >&2
    echo "  ./Riva_starten_WICHTIGE_FIXES.sh \"/pfad/zu/Realms of Arkania 3\"" >&2
    exit 1
fi

# 3. Port-Binary suchen (in bin/, lokal oder in build/)
PORT_BIN=""
for b_cand in \
    "$SCRIPT_DIR/bin/$PORT_BIN_NAME" \
    "$SCRIPT_DIR/$PORT_BIN_NAME" \
    "$SCRIPT_DIR/build/$PORT_BIN_NAME" \
    "$SCRIPT_DIR/../build/$PORT_BIN_NAME"; do
    if [[ -x "$b_cand" || -f "$b_cand" ]]; then
        PORT_BIN="$b_cand"
        break
    fi
done

if [[ -z "$PORT_BIN" ]]; then
    echo "[FEHLER] $PORT_BIN_NAME konnte nicht unter bin/ oder build/ gefunden werden." >&2
    exit 1
fi

# 4. Pruefen, ob der Spielordner beschreibbar ist; sonst Spielstaende/PROBEN.CSV umleiten
SAVEDIR="$SPIELPFAD"
REDIRECTED=0
if [[ "${DSA_FORCE_READONLY_GAMEDIR:-0}" == "1" ]]; then
    REDIRECTED=1
elif ! touch "$SPIELPFAD/.riva_wtest_$$.tmp" 2>/dev/null; then
    REDIRECTED=1
else
    rm -f "$SPIELPFAD/.riva_wtest_$$.tmp"
fi

if [[ "$REDIRECTED" == "1" ]]; then
    BIN_DIR="$(cd "$(dirname "$PORT_BIN")" && pwd)"
    SAVEDIR="${DSA_SAVE_DIR:-$BIN_DIR/Spielstaende}"
    export DSA_SAVE_DIR="$SAVEDIR"
    mkdir -p "$SAVEDIR/GAMES" "$SAVEDIR/TEMP" "$SAVEDIR/CTEMP"
    echo "[HINWEIS] Der Spielordner \"$SPIELPFAD\" ist nicht beschreibbar."
    echo "          Spielstaende und PROBEN.CSV werden umgeleitet nach: \"$SAVEDIR\""
fi

# 5. Probenlog: alte PROBEN.CSV archivieren, bei PROBENLOG=1 Live-Fenster starten
LOGTAG="Fix_Wichtig"
[[ "$PORT_BIN_NAME" == *ALLES* ]] && LOGTAG="Fix_Alles"
[[ "$PORT_BIN_NAME" == *ORIG* ]]  && LOGTAG="Original"

CSV_DATEI="$SAVEDIR/PROBEN.CSV"
if [[ -f "$CSV_DATEI" && ! -s "$CSV_DATEI" ]]; then
    rm -f "$CSV_DATEI"
fi
if [[ -s "$CSV_DATEI" ]]; then
    mkdir -p "$SCRIPT_DIR/Probenlogs"
    TS="$(date -r "$CSV_DATEI" +%Y-%m-%d_%H-%M-%S 2>/dev/null || date +%Y-%m-%d_%H-%M-%S)"
    if [[ "$SAVEDIR/Probenlogs" != "$SCRIPT_DIR/Probenlogs" ]]; then
        mkdir -p "$SAVEDIR/Probenlogs" 2>/dev/null || true
        cp -f "$CSV_DATEI" "$SAVEDIR/Probenlogs/PROBEN_${LOGTAG}_${TS}.CSV" 2>/dev/null || true
    fi
    mv -f "$CSV_DATEI" "$SCRIPT_DIR/Probenlogs/PROBEN_${LOGTAG}_${TS}.CSV" 2>/dev/null || rm -f "$CSV_DATEI"
fi

PLOG_PID=""
cleanup() {
    if [[ -n "$PLOG_PID" ]]; then
        kill "$PLOG_PID" 2>/dev/null || true
    fi
}
trap cleanup EXIT

if [[ "$PROBENLOG" == "1" ]]; then
    : > "$CSV_DATEI"
    PY_FENSTER=""
    for p_cand in \
        "$SCRIPT_DIR/Probenlog/probenlog_fenster.py" \
        "$SCRIPT_DIR/../Probenlog/probenlog_fenster.py" \
        "$SCRIPT_DIR/probenlog_fenster.py"; do
        if [[ -f "$p_cand" ]]; then
            PY_FENSTER="$p_cand"
            break
        fi
    done
    if [[ -n "$PY_FENSTER" && "${DSA_NO_PROBENLOG_WINDOW:-0}" != "1" ]]; then
        python3 "$PY_FENSTER" "$CSV_DATEI" &
        PLOG_PID=$!
    fi
fi

# 6. Starten (K116, Paket 1.0.1)
#    Standard: ueber den mitgelieferten Lader lib/glibc/ld-linux.so.2 mit der mitgelieferten 32-Bit-glibc.
#    So braucht das Spiel keine 32-Bit-Pakete des Systems und laeuft auch mit aelterer System-glibc.
#    RIVA_SYSTEM_GLIBC=1: stattdessen direkt starten (32-Bit-glibc des Systems ab 2.38, z. B. Paket libc6-i386).
#    Alle uebrigen Bibliotheken (SDL2, X11, Wayland, PulseAudio, ALSA ...) kommen in beiden Faellen aus lib/.
LIB_DIR="$SCRIPT_DIR/lib"
LADER="$LIB_DIR/glibc/ld-linux.so.2"
# Fensterklasse fuer Taskleiste/Fensterverwaltung (sonst "ld-linux.so.2" beim Start ueber den Lader)
export SDL_VIDEO_X11_WMCLASS="${SDL_VIDEO_X11_WMCLASS:-$PORT_BIN_NAME}"
export SDL_VIDEO_WAYLAND_WMCLASS="${SDL_VIDEO_WAYLAND_WMCLASS:-$PORT_BIN_NAME}"

echo "Starte Schatten ueber Riva ($PORT_BIN_NAME) mit Spieldaten aus: \"$SPIELPFAD\""
if [[ "${RIVA_SYSTEM_GLIBC:-0}" != "1" && -f "$LADER" ]]; then
    [[ -x "$LADER" ]] || chmod +x "$LADER" 2>/dev/null || true
    "$LADER" --library-path "$LIB_DIR/glibc:$LIB_DIR" "$PORT_BIN" --gamedir "$SPIELPFAD" "${EXTRA_ARGS[@]}"
    exit $?
fi
"$PORT_BIN" --gamedir "$SPIELPFAD" "${EXTRA_ARGS[@]}"
