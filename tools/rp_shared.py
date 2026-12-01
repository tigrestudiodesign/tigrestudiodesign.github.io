"""ONE ROBOT, ONE SYSTEM — the shared section placed on both Robot Perforation pages."""
ROWS = [
    ('GEOMETRY', '334 Rhino parts, tracked base, two arms.', 'The same 334 parts. Not one surface moved.', 'sh'),
    ('CHEST SCREEN', 'WORKING · SLOWING · WAITING. Icon, word and colour change together.', 'The same screen, states and icons. Home wording, speed capped at 60%.', 'sh'),
    ('HEAD LIGHTS', 'One light each side of the head, in the state colour.', 'The same lights, the same colours.', 'sh'),
    ('VISOR', 'White ring around twin cameras. It never changes colour.', 'The same ring and cameras, behind thin-film smoked glass.', 'sh'),
    ('E-STOP', 'Red with a yellow ring, on the chest back and the base.', 'Exactly the same. Safety colour is never restyled.', 'sh'),
    ('UNIT ID', 'UNIT 1024, from the 32 × 32 perforated mark.', 'UNIT 1024 on the screen header.', 'sh'),
    ('SHELL', 'Teal powder coat over matte black.', 'Nine soft-contact materials, wherever a person touches it.', 'ch'),
    ('TRACKS', 'Black rubber.', 'Translucent non-marking ice gum with wave sipes.', 'ch'),
    ('SPEED', '100% in a clear lane.', '60% cap at home.', 'cx'),
]
TAG = {'sh': 'SHARED', 'ch': 'NEW SKIN', 'cx': 'CONTEXT'}


def shared_section(part, soft_hero_v='12'):
    up = '' if part == 1 else '../'
    rows = ''.join(f'<tr><th scope="row">{a}</th><td>{b}</td><td>{c}</td><td><span class="tagp {t}">{TAG[t]}</span></td></tr>'
                   for a, b, c, t in ROWS)
    return (
        '<section class="sec" id="shared"><div class="wrap">\n'
        ' <div class="sec-h"><h2>ONE ROBOT, <em>ONE SYSTEM</em></h2><span class="mono">Part 01 + Part 02 · what carries over and what changes</span></div>\n'
        ' <p class="sys-intro">Part 01 built the brand system for UNIT 1024 on the warehouse floor. Part 02 takes the same robot home. '
        'Everything a person needs to read stays exactly the same: the screen, the lights, the face, the e-stop. '
        'Only the skin changes, and only where a person can touch it.</p>\n'
        ' <div class="sys-grid">\n'
        f'  <a class="sys-card p1" href="{up}#top" style="text-decoration:none;color:inherit"><img src="{up}img/rp__soft_ind_hero.webp?v=12" alt="UNIT 1024 in the industrial teal and black livery" loading="lazy" width="1600" height="1200"><span class="h"><b>01</b>PART 01 · INDUSTRIAL</span><h3>BUILT FOR THE FLOOR</h3><p>Teal powder coat, black arms, black tracks, and the brand system: mark, screen states, lights.</p></a>\n'
        f'  <a class="sys-card p2" href="{up}soft/#top" style="text-decoration:none;color:inherit"><img src="{up}img/rp__soft_hero.webp?v={soft_hero_v}" alt="UNIT 1024 in the HOME SOFT materials" loading="lazy" width="1600" height="1200"><span class="h"><b>02</b>PART 02 · HOME SOFT</span><h3>SOFT WHERE YOU TOUCH IT</h3><p>Same robot, same system. Quilt, spacer mesh, perforated EVA, air cells and gum, only where it meets a person.</p></a>\n'
        ' </div>\n'
        ' <div class="sys-wrap" role="region" aria-label="Shared system table" tabindex="0"><table class="sys-tab"><thead><tr><th scope="col">Feature</th><th scope="col">Part 01 · Industrial</th><th scope="col">Part 02 · Home Soft</th><th scope="col">Status</th></tr></thead><tbody>'
        + rows + '</tbody></table></div>\n'
        '</div></section>\n')
