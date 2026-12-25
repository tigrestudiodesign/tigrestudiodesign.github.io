# PROJECT FILMS

One narrated explainer film per project, in the style of the UNIT 1024 films on Robot Perforation
(Henry, Dec 24 2026: "cada uno de mis proyectos ... un film que explique de qué se trata, con las mismas voces, los mismos acentos").

## The house rules
- Voice: Kokoro open-source TTS, voice `bf_emma` (British English female, synthetic), `lang en-gb`, speed 0.95. Credit it on the page; never present it as a real person.
- Captions: WebVTT, English, on by default.
- Score: the quiet generated pad + low pulse in `make_film.py`, ducked under the voice.
- Look: 1280 x 720, ink / paper cards on the 40 px grid, `TIGRE STUDIO` top left with the orange rule, chapter label top right (`03 · MAKE`), heavy ALL-CAPS Inter Display Black headline, JetBrains Mono micro-type footer, spectrum stripe on the title and end cards.
- Story order (60-80 s, 8-11 scenes): title · problem · the idea · how it works · how it is made · CMF · not proven yet · end card.
- Pictures: only the project's own geometry. At least one shot rendered for the film from the real model (orbit, explode, turntable); the rest can be the page's own renders and drawings with a slow push. No generated images, no third-party marks, nothing Nike-proprietary.
- Claims: only what the page already says. Estimates stay labelled. End with what is not proven yet.

## Build
```
pip install --break-system-packages kokoro-onnx soundfile fonttools brotli
mkdir -p /tmp/kok && cd /tmp/kok && for f in kokoro-v1.0.onnx voices-v1.0.bin; do curl -sSL -o $f https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/$f; done
python3 tools/film/make_film.py tools/film/<project>.json /tmp/film/<project>      # ~1-2 min for 70 s
```
Then copy `film.mp4`, `film.jpg`, `film.vtt` into the project's `img/` and add the FILM section after the hero
(see `vuelta/index.html`, class `tfilm`: `<video controls playsinline preload="none" poster>` + `<track kind="captions" default>`).
Keep the mp4 under 12 MB (CRF 21-24).

## 3D shots
- `vuelta_orbit.py`: the VUELTA 03 studio set (from `tools/vuelta3_render.py`) with the camera orbiting the chair.
  Model: `tools/vuelta3_model.py VUELTA_02.3dm OUTDIR` (Drive, 1.4 MB) writes `parts.npz`.
  `FILM_FRAMES=72 FILM_ARC=50 FILM_W=1280 FILM_H=720 FILM_SPP=10 FILM_ZOOM=1.25 FILM_SHIFTX=-0.2` takes ~23 s a frame on 2 CPUs.
- For other projects, copy the project's own render script the same way: keep its materials and lights, animate only the camera
  (or the explode distance), render 60-90 frames at 1280 x 720 and 8-12 samples with denoise. `frames` in the storyboard plays them
  across the scene; a scene longer than the frame count holds frames, so render about 24 frames per second of scene.
- `irbis_orbit.py`: IRBIS TR-01, the seven textured upper parts from `IRBIS_TR-01_shoe_light.glb` (Drive, LAB / IRBIS TR-01 / glb, 6 MB),
  rosettes dyed by measured relief height, shadow catcher + transparent film composited on a paper gradient by `irbis_comp.py`.
  48 frames at 1280 x 720, 10 spp: ~30 s a frame on 2 CPUs in one process.
- Poster: put `"poster": true, "head_top": true` on a `full` scene so the headline sits at the top, clear of the player's controls at 390.
- `pantera_explode.py`: PANTERA BB-01, the HOME boot from `PANTERA_BB-01_boot_light.glb` (Drive, LAB / PANTERA BB-01 / glb, 9.3 MB) with its own
  materials; the sole stays on the floor while the upper parts, collar, tongue and laces lift and spread, stitch rows and eyelets riding on the
  part they sit on, camera swinging from the lateral 3/4 to the side. 48 frames at 1280 x 720, 10 spp: ~21 s a frame. Composite with `irbis_comp.py`.
  Pantera's film is `img/film_story.*`, because `img/film.*` is the older silent turntable loop (now in a fold-out under the film).
