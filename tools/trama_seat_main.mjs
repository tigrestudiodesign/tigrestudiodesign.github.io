import fs from 'fs';const P='./project/';
const W=(f,s)=>fs.writeFileSync(P+f,s);
W('base.part.txt',`partdown 2
part "Base de exhibición" {
  material "Birch plywood" (density: 0.68 g/cm3)
  color "#E9E2D3"
  made by cnc_router
  // why: shows the seat at a height where the underside can be seen
  sketch tabla_s on xy(-150) { t = rect(360, 250, center: [0, -10], corner: 18) }
  tabla = extrude(tabla_s, 18, down: true)
  canto = chamfer(edges(tabla.start, tabla.sides), 1.5)
  frame o = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])
}
`);
W('tija.part.txt',`partdown 2
part "Tija corta" {
  material "6061-T6"
  color "#26272B"
  made by turn
  // why: a plain stand-in for the seatpost
  tubo = tube(along: [[-22, 0, -148], [-22, 0, -65]], d: 27.2)
  sketch pie_s on xy(-150) { p = circle(d: 58, center: [-22, 0]) }
  pie = extrude(pie_s, 6)
  frame o = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])
}
`);
const CL=['abrazadera','abrazadera_tapa','abrazadera_pernos'];
const L=[['#FF5A1F','FIRME','tafetán'],['#58BFE6','ELÁSTICA','sarga'],['#FFC83D','LISA','satén'],['#A78BD6','RESPALDO','cintas']];
W('letras.part.txt',`partdown 2
part "Letras de la base" {
  material "UV ink" (density: 0.001 g/mm3)
  color "#26272B"
  made by print(process: "UV print")
  sketch t_s on xy(-150) {
    a = text("TRAMA", height: 17, font: bold, at: [-160, -122])
${L.map((l,i)=>`    n${i} = text("${l[1]}", height: 5, font: bold, at: [${-52+i*56}, -112])\n    s${i} = text("${l[2]}", height: 4.5, font: sans, at: [${-52+i*56}, -121])`).join('\n')}
  }
  tinta = extrude(t_s, 0.3)
  frame o = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])
}
`);
L.forEach((l,i)=>W(`muestra_${i}.part.txt`,`partdown 2
part "Color: ${l[1].toLowerCase()}" {
  material "UV ink" (density: 0.001 g/mm3)
  color "${l[0]}"
  made by print(process: "UV print")
  sketch q_s on xy(-150) { q = rect(12, 12, center: [${-61+i*56}, -115], corner: 2) }
  tinta = extrude(q_s, 0.3)
  frame o = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])
}
`));
W('abrazadera.part.txt',`partdown 2
part "Abrazadera: cuna de abajo" {
  material "6061-T6"
  color "#8E9199"
  made by machine
  // why: half-round seats hold both rails from below
  sketch b_s on xy(-0.6) { b = rect(50, 60, corner: 4) + rect(58, 18, corner: 6) }
  cuna = extrude(b_s, 12, down: true)
  riel_l = cut(along: [[-40, 22, 0], [40, 22, 0]], d: 7.1)
  riel_r = cut(along: [[-40, -22, 0], [40, -22, 0]], d: 7.1)
  sketch h_s on xy(-0.6) { h = repeat(circle(d: 6.6), at: [[-21, 0], [21, 0]]) }
  paso = cut(h_s)
  frame o = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])
}
`);
W('abrazadera_tapa.part.txt',`partdown 2
part "Abrazadera: tapa de arriba" {
  material "6061-T6"
  color "#8E9199"
  made by machine
  // why: the two bolts pull this lid down on the rails
  sketch b_s on xy(0.6) { b = rect(50, 60, corner: 4) + rect(58, 18, corner: 6) }
  tapa = extrude(b_s, 7)
  canto = fillet(edges(tapa.end, tapa.sides), 2)
  riel_l = cut(along: [[-40, 22, 0], [40, 22, 0]], d: 7.1)
  riel_r = cut(along: [[-40, -22, 0], [40, -22, 0]], d: 7.1)
  sketch h_s on xy(7.6) { h = repeat(circle(d: 5.2), at: [[-21, 0], [21, 0]]) }
  rosca = cut(h_s)
  frame o = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])
}
`);
W('abrazadera_pernos.part.txt',`partdown 2
part "Pernos de la abrazadera (2)" {
  material "Class 8.8 steel" (density: 7850 kg/m3, modulus: 205 GPa, yield: 640 MPa)
  color "#C9CCD2"
  bought
  designation "ISO 4762 M6 x 25"
  sketch c_s on xy(-12.6) { c = repeat(circle(d: 10), at: [[-21, 0], [21, 0]]) }
  cabeza = extrude(c_s, 6, down: true)
  sketch v_s on xy(-12.6) { v = repeat(circle(d: 6), at: [[-21, 0], [21, 0]]) }
  vastago = extrude(v_s, 20)
  sketch x_s on xy(-15.6) { x = repeat(ngon(6, across: 5), at: [[-21, 0], [21, 0]]) }
  hex = cut(x_s, depth: 3)
  frame o = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])
}
`);
const u=['base','tija','letras','muestra_0','muestra_1','muestra_2','muestra_3'];
W('main.asm.txt',`partdown 2
assembly "TRAMA, silla tejida" {
${u.map(k=>`  use ${k} = part("${k}.part")`).join('\n')}
${CL.map(k=>`  use ${k} = part("${k}.part")`).join('\n')}
  use silla = assembly("silla.asm")
${u.slice(1).map(k=>`  joint ${k}_fix = fixed(base.o, ${k}.o, same_way: true)`).join('\n')}
${CL.map(k=>`  joint ${k}_fix = fixed(base.o, ${k}.o, same_way: true, offset_a: place(origin: [-22, 0, -55], z: [0, 0, 1], x: [1, 0, 0]))`).join('\n')}
  joint silla_fix = fixed(base.o, silla.aro.o, same_way: true)
  fit tija_en_abrazadera = pressed(tija, abrazadera, by: 4)
  fit rosca_pernos = threaded(abrazadera_pernos, abrazadera_tapa)
}
`);
W('design.json',JSON.stringify({v:1,createdOnFiles:{v:1,at:'2026-12-24T01:05:00Z'},title:'🟨 D · PRODUCT · TRAMA silla tejida',units:'metric',couldInjure:true,suggest:[{title:'Try it',about:'Siéntese y vea cómo cede cada zona'},{title:'Estimate sag',about:'Estimate: cuánto baja según el peso'},{title:'Build it',about:'Tejer, montar y tensar la silla'}]},null,1));
