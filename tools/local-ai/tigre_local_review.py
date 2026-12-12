#!/usr/bin/env python3
"""TIGRE LOCAL REVIEW: your Ollama model reviews every page of the portfolio and Claude finishes the job.

Henry's flow (Dec 2026): "the local model prepares, Claude finishes".
  1. This script runs on the Mac mini, with Ollama (default model qwen3.5:9b).
  2. It reads each page of tigrestudiodesign.github.io, as a visitor sees the text,
     and asks the local model for a UX / UI / navigation / copy review in Henry's house style.
  3. It writes one markdown note per page to  LaCie/LOCAL-AI/INBOX/site-review/<date>/
     plus a 00-SUMMARY.md listing the top fixes across the site.
  4. Next Claude session: attach the folder (or the summary) and say
     "apply the local review". Claude checks each note, does the edits and pushes.

Only the Python standard library is needed. Nothing is uploaded anywhere: the text goes
from the website to your own Mac and the model runs on your own Mac.

Usage (Terminal on the Mac mini):
  python3 tigre_local_review.py                      # all pages, default model
  python3 tigre_local_review.py --pages talus ohm    # just some pages
  python3 tigre_local_review.py --model qwen3.5:9b --out /Volumes/LaCie/LOCAL-AI/INBOX
  python3 tigre_local_review.py --list               # show the page list and stop
"""
import argparse, datetime, html.parser, json, os, re, sys, time, urllib.request, urllib.error

SITE = 'https://tigrestudiodesign.github.io/'
OLLAMA = os.environ.get('OLLAMA_HOST', 'http://localhost:11434').rstrip('/')
DEFAULT_MODEL = 'qwen3.5:9b'
DEFAULT_OUT = '/Volumes/LaCie/LOCAL-AI/INBOX'

# The pages a visitor can reach (same list the daily improvement run uses). Robot Perforation is
# left out on purpose: another session owns it while Henry applies to Agility Robotics.
PAGES = [
    ('home', ''), ('full', 'full/'), ('hire', 'hire/'), ('services', 'services/'), ('links', 'links/'),
    ('talus', 'talus/'), ('talus-techpack', 'talus/techpack/'), ('talus-hp03', 'talus/hp03/'),
    ('ohm', 'ohm/'), ('pantera', 'pantera/'), ('lab', 'lab/'), ('tg-3', 'tg-3/'),
    ('brosrob', 'brosrob/'), ('wired', 'wired/'), ('brick', 'brick/'), ('brick-vol-01', 'brick/vol-01/'),
    ('brick-vol-02', 'brick/vol-02/'), ('node-lab', 'node-lab/'), ('twisted-lamp', 'twisted-lamp/'),
    ('city-shells', 'city-shells/'), ('maccrystal', 'maccrystal/'), ('node-kit', 'node-kit/'),
    ('found-forms', 'found-forms/'), ('attractor-systems', 'attractor-systems/'), ('cad-to-ai', 'cad-to-ai/'),
    ('textile-park', 'textile-park/'), ('system', 'system/'), ('play', 'play/'),
]

HOUSE = """You review pages of Henry Ortega's design portfolio (Tigre Studio). Henry is a footwear
designer/developer and computational designer (Rhino, Grasshopper, Blender, CMF). He wants:
- Headers in ALL CAPS. Simple, plain English that anyone can follow. Short sentences.
- A technical-but-fun look (Peter Tarka): hot orange #FF5A1F accent, technical micro-type, grid backdrops.
- Brand: ink #0B0B0C, paper #F2EEE6, light AND dark mode on every page.
- Never Nike-proprietary details; never other brands' logos or characters.
- Every page should make clear in 10 seconds: what the project is, Henry's role, the result.
You only see the page TEXT (no images). Do not invent facts, numbers or features that are not in the text."""

ASK = """Review this page. Answer in markdown with exactly these sections:

## VERDICT
One sentence: what works and the single biggest problem.

## TOP 5 FIXES
Numbered. Each: what to change, where (quote the heading or the exact text), and why it helps a visitor
or a hiring manager. Order by impact. Prefer navigation, clarity of role/result, and copy.

## COPY REWRITES
Up to 5 rewrites as: > BEFORE: "exact text"  then  > AFTER: "new text". Keep facts identical, make it shorter
and plainer. Headers stay ALL CAPS.

## NAVIGATION + UX
Bullets: anything confusing about where to go next, missing links back, sections in a strange order,
labels that are unclear, jargon to explain.

## CHECK FOR CLAUDE
Bullets of things you are NOT sure about and Claude should verify on the real page (images, layout, mobile).

PAGE: {name}  ({url})
---
{text}
---"""


class Text(html.parser.HTMLParser):
    """Visible text with headings marked, scripts/styles dropped."""
    SKIP = {'script', 'style', 'noscript', 'svg', 'template'}
    BLOCK = {'p', 'div', 'section', 'article', 'li', 'tr', 'br', 'figcaption', 'header', 'footer', 'nav', 'main', 'aside', 'table'}

    def __init__(self):
        super().__init__(convert_charrefs=True); self.out = []; self.skip = 0; self.h = None; self.title = ''; self.in_title = False

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP: self.skip += 1
        elif tag == 'title': self.in_title = True
        elif re.fullmatch(r'h[1-4]', tag): self.out.append('\n\n' + '#' * int(tag[1]) + ' '); self.h = tag
        elif tag == 'a':
            href = dict(attrs).get('href') or ''
            if href and not href.startswith(('javascript:', 'data:')): self.out.append(' [link→' + href[:80] + '] ')
        elif tag == 'img':
            alt = dict(attrs).get('alt')
            if alt: self.out.append(' [image: ' + alt[:120] + '] ')
        elif tag in self.BLOCK: self.out.append('\n')

    def handle_endtag(self, tag):
        if tag in self.SKIP: self.skip = max(0, self.skip - 1)
        elif tag == 'title': self.in_title = False
        elif tag == self.h: self.out.append('\n'); self.h = None

    def handle_data(self, data):
        if self.in_title: self.title += data
        elif not self.skip: self.out.append(data)

    def text(self):
        t = re.sub(r'[ \t\r\f\v]+', ' ', ''.join(self.out))
        t = re.sub(r'\n\s*\n\s*(\n\s*)+', '\n\n', t)
        return t.strip()


