# Daily improvement runbook (Tigre Studio portfolio)

Layout (Dec 4 2026): `/` is the Tigre Field home (`index.html`, cases at `#/work/<slug>`); the full portfolio is `full/index.html` (all pages are JS templates routed by `#hash`, paths `../img/`); case studies live in their own folders (`pantera/`, `city-shells/`, `ohm/`, ...). Images in `img/`, PDFs in `downloads/`.
Live: https://tigrestudio.co/ · Mirror: claude.ai artifact `847d3d62-0b4d-4884-8882-b925a16c168e` (shared "public", title "Henry Ortega · Portfolio").

## House style (Henry's rules)
- Headers in ALL CAPS. Peter Tarka feel: technical but fun, hot orange accent (#FF5A1F), technical micro-type, grid backdrops, knurled hardware.
- Tigre brand: ink #0B0B0C, paper #F2EEE6, the T mark on a 24 x 28 grid, the mirrored spectrum stripe (amber at centre).
- Henry (Dec 11 2026, asked repeatedly): dark headers in the full portfolio use the LIVE Tigre Field, the same animated coat as the homepage, not the static stripe image. It is system/tigre-field.js, switched on by `data-field` on the section's `<img class="stripes">` (the image stays only as the no-WebGL fallback). Keep it on the portfolio hero, Index of Figures and Contact; any new dark header should get it too. Never remove it or go back to the static image.
- Never publish Nike-proprietary specifics. Never render, animate or extend other companies' characters, logos, liveries or campaign art (Sanrio, F1 teams, sponsors, Uniqlo/Coca-Cola/Vans/Adidas posters). Improve those pages only through layout, copy, credits and Henry's own technique.
- Every image must come from geometry Henry or Claude actually built. No generated images.
  One exception, asked for by Henry (Dec 24 2026, replaces the Dec 12 rule): the MOOD FIELD sections (`<section data-tmood data-tmood-slug>` + `mood/mood.js`) show Henry's own AI-generated moodboards, 10 images per project (16 on the six pages that had 16 before) in `mood/img/<slug>/01.webp`..., labelled "REFERENCE · NOT GEOMETRY" and "AI-generated reference". Keep the label, never move these images into the project's own image slots, never present them as renders. The Tatiana Tsiguleva / MJ Pro images are gone: do not bring them back. JS pages (full/) call `TigreMood()` after rendering.
- Henry signs in to sites himself; never enter passwords.

## One run = one finished improvement
1. Serve the repo and run `python3 tools/visible_projects.py` (Henry, Nov 17 2026: only improve what is actually on the site). Pick ONLY from that list: pages a visitor reaches from the homepage or the top menu. Never work on pages reachable only by direct link (the games, unlinked studies, old pages). From the list, prefer pages shown on the homepage (Selected Work first), then the rest; among those, take the one improved least recently in `data/improve-log.json`. Nike pages (p01–p11): layout, copy and Henry's own role only; nothing Nike-proprietary.
2. Make ONE meaningful improvement that a visitor would notice: better renders (Blender Cycles via `python3 -c "import bpy"`; Henry's Rhino files can be read with `rhino3dm` when staged from his Mac), a clearer layout, an interactive demo, tighter copy, fixing anything broken or empty, mobile polish.
3. Verify: run `python3 tools/site_audit.py --offline` (whole site: the Field home and its #/work cases, full/ and every full/#page, each case-study folder; ~15 min; `--quick` checks only the start pages) and fix anything it reports: zero JS errors, failed requests, broken images, mobile overflow or dead links. `--offline` fails CDN/font requests at once because this sandbox has no internet; placeholder `href="#"` links are listed as notes only. Hash links must land on a project page or an existing section id; in-page anchors on project pages are handled by the click handler near `route()`. Then serve locally (`python3 -m http.server`), screenshot desktop 1440 and mobile 390 with Playwright (`/usr/bin/google-chrome`), check zero console errors and zero 404s, and look at the screenshots.
4. Deploy: commit (reuse the last commit's author: `E=$(git log -1 --format=%ae)` with GIT_AUTHOR_*/GIT_COMMITTER_* env), `git fetch && git rebase origin/main`, push. Then artifact: `python3 tools/build_artifact.py tools/artifact_files.json /abs/out/index.html` and publish_files index.html to the artifact (base_version from get_artifact, shared_live "public").
5. Append `{date, project, change, files}` to `data/improve-log.json` in the same commit.

- Artifact images: tools/build_artifact.py only embeds image paths it can find. If a page builds paths in code (like R('kh__x') or GBI('02')), add a lookup map for that prefix in build_artifact.py, or the images will be blank in the artifact.

## Space rules (read before adding images or pages)
- Artifact: run `python3 tools/build_artifact.py /home/claude/out/art2`, then publish every path in out/art2/files.json
  with publish_files (mode "replace"; split into calls under 60 MB). index.html carries no images: each page gets one
  b/<page>.json image bundle sized to 2x how wide each image is drawn. Never inline images into index.html again.
- After adding or changing a page's images, run `python3 tools/image_map.py` first (about 25 min) so the new page gets its own bundle.
- New images: webp, at most 2560 px on the long side for photos/renders, under 1.5 MB. Keep masters (PNG renders, originals) in Google Drive, never in this repo.
- Before every push: `python3 tools/size_report.py /home/claude/out/art2` must say "All within budget."
  Site budget: 1 GB, the GitHub Pages limit (Henry, Dec 20 2026: "Site limits are 1GB"; it was 700 MB, before that 500 MB). One file: 50 MB (GitHub warns there; hard limit 100 MiB).

## CMF priority (Nov 2026)
- Every CMF page uses the same spec language: house `table.tbl`, `cmfChip(hex)` for colour (hex + CIELAB D65 computed live by `hexLab`), gloss in GU at 60° labelled as design targets, and a "becomes / typical zone" column.
- Done: Standard Play (spCmf, 25 materials, tools/sp3d.py), Material Library (ML_SPEC), Nike CMF palette map (cnMap), Nesting Tables + Keypad CIELAB chips.
- Next ideas: Knit Atlas and HESTIA colourway sheets with the same chips; ΔE tolerance column where a colour must match across materials. Never add Nike-internal specifics.

## Local model reviews (Ollama, Dec 12 2026)
Henry runs `tools/local-ai/tigre_local_review.py` on his Mac mini (Ollama, qwen3.5:9b). It writes one markdown review per page to `LaCie/LOCAL-AI/INBOX/site-review/<date>/` plus `00-SUMMARY.md`. When he attaches those notes and says "apply the local review": treat each note as a lead, never as fact. Verify every claim on the real page (screenshots), reject invented facts or anything against the house rules, apply what holds, and log each applied fix in data/improve-log.json with "(from local review)" in the change text.

## LIVE ADDRESS (Henry, Dec 12 2026)
The site is served at https://tigrestudio.co (Cloudflare DNS -> GitHub Pages). The file `CNAME` at the repo root holds `tigrestudio.co`: never delete, rename or empty it, or the live address breaks. Every push to `main` deploys to tigrestudio.co automatically; tigrestudio.co redirects there.

## Release gate (Dec 16 2026)
Before any push that changes a page:
1. Restore point: `git fetch --depth=50 origin main && git push origin origin/main:refs/heads/backup/before-latest` (fast-forward only, never force). Dated copies live on `backup/YYYY-MM-DD` branches. Tags cannot be pushed from the cloud workspace; branches can.
2. `python3 tools/gate.py "<route>" ["<route>" ...] --out DIR` must print `GATE: PASS`. It opens the live version and the new one side by side at 1440 and 390 and fails on a missing restore point, deleted files, lost text or images, new JS errors, failed requests, broken images or sideways scroll. It also saves before/after screenshots for the visual check.
3. When a shared file changes (`system/`, `mood/`, shared CSS or JS), pass every page that uses it: one attribute name used by two scripts broke the SY-5000 picker for six days with no error anywhere.
4. To undo a release: `git revert` the commit and push. Never reset or force-push main, never squash its history.

## Large downloads live on the `downloads` branch (Dec 26 2026, Henry: "lo que sea mejor para guardar espacio")
GitHub Pages publishes at most 1 GB. To stay under it, big download files (Tigre 3D Archive step-sheet PDFs, Rhino .3dm and zips in `off-grid/files/`; the SOFT SYSTEMS books, print sheets and step/app zips in `soft-systems/**/files/`) were taken off `main` and are served from the repository's `downloads` branch:
`https://raw.githubusercontent.com/tigrestudiodesign/tigrestudiodesign.github.io/downloads/<same path>`.
- Never delete or rewrite the `downloads` branch: the pages link to it. Masters of the same files are also in Henry's Google Drive.
- `off-grid/downloads.js` lists the moved archive files; `off-grid/app.js` links those to the branch and everything else to `files/`. A NEW big file: commit it to the `downloads` branch (same path), add its name to `downloads.js`, and keep it off `main`.
- `404.html` sends old `off-grid/files/...` and `soft-systems/.../files/...` download addresses to the branch copy.
- Also moved (Dec 26 2026): `robot-perforation/UNIT-1024-*.pdf|zip` and the 2:30 film `soft-systems/evo/media/soft_systems_film.mp4`.
- RULE: a new download over 5 MB, or a film over 8 MB, goes to the `downloads` branch, never to `main`. A film there needs the `error` fallback used in `soft-systems/evo/index.html` (#longcut). Target for the site: under 900 MB.
- Run `python3 tools/size_report.py` before every push; it must say "All within budget."

## Tutorial videos live on the `videos` branch (Dec 26 2026)
The Tigre 3D Archive tutorials (`A-001.mp4` ...) are served from the repository's `videos` branch, the same way as `downloads`, so they don't count toward the 1 GB site. Never delete or rewrite that branch. Posters and captions are on `main` in `off-grid/video/`; `off-grid/videos.js` lists the finished films and their chapters. `off-grid/app.js` plays them (and loads the file whole if a browser refuses to stream it).