- `jv_kit_stack.py`: JV PATTERN STUDY, the trainer's 15 cut parts. It runs `tools/jv_cutkit_render.py` (step-6 outlines from the page at 1:1, spec
  thicknesses, EMBER) without its final render, then animates only the camera swing and the lift of parts 25, 29, 02 and 09 off their backing.
  `JV_DIST=2.05 FILM_ARC=30 FILM_FRAMES=48 FILM_SPP=10`: ~25 s a frame on 2 CPUs. Sheet scenes use crops of the page's own sheets so the drawing fills the frame.
- `sub` lines on `full` (full-bleed) scenes are drawn in paper on an ink plate (since the JV film); keep them short anyway.
- `tg01_a100_explode.py`: TG-01, the A100 knee actuator's 20 parts from `tg-01/mech.json` (the meshes the page's take-apart viewer loads), laid on
  their side and pulled apart along the axis by the viewer's own offsets (slider to 0.75), camera swinging from the output-flange 3/4 toward the side.
  `FAZ=-66 FARC=-26 FN=48`: ~30 s a frame on 2 CPUs. Composite with `irbis_comp.py`. The TG-01 skin itself has no geometry in the cloud (no master under 10 MB).
- `poster_at` on the poster scene (default 0.6) moves the poster grab; on a `frames` scene pick a moment when the camera has nearly stopped (0.95),
  or the neighbour-frame blend shows as a double image in the still.
- `tg3_explode.py`: TG-3, the 91 CAD parts from `TG-3_gripper.fbx` (Drive, 3.1 MB) with the collar rebuilt at 48 x 40 mm, pulled apart along the
  axis by the page's exploded-view offsets. `FN=95 FR0=.56 FR1=.88`: ~30 s a frame on 2 CPUs (bpy 5.0 under python3.11: `python3.11 -m pip install bpy`).
- Player at 1440: the 16:9 player is ~720 px tall, so its native control bar can land on the fold. Put a centred PLAY FILM button on the poster
  (`.tfplay`, see `tg-3/index.html`) and `data-tl-off` on the film's `<figure>`: the shared reveal layer's clip-path wipe otherwise blocks clicks
  on the player for ~1 s as it scrolls in.
