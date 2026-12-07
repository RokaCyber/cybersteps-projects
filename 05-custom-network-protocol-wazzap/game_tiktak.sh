#!/bin/bash
# game_tiktak.sh - 1v1 Tic-Tac-Toe with flawless rematch synchronization

P1_JOINED="/tmp/ttt_p1_joined"
P2_JOINED="/tmp/ttt_p2_joined"
BOARD_FILE="/tmp/ttt_board"
TURN_FILE="/tmp/ttt_turn"
LOCKDIR="/tmp/ttt_lock"
READY_FILE="/tmp/ttt_ready"

# --- PULIZIA AGGRESSIVA DELLA CACHE ALL'USCITARE DEFINITIVO ---
cleanup_on_exit() {
    rm -f "$P1_JOINED" "$P2_JOINED" "$BOARD_FILE" "$TURN_FILE" "$READY_FILE"
    rm -rf "$LOCKDIR"
    echo "SERVER: Tic-Tac-Toe session closed. Cache cleaned."
}

trap cleanup_on_exit EXIT INT TERM

# Inizializzazione della lobby se vuota
if [ ! -f "$P1_JOINED" ] && [ ! -f "$P2_JOINED" ]; then
    rm -f "$BOARD_FILE" "$TURN_FILE" "$READY_FILE"
    rm -rf "$LOCKDIR"
fi

while ! mkdir "$LOCKDIR" 2>/dev/null; do
    sleep 0.1
done

# --- 1. LOBBY MANAGEMENT (Eseguito una sola volta all'ingresso) ---
if [ ! -f "$P1_JOINED" ]; then
    PLAYER="P1"
    SYMBOL="X"
    touch "$P1_JOINED"
    echo "........." > "$BOARD_FILE"
    echo "P1" > "$TURN_FILE"
    rm -rf "$LOCKDIR"

    echo "SERVER: Welcome! You are Player 1 (X). Waiting for Player 2 ..."
    while [ ! -f "$P2_JOINED" ]; do
        sleep 1
    done
    echo "SERVER: Player 2 has joined! Match starts now."
elif [ ! -f "$P2_JOINED" ]; then
    PLAYER="P2"
    SYMBOL="O"
    touch "$P2_JOINED"
    rm -rf "$LOCKDIR"

    echo "SERVER: Welcome! You are Player 2 (O). Match starts now."
else
    rm -rf "$LOCKDIR"
    echo "SERVER: Lobby is full. Try later."
    exit 1
fi

