import json
F=json.load(open('facts.json'));C=json.load(open('cost.json'))
css=open('cmk.css').read()+'''
.cmk{border-top:1px solid var(--line);padding:clamp(26px,3vw,40px) 0}
.cmk-h{display:grid;grid-template-columns:minmax(0,1.3fr) minmax(0,1fr);gap:clamp(20px,3vw,44px);align-items:end;margin-bottom:18px}
.cmk-h .num{font-family:var(--mono);font-size:12px;letter-spacing:.12em;color:var(--hot);margin:0 0 6px}
.cmk-h h3{font-size:clamp(26px,2.8vw,40px);margin:0;line-height:1.05}.cmk-h h3 em{font-style:normal;color:var(--hot)}
.cmk-h p.cmk-l{margin:0;color:#cfcfd3;font-size:15.5px;line-height:1.5}
.cmk-g{display:grid;grid-template-columns:minmax(0,1.3fr) minmax(0,1fr);gap:clamp(20px,3vw,44px);align-items:start}
.cmk-f{margin:0}.cmk-dr{display:grid;grid-template-columns:118px minmax(0,1fr);gap:16px;align-items:center;margin-top:10px}
.cmk-det{display:block;width:118px;height:118px}.cmk-dr p{margin:0;font-family:var(--mono);font-size:12px;line-height:1.6;letter-spacing:.04em;color:#cfcfd3}
.cmk-dr b{color:#F2EEE6;font-family:var(--disp);font-size:17px;letter-spacing:0;display:block}
.cmk-dr i{font-style:normal;display:inline-block;width:10px;height:10px;border-radius:50%;vertical-align:-1px;margin-right:6px}
.cmk-dr .j{border:2px solid #F2EEE6}.cmk-dr .l{width:4px;height:4px;background:#FFC21A;margin:0 9px 0 3px;vertical-align:1px}
.cmk .cmk-t{margin:0;font-size:13.5px}.cmk .cmk-t th{width:30%}.cmk .cmk-t td small{display:block;opacity:.75;font-size:12.5px;line-height:1.45;margin-top:2px}
.cmk-est{font-family:var(--mono);font-size:10.5px;letter-spacing:.12em;color:#0b0b0c;background:#FFC21A;padding:2px 6px;border-radius:3px;margin-left:6px;vertical-align:1px}
.cmk-tf{margin:16px 0 0;font-size:14.5px;line-height:1.5;color:#cfcfd3}.cmk-tf b{font-family:var(--mono);font-size:11px;letter-spacing:.12em;color:var(--hot);margin-right:8px}html[data-theme=light] .cmk-tf{color:#3d3d42}html[data-theme=light] .cmk-tf b{color:#AD3409}
.cmk-st{margin:12px 0 0;font-family:var(--mono);font-size:12px;letter-spacing:.08em;line-height:1.6;color:#cfcfd3;border-left:3px solid var(--hot);padding:2px 0 2px 12px}.cmk-st b{color:var(--hot);font-weight:700}
@media(max-width:900px){.cmk-h,.cmk-g{grid-template-columns:minmax(0,1fr)}.cmk-h{align-items:start}}
@media(max-width:520px){.cmk-dr{grid-template-columns:96px minmax(0,1fr);gap:12px}.cmk-det{width:96px;height:96px}.cmk-dr p{font-size:11.5px}.cmk .cmk-t th{width:34%}}
html[data-theme=light] .cmk{border-top-color:#d6d2ca}html[data-theme=light] .cmk-h p.cmk-l,html[data-theme=light] .cmk-dr p,html[data-theme=light] .cmk-st{color:#3d3d42}
html[data-theme=light] .cmk-h .num,html[data-theme=light] .cmk-h h3 em,html[data-theme=light] .cmk-st b{color:#AD3409}html[data-theme=light] .cmk-st{border-left-color:#AD3409}
html[data-theme=light] .cmk-dr b{color:#0b0b0c}html[data-theme=light] .cmk-dr .j{border-color:#0b0b0c}html[data-theme=light] .cmk-dr .l{background:#AD3409}
html[data-theme=light] .cmk-jet{stroke:#0b0b0c}html[data-theme=light] .cmk-las{fill:#AD3409}
'''
css=css.replace('.cmk-kl{stroke:#F2EEE6}.cmk-kw{stroke:rgba(242,238,230,.55)}','.cmk-jet{fill:none;stroke:#F2EEE6;stroke-width:1.6}.cmk-las{fill:#FFC21A}')
css=css.replace('html[data-theme=light] .cmk-kl{stroke:#0b0b0c}html[data-theme=light] .cmk-kw{stroke:rgba(11,11,12,.45)}','')
css=css.replace('.cmk-gap{stroke:#FFC21A;stroke-width:3;stroke-linecap:round}','.cmk-gap{stroke:#FF5A1F;stroke-width:1.4;stroke-dasharray:3 2}')
css=css.replace('html[data-theme=light] .cmk-gap{stroke:#AD3409}','html[data-theme=light] .cmk-gap{stroke:#AD3409}')
sheet=open('sheet.svg').read();det=open('detail.svg').read()
f=lambda x:'%.2f'%x
html=f'''<style>{css}</style>
<div class="cmk" id="coral-make">
 <div class="cmk-h"><div><p class="num">01 · CORAL PAIR · HOW IT GETS MADE</p><h3>CUT STRAIGHT <em>FROM THE FILE</em></h3></div><p class="cmk-l">No mould, no tooling: each coaster is one flat part cut from the solved outline, measured, nested and priced at 500 pairs before any cut.</p></div>
 <div class="cmk-g">
  <div>
  <figure class="cmk-f">{sheet}
   <figcaption class="cmk-dr">{det}<p><b>{F['gapA']:.2f} MM NARROWEST GAP</b><i class="j"></i>waterjet stream ≈ 1.0 mm<br><i class="l"></i>laser beam ≈ 0.2 mm<br>Both drawn to scale inside the gap (estimates). Part B: {F['gapB']:.2f} mm.</p></figcaption>
  </figure>
  <p class="cmk-tf"><b>TEST FIRST</b> Laser the acrylic proof sheet: check every gap cuts clean and the {F['webA']:.1f} mm branches survive handling. Then waterjet and anodise one aluminium part and check it stays flat to 0.5 mm.</p>
   <p class="cmk-st"><b>NOT CUT YET.</b> The outline, nest and numbers come from the file; no coaster has been made.</p>
  </div>
  <div>
   <table class="cmf cmk-t"><tbody>
    <tr><th scope="row">Outline</th><td>110 mm across · {F['perimA']/1000:.2f} m of edge per part<small>From this page’s live rule at its default setting, as in the table render at the top (the Rhino solve above branches differently).</small></td></tr>
    <tr><th scope="row">Sheet · yield</th><td>Proof: 600 × 400 mm acrylic, {F['nA']} A + {F['nB']} B, {F['yl']:.1f} %<small>Production, 1220 × 610 mm: A {F['acr']['n']} up in 3 mm cast acrylic ({F['acr']['y']:.1f} %) · B {F['alu']['n']} up in 1.5 mm aluminium ({F['alu']['y']:.1f} %).</small></td></tr>
    <tr><th scope="row">Process · finish</th><td>A: CO₂ laser, gloss edge on cast acrylic · B: abrasive waterjet, deburr, bead-blast, Sky anodise<small>Waterjet leaves no heat tint on the aluminium before anodising.</small></td></tr>
    <tr><th scope="row">Kerf vs gap</th><td>Gap {F['gapA']:.2f} mm (A) · {F['gapB']:.2f} mm (B) · kerf ≈ 0.2 / 1.0 mm<small>Both clear the page’s 1.5 mm rule. Thinnest branch: A {F['webA']:.1f}, B {F['webB']:.1f} mm.</small></td></tr>
    <tr><th scope="row">Tolerance</th><td>Profile ±0.2 mm · flat to 0.5 mm · gap ≥ 1.5 mm<small>Design targets, not measured parts.</small></td></tr>
    <tr><th scope="row">Unit cost<span class="cmk-est">ESTIMATE</span></th><td>≈ ${f(C['P'])} a pair at 500 pairs, no tooling<small>A ${f(C['A'])} = ${f(C['A_mat'])} sheet + ${f(C['A_cut'])} laser ({f(C['A_min'])} min at $1.50) + ${f(C['A_edge'])} edge · B ${f(C['B'])} = ${f(C['B_mat'])} sheet + ${f(C['B_cut'])} waterjet ({f(C['B_min'])} min at $2.50) + ${f(C['B_blast'])} blast + ${f(C['B_anod'])} anodise · pack ${f(C['pack'])}. Assumed sheet prices ($55 acrylic, $45 aluminium), cut speeds (20 / 30 mm/s) and shop rates.</small></td></tr>
   </tbody></table>
  </div>
 </div>
</div>
'''
open('block.html','w').write(html);print(len(html))
