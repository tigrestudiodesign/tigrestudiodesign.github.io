# FOUND FORMS · CORAL PAIR · HOW IT GETS MADE
Builds the nest drawing, gap detail and make table under #coral on found-forms/.
Run in a scratch folder: `node coral.js ../../found-forms/live.js` (runs the page's coral rule, width 8.5, both seeds) →
`python3 ana.py` (scale to 110 mm, edge length, narrowest gap, thinnest branch) → `python3 nest.py` (row nests, a few minutes) →
write cost.json (estimates, see block.py) → `python3 svg2.py` → `python3 block.py` → paste block.html after the coral article.
