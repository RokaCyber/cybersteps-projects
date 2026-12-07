#!/bin/bash
# game_logic.sh - Custom Game Protocol Engine
#
# When a client connects, ncat binds the socket to this script's stdin/stdout.
# Reading from stdin reads from the network; writing to stdout writes to the network.

# The server's pre-specified move is passed as the first argument when launched
SERVER_MOVE=$(echo "$1" | tr '[:lower:]' '[:upper:]')

# Send an internal log line to Kali's local terminal (stderr) so we can see connections
echo "[+] Connection received. Server choice is: $SERVER_MOVE" >&2

# 1. SEND WELCOME
echo "HELO:SERVER:WELCOME:Welcome to the Rock-Paper-Scissors server!"

# 2. THE MAIN READ LOOP
while read -r line; do
    # Strip carriage returns (common when Windows clients connect)
    line=$(echo "$line" | tr -d '\r')

    # Log incoming packet data to local Kali terminal for debugging
    echo "[DEBUG RX]: $line" >&2

    # ------------------ CHALLENGE ------------------
    # Parse COMMAND, SENDER, and PAYLOAD here.
    cmd=$(echo "$line" | cut -d':' -f1)
    sender=$(echo "$line" | cut -d':' -f2)
    payload=$(echo "$line" | cut -d':' -f3 | tr '[:lower:]' '[:upper:]')

    # Handle protocol commands
    case "$cmd" in
        HELO)
            echo "HELO:SERVER:ACK:Successfully registered as $sender"
            ;;
        PLAY)
            # Validate player move
            if [[ "$payload" != "ROCK" && "$payload" != "PAPER" && "$payload" != "SCISSORS" ]]; then
                echo "ERROR:INVALID_MOVE:Invalid move. Please use ROCK, PAPER, or SCISSORS."
            else
                # Compare the player's move against $SERVER_MOVE
                if [ "$payload" = "$SERVER_MOVE" ]; then
                    echo "STAT:Server:TIE:It's a tie! Both chose $SERVER_MOVE."
                elif { [ "$payload" = "ROCK" ] && [ "$SERVER_MOVE" = "SCISSORS" ]; } || \
                     { [ "$payload" = "PAPER" ] && [ "$SERVER_MOVE" = "ROCK" ]; } || \
                     { [ "$payload" = "SCISSORS" ] && [ "$SERVER_MOVE" = "PAPER" ]; }; then
                    echo "STAT:Server:WIN:You win! $payload beats $SERVER_MOVE."
                else
                    echo "STAT:Server:LOSE:You lose! $SERVER_MOVE beats $payload."
                fi
            fi
            ;;
        *)
            echo "ERROR:UNKNOWN_CMD:Unknown or unsupported command."
            ;;
    esac
    # -----------------------------------------------
done