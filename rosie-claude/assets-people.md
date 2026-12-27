# Your job: six people in `models\people\`: rosie, pip, baker, gent, tall, stout

Read `..\BLUEPRINT.md` (its axes are y-up/+z front; you use z-up/-y front). Keep its proportions: chin z 1.38, head shell 0.49 x 0.43 deep x 0.404 high, crown about 1.79 without hair, shirt 0.558 wide.

## Rig contract (the animation depends on it exactly)
Model everyone at 2.0 height, standing upright in the rest pose, arms straight down, centred on x = 0, in world coordinates. pip and tall are scaled later by the renderer. Every part belongs to exactly one joint through `| group("<Joint>")`. Joints and pivots (x, y, z):
Hips (0,0,0.78) | Chest (0,0,0.80) | Head (0,0,1.38) | ArmU_L (0.385,0,1.34) | ArmL_L (0.385,0,1.11) | Hand_L (0.385,0,0.89) | LegU_L (0.139,0,0.78) | LegL_L (0.139,0,0.45) | Foot_L (0.139,0,0.12), and the same with `_R` at negative x.
All parts of a joint move rigidly about its pivot, elbows and knees bend around the X axis up to 110 degrees. Therefore:
- Upper arm z 1.38 to elbow, forearm elbow to 0.91, both about 0.225 wide and 0.25 deep. At the elbow both pieces end in a half-round (cylinder along X, radius = half the depth, centred on the pivot) so a bent arm shows no gap. The forearm is 0.006 smaller than the upper arm on every side so that nothing flickers. The same for the knee (leg 0.262 wide, 0.27 deep). Shoulder top nicely rounded.
- Hand: a soft block 0.20 x 0.22 deep x 0.15 high from z 0.90 down to 0.75, plus a small thumb block at the front-inner side. Cuff in the ArmL group.
- Coat skirts, aprons and shorts below z 0.80 are split into a left and a right panel in LegU_L / LegU_R (they follow the thighs when the person sits), a small belt piece in Hips. Nothing hanging lower than z 0.42 in LegU.
- Feet: shoe or boot up to z 0.16 in Foot; taller boot shafts belong to LegL.
- stout: shoulders at x = +-0.44 (ArmU, ArmL, Hand), chest 0.68 wide with a big soft belly.

## Face
**Leave the front face plate empty**: no eyes, brows, mouth or cheeks; the renderer animates them on the flat front plane y = -0.215. Reserved area: |x| < 0.19, z from 1.42 to 1.665. Hair, hats and beards stay out of it (hair fringe ends at z 1.67 or higher, side hair at |x| > 0.20). Add only a small rounded nose at (0,-0.225,1.512), 0.05 wide, in a slightly redder skin tone, and ears where hair does not hide them.
- gent's moustache: two drooping volumes at z 1.487-1.515, |x| < 0.12, 0.035 proud of the face; the mouth will be below it at z 1.455.
- stout's beard: surrounds the lower face (z 1.33 to 1.45, jaw sides up to the ears), leaving the mouth area |x| < 0.09, z 1.435-1.49 free, plus a small moustache above it.
- tall's glasses: round-cornered dark frames around the eyes at (+-0.105, 1.555), lens opening at least 0.11 wide, no lens surface, temples to the ears.

## Characters
- **rosie** (heroine, most care): about 30, gentle. Bright yellow raincoat #F7B81A (`rubber_coat`): torso with soft A-line, collar, front placket with four big teal round buttons, two pockets with flaps, hood lying on the back, skirt panels in LegU to z 0.50. Long dark plum hair (#3B2036): smooth crown cap, side-swept fringe made of 3-4 thick overlapping locks, long locks falling in front of the shoulders to z 1.22 (Head group, |x| 0.20-0.27, y about -0.12, so they must not cut through the chest when she looks down 10 degrees) and a full back down to z 1.15. Teal rubber boots with a thick rim and sole. Dark leggings.
- **pip**: small boy: big round ears, wild ginger hair of 9-12 chunky tufts, red and cream striped jumper (real alternating bands, arms too), blue dungaree shorts with bib, straps and gold buttons, bare knees, white socks, red sneakers with cream soles.
- **baker**: sturdy woman, deep brown skin, dark curls made of balls, puffy white baker's cap, white shirt with rolled sleeves (forearms skin), pink apron: bib, straps, waist band, skirt panels, a pocket with a wooden spoon. Dark trousers, clogs.
- **gent**: old man, black bowler hat with curled brim and ribbon, white side hair, white moustache, white shirt with rolled cuffs, bottle-green waistcoat with gold buttons and watch chain, bow tie, grey pinstripe trousers, brown shoes.
- **tall**: older woman, silver hair with a high bun, glasses, plum coat to z 0.46 with lapels and cream blouse with a jabot, dark tights, buckle shoes.
- **stout**: big man, ginger hair and full beard, navy double-breasted jacket with brass buttons, thick orange knitted scarf with one hanging end, dark trousers, boots.
