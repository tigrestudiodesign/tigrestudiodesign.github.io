#!/bin/bash
# Double-click on the Mac mini: runs the Ollama site review for every page.
cd "$(dirname "$0")"
OUT="/Volumes/LaCie/LOCAL-AI/INBOX"; [ -d /Volumes/LaCie ] || OUT="$HOME/LOCAL-AI/INBOX"
python3 tigre_local_review.py --out "$OUT"
echo; read -n 1 -s -r -p "Done. Press any key to close."
