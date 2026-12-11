# Design audit of the write-up

The write-up (`docs/index.html`) went through a critique with the Impeccable design skill on 2026-12-11. Two reviews ran separately: a design review against Nielsen's heuristics, and an automated detector with browser measurements at 1440×900 and 390×844, in light and dark themes, in Korean and English. The heuristic score was 21/32 (66%).

## Fixed

| Finding | Fix |
|---|---|
| The chart tooltip never appeared (CSS kept `display: none`) | Shows on hover, keyboard focus and tap |
| Chart labels rendered at about 5 px on phones | The chart redraws at the container width. The headline point has a label, and the y axis has a title |
| Table 2 overprinted its CER column at 390 px | Settings wrap inside their cell |
| The chart showed points that Table 2 did not list | Table 2 lists every point and adds the offline references |
| "Delay excludes compute time" appeared only under Limits | Also in the chart caption and the Table 2 caption |
| "thr" and "임계값/threshold" were both used | "임계값/threshold" everywhere |
| Faux italic on Korean group rows | Korean rows use weight instead of italic |
| The sticky first column of Table 1 was transparent | It has the page background |
| The top bar wrapped onto three lines on phones | One line. The brand text hides below 420 px |
| Diagram accent labels were 4.0:1 in the light theme | A darker accent for text, 4.5:1 or more |
| No copy button on code blocks | Copy button, always visible on touch screens |
| Wide figures gave no hint that they scroll | Swipe hint and edge shadows on phones |
| Reference [2] was never cited | Cited at the first mention of Nano |
| List items ran past the prose measure | Lists are capped at 66ch |

## Deferred

| Finding | Why |
|---|---|
| Narrow versions of the two diagrams for phones | The diagrams scroll sideways with a hint. A second layout of each is a larger piece of work |
| Back-links from references to the citing text | Browser back works |
| Unused CSS left from the earlier write-up | No visible effect |
