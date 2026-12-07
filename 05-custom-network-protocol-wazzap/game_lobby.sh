#!/bin/bash
# game_lobby.sh - 1v1 Matchmaking with Safe Barrier Sync & Cache Cleanup

P1_JOINED="/tmp/p1_joined"
P2_JOINED="/tmp/p2_joined"
P1_MOVE="/tmp/p1_move"
P2_MOVE="/tmp/p2_move"
P2_RESULT="/tmp/p2_result"
SYNC_FILE="/tmp/game_sync"
LOCKDIR="/tmp/game_lock"

# --- PULIZIA AGGRESSIVA DELLA CACHE ---
cleanup_on_exit() {
    rm -f "$P1_JOINED" "$P2_JOINED" "$P1_MOVE" "$P2_MOVE" "$P2_RESULT" "$SYNC_FILE"
    rm -rf "$LOCKDIR"
}

trap cleanup_on_exit EXIT INT TERM

# Pulizia preventiva all'avvio se la lobby è completamente vuota
if [ ! -f "$P1_JOINED" ] && [ ! -f "$P2_JOINED" ]; then
    rm -f "$P1_MOVE" "$P2_MOVE" "$P2_RESULT" "$SYNC_FILE"
    rm -rf "$LOCKDIR"
fi

while ! mkdir "$LOCKDIR" 2>/dev/null; do
    sleep 0.1
done

# --- 1. LOBBY MANAGEMENT ---
if [ ! -f "$P1_JOINED" ]; then
    PLAYER="P1"
    touch "$P1_JOINED"
    rm -rf "$LOCKDIR"

    echo "SERVER: Welcome! You are Player 1. Waiting for Player 2 ..."
    while [ ! -f "$P2_JOINED" ]; do
        sleep 1
    done
    echo "SERVER: Player 2 has joined! Match starts now."
elif [ ! -f "$P2_JOINED" ]; then
    PLAYER="P2"
    touch "$P2_JOINED"
    rm -rf "$LOCKDIR"

    echo "SERVER: Welcome! You are Player 2. Match starts now."
else
    rm -rf "$LOCKDIR"
    echo "SERVER: Lobby is full. Try later."
    exit 1
fi

ROUND=1

# --- 2. MAIN CONTINUOUS LOOP ---
while true; do
    echo "--- ROUND $ROUND ---"
    echo "SERVER: Type your move (ROCK, PAPER, or SCISSORS):"

    if ! read -r input; then
        break
    fi

    line=$(echo "$input" | tr -d '\r' | tr '[:lower:]' '[:upper:]')
    [ -z "$line" ] && continue

    if [[ "$line" == *":"* ]]; then
        move=$(echo "$line" | awk -F':' '{print $NF}')
    else
        move="$line"
    fi

    if [[ "$move" != "ROCK" && "$move" != "PAPER" && "$move" != "SCISSORS" ]]; then
        echo "ERROR: Invalid move ($move). Please use ROCK, PAPER, or SCISSORS."
        continue
    fi

    # --- 3. LOGICA DI GIOCO E SINCRONIZZAZIONE ---
    if [ "$PLAYER" = "P1" ]; then
        rm -f "$P2_RESULT" "$SYNC_FILE"
        echo "$move" > "$P1_MOVE"
        echo "SERVER: Move '$move' registered. Waiting for Player 2 ..."

        while [ ! -f "$P2_MOVE" ]; do
            sleep 0.5
        done
        OPP_MOVE=$(cat "$P2_MOVE")
        MY_MOVE="$move"

        # Calcolo esiti
        if [ "$MY_MOVE" = "$OPP_MOVE" ]; then
            RES_P1="RESULT: TIE! Both chose $MY_MOVE."
            RES_P2="RESULT: TIE! Both chose $MY_MOVE."
        elif { [ "$MY_MOVE" = "ROCK" ] && [ "$OPP_MOVE" = "SCISSORS" ]; } || \
             { [ "$MY_MOVE" = "PAPER" ] && [ "$OPP_MOVE" = "ROCK" ]; } || \
             { [ "$MY_MOVE" = "SCISSORS" ] && [ "$OPP_MOVE" = "PAPER" ]; }; then
            RES_P1="RESULT: YOU WIN! ($MY_MOVE beats $OPP_MOVE)"
            RES_P2="RESULT: YOU LOSE! ($MY_MOVE beats $OPP_MOVE)"
        else
            RES_P1="RESULT: YOU LOSE! ($OPP_MOVE beats $MY_MOVE)"
            RES_P2="RESULT: YOU WIN! ($MY_MOVE beats $OPP_MOVE)"
        fi

        echo "$RES_P2" > "$P2_RESULT"
        echo "$RES_P1"
    else
        echo "$move" > "$P2_MOVE"
        echo "SERVER: Move '$move' registered. Waiting for evaluation ..."

        while [ ! -f "$P2_RESULT" ]; do
            sleep 0.5
        done
        cat "$P2_RESULT"
    fi

    # --- 4. BARRIER SYNC CON GREP -Q ---
    echo "$PLAYER" >> "$SYNC_FILE"

    while true; do
        if grep -q "P1" "$SYNC_FILE" 2>/dev/null && grep -q "P2" "$SYNC_FILE" 2>/dev/null; then
            break
        fi
        sleep 0.2
    done

    # Pausa e sincronizzazione extra dell'output
    sleep 0.3

    # Pulizia della cache di round
    rm -f "$P1_MOVE" "$P2_MOVE" "$P2_RESULT" "$SYNC_FILE"

    echo "SERVER: Round $ROUND completed successfully!"
    ROUND=$((ROUND + 1))
    echo ""
done