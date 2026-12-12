# LOCAL AI · OLLAMA + CLAUDE

**How it works:** the local model prepares, then Claude finishes.

| Step | Who | Where | What happens |
|---|---|---|---|
| 1 | **Ollama** (qwen3.5:9b) | Mac mini | Reads each page of the live site and writes a review per page: verdict, top 5 fixes, copy rewrites, navigation/UX notes, and things to double-check. |
| 2 | You | Finder | Open `LaCie/LOCAL-AI/INBOX/site-review/<date>/00-SUMMARY.md` and skim it. Delete any note you disagree with. |
| 3 | **Claude** | claude.ai | Attach the folder (or just the summary) and say **"apply the local review"**. Claude checks every note against the real page, applies what holds, and pushes. Anything that's wrong, invented or against the house rules gets thrown out. |

The local model reads only text, which makes it cheap. Claude is still the one that sees the pages, checks the facts and owns the design. That keeps tokens down without lowering quality.

## RUN IT (Mac mini, Terminal)

```bash
# one time: get the script
curl -O https://tigrestudiodesign.github.io/tools/local-ai/tigre_local_review.py

# make sure Ollama is open (menu-bar llama icon), then:
python3 tigre_local_review.py --list                    # see the 28 pages
python3 tigre_local_review.py --pages talus ohm         # try two pages first (~2–4 min each on an M1)
python3 tigre_local_review.py                           # the whole site (~1–2 h; leave it running)
```

Or double-click `Tigre Local Review.command`. It runs the whole site with the defaults.

Options: `--model qwen3.5:9b` (any model you've pulled), `--out ~/LOCAL-AI/INBOX` (if the LaCie isn't plugged in),
`--chars 8000` (send less text if a page is too slow), `--timeout 900`.

## WHAT TO TRY NEXT (learning path)

1. **Compare models:** run the same two pages with `--model qwen3.5:9b` and another model you pull (e.g. `gemma3:12b`), then ask Claude which notes held up.
2. **Edit the prompt:** `HOUSE` and `ASK` at the top of the script are plain English. Change them and see how the reviews change. This is the core skill of prompt engineering.
3. **Score it:** after Claude applies a review, look at what Claude rejected. That shows you what the 9B model still gets wrong (invented facts, missing layout context).