- `rt01_explode.py`: RT-01, the 119 CAD parts from `rt-01/data` (the page's own viewer files) with the materials and studio of `tools/rt01_render.py`.
  The speaker opens on the page's exploded-view axes while it rises so the hatch latches clear the floor; camera eases from the hero view back to the
  exploded view, framed so the product stays clear of the head_top headline. 48 frames at 1280 x 720, 10 spp: ~30 s a frame on 2 CPUs.
  RT-01's player starts without native controls (they appear on play) and the PLAY FILM button sits bottom-left, so neither covers the product.
- `attractor_explode.py`: ATTRACTOR S-01, the 14-part desk speaker from the 3D Builds CAD assembly (artifact 94270435): per-body STLs from the CLI's
  `--built --fine` export (old kernel pieces needed; `screws0.stl` written at the origin, the render script places the copies), scene built by
  `tools/attractor_speaker_launch.py` (SHOT=explode) without its final render; only the explode distance and the camera (hero -> FIG S1) move.
  `F1=58 FILM_FRAMES=60 FILM_SPP=10`: ~60 s a frame on 2 CPUs. The frames were shifted 210 px right (left strip mirrored) so the `head_top`
  headline clears the stack; poster at 0.97, once the camera has stopped. Captions: `line:82%` on every cue keeps two-line captions off the film footer.
- `softevo_orbit.py`: SOFT SYSTEMS EVO, the print-ready E9 armrest from `soft-systems/evo/files/SS03-A_EVO_E9_ARMREST_STL.zip` (unzip to `/tmp/e9`),
  one TPU colour, camera orbit from the long side toward the elbow end. 48 frames at 1280 x 720, 9 spp: ~45 s a frame on 2 CPUs. Composite with `irbis_comp.py`.
  The page's transparent station renders are put on ink first (the film loader drops alpha to black). EVO's film is `media/film.*`; the older 2:30 cut sits in a fold-out under it.
- `basecamp_explode.py`: BASECAMP BC-01, the 44 CAD solids from the 3D Builds design 'BASECAMP BC-01 radio' (artifact 3cdaf74b; old kernel pieces needed:
  `--fine --built built.json`, then `tools/tg3_built_parts.py built.json STL_DIR`), scene built by `tools/basecamp_cad_render.py` (SHOT=exploded) without
  its final render; only the explode distance, the lantern glow and the camera (hero -> exploded, lenses x0.50 / x0.47 for 16:9) move. The cove is widened
  30x in x and raised to 4 m, and every light is hidden from the camera, or the wide swing shows the cove's end and the key softbox. 48 frames, 10 spp: ~50 s a frame.
  BASECAMP lives in full/index.html, so its film is `img/bc3__film.*` and the PLAY button calls the global `bcFilm()` (inline scripts in templates do not run).
- `hilo_lay.py`: HILO FB-01, the one thread laid on the size 9 last in its real order (net, heel cup, bands, strike ribs, toe, T, collar), from the page's own
  `hilo/files/HILO_FB-01_M9.3dm`. `python3 tools/film/hilo_export.py hilo/files/HILO_FB-01_M9.3dm /tmp/hf/m9.npz` writes the last (cut-edge saw-tooth relaxed,
  folded slivers dropped) and the centreline lifted off the last (net one radius, raised modules 3.4 radii). The tube grows by length (curve bevel factor)
  while the camera swings from the lateral heel 3/4 to the lateral toe 3/4. `FN=60 FSPP=10`: ~35 s a frame on 2 CPUs. Composite with `irbis_comp.py`.
  Captions: headless Chromium does not wrap long cues at 390, so the VTT carries manual two-line breaks.
- `trama_explode.py`: TRAMA, the woven saddle on its display stand from the 3D Builds design 'TRAMA silla tejida' (artifact 08346082; old kernel pieces
  needed: v2/kernel piece-1..5 + scripts.txt and solver piece-1..2, then `--built built.json --fine`). Reads the built JSON directly (no STL split),
  yarns get the fibre-normal tile and one subdivision, as in `tools/trama_stager_set.py`. Layers lift in the page's order (threads, cross threads + toe cap,
  straps, sleeve; ring and screws drop) while the camera swings and pulls back. 48 frames at 1280 x 720, 10 spp: ~46 s a frame on 2 CPUs.
  The frames were shifted 150 px right (left strip mirrored) so the head_top headline clears the stack; the poster is the Noche colourway scene (whole bike).
