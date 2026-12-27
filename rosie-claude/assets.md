# Asset rules for "Rosie's Cloud" (Sculta models, animated later in Three.js)

A 30-second vertical film in the "In this town" style: chunky, blocky, toy-like people in a cosy storybook town. Target look: a high-end vinyl-toy diorama. Rounded edges that catch light, clean colour areas, rich small details, nothing thin and flat, nothing noisy.

## Tool
Write `models\<folder>\<name>.sculta`, then run in PowerShell:
`.\rosie-claude\sculta.ps1 -Models <folder>\<name>` (several names separated by commas; `-View front|iso|back|left|right|top` for one large view). It takes about 1-3 s and writes `<name>.glb`, a four-view `<name>.png` and prints errors, triangle count and bounds. Open the PNG with Read and judge it with your eyes.
Language reference: `sculta-spec.txt` in the same folder (read it once, completely). Example: `..\kits\town-object-kit\town-kit\flashlight.sculta`.

## Conventions
- Metres, **Z up, the front faces -Y, the character's left is +X**. Ground is z = 0. An adult is 2.0 high.
- Every visible part gets `| mat("<name>", color=(r,g,b), roughness=...)`. Material names start with their kind, because the renderer adds the surface quality by name: `skin_ hair_ cloth_ knit_ rubber_ leather_ metal_ glass_ wood_ plaster_ tile_ stone_ soil_ leaf_ stem_ petal_ clay_ cloud_`. One name = one colour in a file. Colours are sRGB 0-1; saturated but slightly soft, never pure white or black.
- **Every edge is rounded**: `bevel(all, w, segs=3)`, w = 0.012-0.045 for body parts, 0.01-0.03 for wood and stone. No raw boxes.
- Parts touching each other overlap by 0.005-0.02 or stand clearly proud (at least 0.006). Never two surfaces in the same plane: that flickers.
- Copies (tiles, planks, petals, leaves) with `inst(...)`. At most 60,000 triangles per model, 150,000 for a house. Small things use low `segs`.
- Local helpers start with `_`.
- Slight handmade irregularity (rotation 1-3 degrees, size +-4% with `rand`) for tiles, planks, stones, petals. People are precise.

## How to work
Build silhouettes first, look at the picture, then add the details that make it charming. Two or three look-and-improve passes per model, patching lines and not rewriting files. Be critical: compare with `..\kits\town-object-kit\town-kit\asset-sheet.png` and `..\kits\resident-character-kit\character-kit\turnaround.png`; yours should be richer and softer. Write only inside your own models folder. Do not change the tool. Do not spawn other agents.
Finish with a reply of at most 25 lines: per model the final bounds, triangle count, group and part names that matter, material names, and any known weakness. No code in the reply.
