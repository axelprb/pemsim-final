#import "@preview/fletcher:0.5.8" as fletcher: diagram, node, edge
#set page(width: auto, height: auto, margin: 4mm)
#set text(font: "Times New Roman", size: 8pt)
#let place(pos, name, label, tokens: 0) = node(pos, if tokens > 0 { text(9pt)[•] } else { [] }, name: name, shape: circle, radius: 3.2mm, stroke: 0.6pt)
#let trans(pos, name) = node(pos, [], name: name, shape: rect, width: 1.2mm, height: 6mm, fill: black)
#let lbl(pos, body) = node(pos, text(7pt, body), stroke: none)
#diagram(
  spacing: (9mm, 7mm),
  trans((0, 0), <a>), lbl((0, -0.55), [_a_ (datang)]),
  place((1, 0), <Q>, [Q]), lbl((1, -0.55), [Q (antrean)]),
  trans((2, 0), <s>), lbl((2, -0.55), [_s_ (mulai)]),
  place((3, 0), <B>, [B]), lbl((3, -0.55), [B (sibuk)]),
  trans((4, 0), <c>), lbl((4, -0.55), [_c_ (selesai)]),
  place((3, 1.2), <I>, [I], tokens: 1), lbl((3.55, 1.2), [I (idle)]),
  place((2, 2.4), <U>, [U], tokens: 1), lbl((1.45, 2.4), [U (up)]),
  trans((3, 2.4), <f>), lbl((3, 2.95), [_f_ (rusak)]),
  place((4, 2.4), <D>, [D]), lbl((4.55, 2.4), [D (down)]),
  trans((3, 3.4), <r>), lbl((3, 3.95), [_r_ (pulih)]),
  edge(<a>, <Q>, "-|>"), edge(<Q>, <s>, "-|>"), edge(<s>, <B>, "-|>"), edge(<B>, <c>, "-|>"),
  edge(<c>, (4, 1.2), <I>, "-|>"), edge(<I>, (2, 1.2), <s>, "-|>"),
  edge(<U>, <s>, "<|-|>", stroke: (dash: "dashed")),
  edge(<U>, <f>, "-|>"), edge(<f>, <D>, "-|>"), edge(<D>, (4, 3.4), <r>, "-|>"), edge(<r>, (2, 3.4), <U>, "-|>"),
  edge(<U>, (2, 1.9), (4.6, 1.9), (4.6, 0), <c>, "<|-|>", stroke: (dash: "dashed")),
)