- `rt03_explode.py`: RT-03, the 82 CAD parts from `rt-03/data` (the page's own viewer files) with the materials, rig and studio of `tools/rt03_render.py`
  (the head up to `P = dict(ring=22)` is exec'd). The deck opens on the page's exploded-view offsets while it rises clear of the cove; camera eases
  from the hero 3/4 toward the exploded view. `HLENS=66 HLZ=.8 XLENS=58 XLZ=.55 FN=48`: ~35 s a frame at 10 spp on 2 CPUs. Poster at 0.97.
  The title card's head must fit 1280 px: "RT-03 HOME CONTROL" ran off the frame, so the card uses the page's h1 (TURN IT DOWN).
- `rt02_teach.py`: RT-02, the twin, console, big arm and blocks from `rt-02/data` (the page's own viewer files) with the materials, rig and hero set of
  `tools/rt02_render.py` (the head up to `if SHOT == 'hero':` is exec'd). Not an explode: both arms move together on the page's own joint rig from a
  raised start, reach down, close the finger on block one (the script's PICK pose) and lift it into the hero pose; the camera swings 14 degrees.
  `LZ=1.8 FLENS=54 FN=48`: ~25 s a frame at 10 spp on 2 CPUs. Poster at 0.97. make_film.py writes one-line cues: wrap them to ~40 characters and add
  `line:82%` before copying film.vtt. Seeking in a local check needs a server that answers Range requests (python's http.server does not).
  The FILM section sits directly under the hero (before the facts strip): a checker rejected it below the WHO/PROBLEM block.
- `enchufa_slider.py`: ENCHUFA, the slider tile going together (three birch layers, dowel pin, number wheel) from the 3D Builds design 'ENCHUFA game kit'
  (artifact 4d8debfe; old v2 kernel pieces needed: `--built built.json --fine`). The head of `tools/enchufa_render.py` is exec'd with SHOT=slider; only the
  explode distance (1.25 x the page's offsets down to 0), the wheel angle and the camera move, ending on the wheel side so the 3 mm knurl shows. 48 frames,
  10 spp: ~20 s a frame. Frames shifted 240 px right (left strip mirrored) so the head_top headline clears the exploded stack.
  `enchufa_table.py` renders the poster still: all eleven tiles of the Twisted tower card wired up (no box or lid: the lid art PNGs are not in the repo).
  ENCHUFA has no tl/layer.js; the film block carries its own CSS and sits between the hero and the facts strip.
- `ss01_drape_film.py` + `ss01_drape_film_render.py`: SOFT SYSTEMS, the SS01-B mesh (25 rings + 40 staples from `soft-systems/files/steps/SS01_MESH_STEPS.zip`,
  `tools/ss01_parts.py` -> parts.json) dropped on the 56 mm dome with the hero's Bullet set-up, poses saved at 48 moments (`2.8 1.6 1`, ~9 s), then rendered
  with the hero script `tools/ss01_drape_render.py` (floor scaled x40 for the 16:9 lens; `LENS=30 LOOKZ=.8`): ~20 s a frame. It is a new run, so the
  final drape differs a little from the hero picture: say so in the note. The page's transparent step renders were flattened onto ink/paper first
  (`/tmp/ssimg/*.png`), because the film loader drops alpha. Soft Systems is dark by default: the FILM block's CSS is flipped (light via data-theme=light).
- `brosrob_orbit.py`: BROSROB, the Chapter 02 robot from `BrosRob_V2.3dm` (Drive, 'BrosRob - Soft-Shell Home Humanoid', 5.7 MB; 251 named meshes) dressed
  in the PERFORMANCE KNIT story of Henry's `cmf_stories.json` (`BrosRob_CMF_pipeline.zip`, same folder; zones by object name as in his apply_cmf.py,
  face plate as black glass). Camera orbit from the front-left 3/4 to the front, `cam.shift_x=-0.2` keeps the robot right of the head_top headline.
  `FAZ=-130 FARC=45 FN=48 FR=3.7 FSY=0.07 FSX=-0.2 FEL=7 FSPP=10`: ~22 s a frame. Composite with `irbis_comp.py`. The old silent loop (`img/film.*`,
  formerly the tl-film meta) sits in a fold-out; the narrated film is `img/film_story.*`.
- `lt07_lattice_film.py`: LATTICE TEXTILES, recipe 07 LATTICE GRADIENTE from Henry's Texture Lab model `TIGRE_LAB_07_LATTICE_GRADIENTE_CMF.glb` (Drive, 9.6 MB),
  which holds the sample in SIGNAL, GLACIER and OXIDE side by side: the script stacks them on one spot and steps the colourway at 1/3 and 2/3 while
  the camera slides low from the support end to the flex end (62 mm, f/11, one long warm key strip, one cool strip behind). Light power is scaled by
  the sample size squared (the sample is 18 cm long). 48 frames, 10 spp: ~21 s a frame. The glb is not the exact mesh of the page's r07 renders, so the
  narration over it says only what the page says ("struts thin out from support to flex") and gives no strut count.
- `tl01_perf_film.py`: TEXTURE LAB, recipe 01 CAMPO PERFORADO, the domed nappa seat panel from Henry's `TIGRE_LAB_01_CAMPO_PERFORADO.3dm` (Drive, 5.9 MB, read with
  rhino3dm: one panel mesh with 657 holes, the backing, 94 stitch segments). Camera eases from a high 3/4 to a low raking view along the seam while the
  key strip swings round. Light power scales with the panel size squared; the floor is 400x the panel so the horizon falls away. 48 frames, 10 spp: ~20 s a frame.
  The poster is taken early in the scene (`poster_at` 0.08), where the high 3/4 shows the whole panel.
- `nl_v01_orbit.py`: NODE LAB, V01 CROMO LUG (the champion per gram) from the page's viewer model `node-lab/models/V01.glb`, re-finished from the page's
  CMF row (satin lug, gloss green enamel tubes, gloss-black seat tube), the viewer's PASS badge faces deleted, orbited 44° close at 85 mm so the white
  analysis supports stay out of frame. 48 frames, 10 spp: ~30 s a frame. NODE LAB styles the film block with the page's own CSS variables
  (--ground, --ink, --muted, --line, --hot-ink), and hides the page's floating mini viewer while the film is on screen (it covered the player's controls).
  `nl_row_film.py` (all ten joints in a row) is a draft that was not used: the viewer models carry badges and metallic default materials.
- `cabina_console_explode.py`: CABINA 01, the centre console from the fixed v3_C model (Henry's scripts from Drive `v3_C_1_scripts_ui_drawings.zip` + `v3_C_4_tex.zip`
  unzipped to `/home/claude/cab`, then `tools/cabina_v3_tex.py`; python3.11 needs bpy 4.2, trimesh, shapely, mapbox_earcut, pillow). Same twelve part
  numbers, offsets, SIGNAL materials and studio as `tools/cabina_v3_exploded.py` (the page's exploded view in 08); the console starts assembled and the
  parts move apart while the camera eases back and sinks the stack in frame (`shift_y`), so the head_top headline stays clear. 48 frames, 10 spp: ~25 s a frame.
  The poster is the SIGNAL cabin scene (the whole product). Keep the MAKE headline short ("TAKEN APART"): a long one touched the lifted lid at 1440.
- `cs_lamp_turn.py`: CITY SHELLS, the hero Milan pendant built by `tools/cityshells_hero_lamp.py` (run up to its camera; needs scipy under python3.11),
  turned 70° on its cord under a fixed camera slightly below the shade (lens 36 for 16:9). 48 frames, 16 spp: ~29 s a frame. CITY SHELLS already has
  `img/film.*` (the silent loop named in its tl-film meta), so the narrated film is `img/film_story.*`; the block uses the page's --bg/--fg/--mut/--line.
- `wired_wire_up.py`: WIRED, the definition for a can on the mat from the 3D Builds design 'WIRED game kit' (artifact f5bc8625; old kernel pieces needed:
  `--built built.json --fine`, then `tools/film/wired_built_placements.py built.json EXPORT_DIR` writes placements.json + one STL per shape for
  `tools/wired_cad_render.py`, whose head is exec'd). The six cords and their plugs hang 75 mm up and drop one wire at a time into their sockets while the
  camera swings from a high front view to a low 3/4. 48 frames, 10 spp: ~30 s a frame. Poster at 0.97 (all six wired). Captions: cues longer than
  ~84 characters are split in time and wrapped to 44 characters so nothing clips at 390.
- `jb_click_film.py`: BRICK BY BRICK (route brick/), the JELLY BRICK: two whole 2 x 2 bricks built by the page's own `tools/jellybrick_section.py`
  (CAD part numbers; its brick(), materials, cove and lights are exec'd), the orange one seating onto the cyan one at the script's SEAT while the camera swings 22°.
  Subsurface jelly: ~49 s a frame at 12 spp, 48 frames. The page is built by brick/brick.js templates, so the film block is `filmSec()` (after the case row)
  and its player is wired by `filmWire()` in mount(); files are brick/img/film.*.
- `nk_clip_film.py`: NODE KIT, the page's model `node-kit/data/nodekit.glb` set up by `tools/nodekit_way_render.py` (run up to its camera; 'Bone · Hot' on the dark
  cyclorama, floor scaled x12), the four accessory groups (acc_bottle/pod/basket/rack) sliding onto their clips one after another while the camera eases in.
  60 frames, 10 spp: ~13 s a frame. NODE KIT already has `img/film.*` (the tl-film loop), so the narrated film is `img/film_story.*`. Never use the page's
  Vizcom studies (vz_*) in a film.
- `twisted_lamp_drop.py`: TWISTED RIBBED LAMP, step 5 of the page's 'How a lamp grows': the shade (lamp-data.json, preset ORIGINAL) drops 130 mm into the
  groove of its turned base, then the LED puck and two warm points inside the shade fade up while the studio dims. The head of `tools/twisted_lamp_form_views.py`
  is exec'd (SHOT=hero, no render); its three studio lights are re-placed outside the 16:9 swing (with `visible_camera = False` the key softbox still blocked
  the view when it sat between camera and lamp), the cove is widened 6x in x. 48 frames, 10 spp: ~25 s a frame. Poster at 0.97 (lit).
  The page already had `img/film.*` (the silent loop in its tl-film meta): the meta is gone, the loop sits in a fold-out, the narrated film is `img/film_story.*`.
- `ff_ripple_film.py`: FOUND FORMS, 05 RIPPLE PLATE built in Blender from the page's own ripple rule (`found-forms/live.js`, the field the live demo runs:
  cosine of distance faded by 1 - d/1.45), morphing from ONE DROP to TWO DROPS while it turns; resin material, studio cove. ~45 s a frame (transmission).
  The page's main renders are Vizcom passes: films use only the Rhino viewport captures (`pre_*`) and new Blender shots. Files `img/film_story.*`.
  Known weak spot: the rule ripples right out to the rim, so the plate reads as a soft sheet; a flat rim band would make it read as a moulded plate.
- `tp_assemble.py`: TEXTILE PARK, Space Ball 08 (lookout deck) going together: the head of `tools/textile_park_exploded.py` is exec'd with a shorter explode
  (LIFT 1.0, deck -1.6, canopy +1.3) for the 16:9 frame, then run in reverse: the frame settles on the floor, the deck rises into the middle ring, the canopy
  drops onto the top ring, while the camera eases in from high (9.8 m) so the canopy reads as a panel, not an edge. Lacing guides hidden, lights hidden from
  camera, cove widened 3x in x. `park.json` = frame + balls from the page's #park-data. 48 frames, 10 spp: ~35 s a frame. Poster at 0.97 (assembled).
  Scene 04 and 08 use captures of the page's own Analyse viewer (ball 08, axial) and Build swatch (ball 08 preset). The page's Analyse viewer labels
  utilization in % (1.51 %, "far stronger than needed") while the case and make plan read 1.51 as over the limit: the film makes no steel-utilization claim.
- `vtt_wrap.py`: splits make_film.py cues over 84 characters in time (sentence breaks first) and wraps them to two lines of 44 with `line:82%`.
- `kn_xjoint_film.py`: KNIT NODES, the rib 1x1 sleeves knitted in the round onto the X-joint, rebuilt in Blender from the page's published rules (loop equation,
  rib rule, KB row for rib: 20 st/round, 125 % stretch, 78 % of capacity, 84 rounds; rods at 60 degrees, radius 1, 0.45 either side, after Henry's knit_render.py).
  Henry's Rhino master (`Computational_Couture_Knit_Nodes.3dm`, 104 MB) is over the Drive limit, so this is a new build: say so in the note. Each round is one
  curve object; rounds appear cuff to cuff in white yarn, then the page's strain ramp (knRamp) fades in. `DIST=46 KEY=.45 SHY=-.01`, 48 frames, 10 spp: ~33 s a frame.
  The page's strain node renders (`kn__n_strain_*`) are RGBA with junk in the transparent pixels: flatten them on ink before using them in a film.
  The page lives in full/index.html: files `img/kn__film.*`, block reuses `.bc-film` and the global `bcFilm()`. Never use the Up Close Vizcom passes (kn__05/07/08/09).
- `sy5000_explode.py`: TIGRE SY-5000 HW-01, the 84 CAD parts from the 3D Builds design 'SY-5000 synth hardware' (artifact 20101b4d; the CLI now asks
  for the v3 kernel pieces: `--built built.json --fine`). built.json -> one STL per part file + placement.json (offset_mm) for `tools/sy5000_cad_render.py`:
  bodies with the same shape but a different part file (key / key_c) must keep their own STL, or the C keys take the paper material. The head of
  sy5000_cad_render.py is exec'd with SHOT=exploded (its exploded light set throughout); the stack starts assembled and sitting on the cove, rises to the
  page's exploded-view lifts while the camera eases from the hero 3/4 to the exploded view (lens 40, shift_x -0.07 to -0.12, shift_y 0.05 to 0.085 keep it
  right of and below the head_top headline). 48 frames, 10 spp: ~18 s a frame. SY-5000 lives in full/index.html: files `img/sy__film.*`, `.bc-film` + `bcFilm()`.
- `arepa_pack_film.py`: AREPA.AI (full/#arepa-ai), the hero still-life from `tools/arepa_still_render.py` (its model part is exec'd, as in
  `tools/arepa_pack_views.py`): the two arepas drop onto the slab, the cup's lid drops 70 mm onto the rim and the seal comes in from 110 mm and
  closes the fold, while the camera swings from camera-left to camera-right (ends off the hero angle). The brand fonts are not in the repo, so the
  print art (`bag_ink.png`, `seal.png`, `cup_wrap.png`) was cut from the page's `img/ar__still_art.webp` sheet (bag panel 122,192-718,1307 to
  1500 x 2800 with blue -> ink mask; seal centre 1099,450 r 262; wrap 841,801-2139,1211 to 4096 x 1300). `shift_x -0.14, shift_y 0.08` keep the
  products clear of the head_top headline at every frame. 48 frames, 10 spp: ~50 s a frame. Files `img/ar__film.*`, block reuses `.bc-film` and `bcFilm()`.
- `kp_assemble.py`: PARAMETRIC KEYPAD (full/#parametric-keypad), the 65 CAD parts from the 3D Builds design 'Teclado paramétrico' (artifact 382d8949; old kernel
  pieces + scripts.txt + solver piece-1..2 needed: `--built built.json --fine`, then `tools/film/kp_built_parts.py built.json CAD_DIR` writes parts.json with
  origins and copy-indexed names). The head of `tools/kp_hero_light.py` is exec'd (hero materials, cove and product lights); the parts settle down the page's
  exploded-view axis onto the feet (lifts offset so the feet stay on the floor, x0.5, upper layers land last) while the camera eases from a high wide view
  to a low front-left 3/4. `FX=.5 SY0=.11 SY1=.10 SX0=-.09 SX1=-.06`, 48 frames, 10 spp: ~26 s a frame. Poster at 0.97 (assembled). Files `img/kp__film.*`.
  On this film the PLAY pill sits bottom-right at desktop (`.kpf`): the site-wide bottom-left pill covered it at 1440. `make_film.py` now shrinks long
  title/end heads to fit 1280 px ('PARAMETRIC KEYPAD' ran off the frame at 132 px).
- `grad_left: [0.5, 0.64]` on a `full` scene fades the headline scrim out between those fractions of the width, so a product framed right of
  centre (camera lens shift, never a post shift) keeps its true colour under a `head_top` headline.
- `hestia_orbit.py`: HESTIA from `tools/hestia_render.py` (SHOT=hero model, materials and lights), camera orbiting the dock on the hero's 58 mm lens
  from 1.62 x the hero distance, lens shift -0.27 so the figure sits right, sweep scaled 2 x 1.4 x 1.6 and turning with the camera, world fill 0.2.
  Keep the arc small (-18 degrees over 48 frames): at -40 make_film's neighbour blend doubled the edges. 24 spp: ~50 s a frame on 2 CPUs.
