# Parametric Footwear Texture · course index

`index.html` renders everything from `course.json`.

- **New video for an existing lesson:** add `{ "file": "...", "dur": "m:ss" }` to that lesson's `videos`. Add `"src": "url"` to play it on the page.
- **New lesson:** add an object to a chapter's `lessons` (`n`, `title`, `videos`, `files`, `screen`, optional `img`, `chain`).
- **New chapter:** add `{ "n": "07", "title": "...", "lessons": [] }` to `chapters`.
- Stills go in `img/` as 960px webp.

The class files and full videos live in Henry's private class archive, not in this repo.
