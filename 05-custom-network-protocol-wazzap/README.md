# Wazzap – Custom Application-Layer Game Protocol & Packet Dissection

## Objective
Design, implement, expose, and analyze a custom colon-delimited (`:`) TCP application-layer protocol from scratch using raw sockets (`ncat`) and Bash on Kali Linux, without relying on high-level networking libraries.

## Architecture & Tech Stack
* **Server Engine (Kali Linux):** Bash script (`game_logic.sh`) bound to incoming TCP sockets via `ncat -lk -p 12345 -c` (`stdin`/`stdout` stream processing)
* **Client Interface:** Manual raw socket interaction using `ncat` from the host machine
* **Global Tunneling:** Public TCP exposure over the internet via **Pinggy** SSH tunneling
* **Packet Analysis (Optional):** Custom **Wireshark Lua dissector** (`rps_dissector.lua`) parsing custom protocol fields on TCP port `12345`

## Protocol Specification
* **Handshake:** `HELO:<Username>`
* **Turn Submission:** `PLAY:<Username>:<MOVE>` (`ROCK`, `PAPER`, or `SCISSORS`)
* **Game Verdict:** `STAT:Server:<VERDICT>:<Description>` (`WIN`, `LOSE`, or `TIE`)
* **Error Handling:** `ERROR:<Type>:<Description>` (input sanitization, case normalization, and graceful rejection of invalid commands/moves)

## Key Takeaways
* Built a stateful text-based network protocol handling newline delimiters, carriage-return stripping (`\r`), input normalization, and validation.
* Tested local socket plumbing (including `ufw` firewall rules) and remote WAN connectivity via SSH port forwarding.
* *(Optional)* Extended the server with file-based IPC (`/tmp/`) for multiplayer matchmaking / Tic-Tac-Toe state tracking and authored a Wireshark Lua dissector to inspect live traffic.

## Included Files
* `wazzap-protocol-report.pdf` – Project summary report containing the protocol specification sheet, live `ncat` + Pinggy match screenshots, and Wireshark packet dissection evidence.
* `game_logic.sh` – Bash game server engine handling protocol parsing and match evaluation.
* `rps_dissector.lua` – Custom Wireshark Lua dissector for decoding RPS protocol traffic *(remove this line if not uploaded)*.