# Funzione per stampare la griglia ASCII dinamica con le coordinate guida
render_board() {
    local b=$(cat "$BOARD_FILE" 2>/dev/null)
    [ -z "$b" ] && b="........."

    local c0=${b:0:1}; c0=${c0//\./ }
    local c1=${b:1:1}; c1=${c1//\./ }
    local c2=${b:2:1}; c2=${c2//\./ }
    local c3=${b:3:1}; c3=${c3//\./ }
    local c4=${b:4:1}; c4=${c4//\./ }
    local c5=${b:5:1}; c5=${c5//\./ }
    local c6=${b:6:1}; c6=${c6//\./ }
    local c7=${b:7:1}; c7=${c7//\./ }
    local c8=${b:8:1}; c8=${c8//\./ }

    echo ""
    echo "   GUIDA [Row][Col]   |   TABELLONE ATTUALE"
    echo "     11 | 12 | 13     |     $c0 | $c1 \vert{}$c2 "
    echo "   -----+----+-----   |    ---+---+---"
    echo "     21 | 22 | 23     |     $c3 | $c4 \vert{}$c5 "
    echo "   -----+----+-----   |    ---+---+---"
    echo "     31 | 32 | 33     |     $c6 | $c7 \vert{}$c8 "
    echo ""
}

# Funzione di controllo vittoria
check_winner() {
    local b=$(cat "$BOARD_FILE" 2>/dev/null)
    local lines=(
        "0 1 2" "3 4 5" "6 7 8" # Righe
        "0 3 6" "1 4 7" "2 5 8" # Colonne
        "0 4 8" "2 4 6"         # Diagonali
    )

    for line in "${lines[@]}"; do
        read -r i1 i2 i3 <<< "$line"
        local ch1=${b:$i1:1}
        local ch2=${b:$i2:1}
        local ch3=${b:$i3:1}

        if [ "$ch1" != "." ] && [ "$ch1" = "$ch2" ] && [ "$ch2" = "$ch3" ]; then
            echo "$ch1"
            return 0
        fi
    done

    if [[ "$b" != *"."* ]] && [ -n "$b" ]; then
        echo "DRAW"
        return 0
    fi

    echo "NONE"
    return 1
}

# --- CICLO GLOBALE DI PARTITA E REMATCH ---
while true; do
    # Reset sincronizzato del tabellone e del turno per la nuova partita
    if [ "$PLAYER" = "P1" ]; then
        echo "........." > "$BOARD_FILE"
        echo "P1" > "$TURN_FILE"
    else
        # P2 aspetta che P1 resetti il tabellone
        while true; do
            b_check=$(cat "$BOARD_FILE" 2>/dev/null)
            t_check=$(cat "$TURN_FILE" 2>/dev/null)
            if [ "$b_check" = "........." ] && [ "$t_check" = "P1" ]; then
                break
            fi
            sleep 0.3
        done
    fi

    # --- 2. MAIN GAME LOOP ---
    while true; do
        winner=$(check_winner)
        if [ "$winner" != "NONE" ]; then
            break
        fi

        render_board

        current_turn=$(cat "$TURN_FILE" 2>/dev/null)
        if [ "$current_turn" != "$PLAYER" ]; then
            echo "SERVER: Waiting for opponent's move ..."
            last_board=$(cat "$BOARD_FILE" 2>/dev/null)

            while true; do
                sleep 0.3
                current_board=$(cat "$BOARD_FILE" 2>/dev/null)

                if [ "$current_board" != "$last_board" ]; then
                    render_board
                    last_board="$current_board"
                fi

                current_turn=$(cat "$TURN_FILE" 2>/dev/null)
                winner=$(check_winner)
                if [ "$current_turn" = "$PLAYER" ] \vert{}\vert{} [ "$winner" != "NONE" ]; then
                    break
                fi
            done

            winner=$(check_winner)
            if [ "$winner" != "NONE" ]; then
                break
            fi
        fi

        echo "SERVER: Your turn ($SYMBOL). Enter coordinates [Row][Col] (e.g. 11, 22, 33) or QUIT:"
        if ! read -r input; then
            break 2
        fi

        clean_input=$(echo "$input" | tr -d '\r' | tr '[:lower:]' '[:upper:]')
        if [ "$clean_input" = "QUIT" ] \vert{}\vert{} [ "$clean_input" = "EXIT" ]; then
            echo "SERVER: Exiting game."
            break 2
        fi

        if [[ ! "$clean_input" =~ ^[1-3][1-3]$ ]]; then
            echo "ERROR: Invalid format. Use row and col from 1 to 3 (e.g., 11, 22, 33)."
            continue
        fi

        row=${clean_input:0:1}
        col=${clean_input:1:1}
        index=$(( (row - 1) * 3 + (col - 1) ))

        board_str=$(cat "$BOARD_FILE" 2>/dev/null)
        target_char=${board_str:$index:1}
        if [ "$target_char" != "." ]; then
            echo "ERROR: Cell already occupied! Choose an empty spot."
            continue
        fi

        new_board="${board_str:0:index}${SYMBOL}${board_str:index+1}"
        echo "$new_board" > "$BOARD_FILE"

        res=$(check_winner)
        if [ "$res" != "NONE" ]; then
            break
        fi

        if [ "$PLAYER" = "P1" ]; then
            echo "P2" > "$TURN_FILE"
        else
            echo "P1" > "$TURN_FILE"
        fi
        echo "SERVER: Move registered. Waiting for opponent ..."
        echo ""
    done

    # --- 3. FINE PARTITA & RICHIESTA REMATCH ---
    render_board
    final_res=$(check_winner)
    if [ "$final_res" = "$SYMBOL" ]; then
        echo "🎉 RESULT: YOU WIN!"
    elif [ "$final_res" = "DRAW" ]; then
        echo "🤝 RESULT: IT'S A DRAW!"
    else
        echo "😢 RESULT: YOU LOSE!"
    fi

    echo ""
    echo "SERVER: Match ended. Do you want to play again? (YES / EXIT):"
    if ! read -r rematch_input; then
        break
    fi

    rematch_clean=$(echo "$rematch_input" | tr -d '\r' | tr '[:lower:]' '[:upper:]')
    if [[ "$rematch_clean" != "YES" && "$rematch_clean" != "Y" ]]; then
        echo "SERVER: Closing connection. Goodbye!"
        break
    fi

    echo "SERVER: Waiting for other player to accept rematch ..."
    # Gestione pulita e sicura del file di pronto
    while ! mkdir "$LOCKDIR" 2>/dev/null; do
        sleep 0.1
    done
    echo "$PLAYER" >> "$READY_FILE"
    rm -rf "$LOCKDIR"

    # Sincronizzazione per il rematch: aspetta che entrambi siano pronti
    while true; do
        if grep -q "P1" "$READY_FILE" 2>/dev/null && grep -q "P2" "$READY_FILE" 2>/dev/null; then
            break
        fi
        sleep 0.5
    done

    # P1 pulisce il file ready per il prossimo eventuale rematch
    if [ "$PLAYER" = "P1" ]; then
        rm -f "$READY_FILE"
    fi

    echo "SERVER: Rematch accepted! Starting new game ..."
    echo ""
done