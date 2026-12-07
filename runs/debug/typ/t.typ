#import "@preview/charged-ieee:0.1.4": ieee
#import "@preview/fletcher:0.5.8" as fletcher: diagram, node, edge
#show: ieee.with(title: [Test], authors: ((name: "A"),), abstract: [x])
= Intro
#diagram(node((0,0), [A]), edge("->"), node((1,0), [B]))