def fetch(url, timeout=30):
    req = urllib.request.Request(url, headers={'User-Agent': 'TigreLocalReview/1.0'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode('utf-8', 'replace')


def page_text(url, limit):
    p = Text(); p.feed(fetch(url)); t = p.text()
    # Pages built in JavaScript (the home and full portfolio) have little static text; say so.
    note = '' if len(t) > 600 else '\n[NOTE: this page builds most of its content with JavaScript; the text above may be incomplete.]'
    if len(t) > limit: t = t[:limit] + '\n[…cut for length…]'
    return (p.title.strip() + '\n\n' + t + note).strip()


def ollama(model, prompt, timeout):
    body = json.dumps({'model': model, 'stream': False, 'think': False,
                       'options': {'temperature': 0.3, 'num_ctx': 16384},
                       'messages': [{'role': 'system', 'content': HOUSE}, {'role': 'user', 'content': prompt}]}).encode()
    req = urllib.request.Request(OLLAMA + '/api/chat', data=body, headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        d = json.loads(r.read())
    out = (d.get('message') or {}).get('content') or d.get('response') or ''
    return re.sub(r'<think>.*?</think>', '', out, flags=re.S).strip(), d.get('eval_count'), d.get('total_duration')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--model', default=os.environ.get('TIGRE_MODEL', DEFAULT_MODEL))
    ap.add_argument('--out', default=os.environ.get('TIGRE_INBOX', DEFAULT_OUT))
    ap.add_argument('--site', default=SITE)
    ap.add_argument('--pages', nargs='*', help='page names from --list (default: all)')
    ap.add_argument('--chars', type=int, default=12000, help='max page text sent to the model')
    ap.add_argument('--timeout', type=int, default=600, help='seconds per page for the model')
    ap.add_argument('--list', action='store_true')
    a = ap.parse_args()

    if a.list:
        for n, u in PAGES: print(f'{n:20s} {a.site}{u}')
        return
    pages = [p for p in PAGES if not a.pages or p[0] in a.pages]
    if not pages: sys.exit('No page matches. Run with --list.')

    try:
        tags = json.loads(urllib.request.urlopen(OLLAMA + '/api/tags', timeout=10).read())
        names = [m['name'] for m in tags.get('models', [])]
        if a.model not in names and a.model + ':latest' not in names:
            sys.exit(f'Ollama is running but has no model "{a.model}". You have: {", ".join(names) or "none"}.\n'
                     f'Pull it with:  ollama pull {a.model}   or pass --model <one of yours>.')
    except urllib.error.URLError:
        sys.exit('Ollama is not answering at ' + OLLAMA + '. Open the Ollama app (or run: ollama serve) and try again.')

    if not os.path.isdir(os.path.dirname(a.out.rstrip('/')) or '/'):
        sys.exit(f'Output folder parent not found: {a.out}. Is the LaCie plugged in? Or pass --out ~/LOCAL-AI/INBOX')
    day = datetime.date.today().isoformat()
    out = os.path.join(a.out, 'site-review', day); os.makedirs(out, exist_ok=True)
    print(f'TIGRE LOCAL REVIEW · model {a.model} · {len(pages)} pages → {out}')

    done = []
    for i, (name, path) in enumerate(pages, 1):
        url = a.site + path
        t0 = time.time()
        try:
            text = page_text(url, a.chars)
            review, toks, _ = ollama(a.model, ASK.format(name=name, url=url, text=text), a.timeout)
        except Exception as e:  # keep going: one slow page should not stop the run
            print(f'  [{i:02d}/{len(pages)}] {name:20s} FAILED: {e}'); done.append((name, url, 'FAILED: ' + str(e)[:120])); continue
        head = (f'---\npage: {name}\nurl: {url}\nmodel: {a.model}\ndate: {day}\nchars_read: {len(text)}\n'
                f'status: NEW (Claude: verify on the real page before applying)\n---\n\n# {name.upper()} · LOCAL REVIEW\n\n')
        with open(os.path.join(out, f'{i:02d}-{name}.md'), 'w') as f: f.write(head + review + '\n')
        verdict = re.search(r'## VERDICT\s*\n+(.+)', review)
        done.append((name, url, verdict.group(1).strip() if verdict else '(no verdict line)'))
        print(f'  [{i:02d}/{len(pages)}] {name:20s} {time.time() - t0:5.0f}s  {toks or "?"} tokens')

    with open(os.path.join(out, '00-SUMMARY.md'), 'w') as f:
        f.write(f'# SITE REVIEW · {day} · {a.model}\n\nLocal model pass. Claude: read each page note, verify on the live page, '
                f'apply what holds, and log it in data/improve-log.json.\n\n| # | Page | Verdict |\n|---|---|---|\n')
        for i, (n, u, v) in enumerate(done, 1): f.write(f'| {i:02d} | [{n}]({u}) | {v.replace("|", "/")} |\n')
    print(f'Done. Open {out}/00-SUMMARY.md, then give the folder to Claude: "apply the local review".')


if __name__ == '__main__':
    main()
