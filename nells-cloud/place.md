# Your job: place.py
```
def build_place() -> Place
```
Place has:
- square: empty at the world origin. A cosy old-town square seen from negative Y. Cobbled ground (real slightly uneven bevelled stones near the bench, cheaper surface further away; no visible edge of the world), a curved row of 5 storybook houses behind (front walls from y = 5 to 7, different heights, coloured plaster, timber, tiled roofs with real tiles, shutters, windows, flower boxes), two trees, lamp posts, bunting high up. Between houses and bench: two raised garden beds with grass, shrubs and flowers. Fill a tall 9:16 picture: roofs and trees reach the upper third, sky above. Nothing tall at y < 1.5, so the camera at negative Y has a clear view.
- bench: wooden, 3.6 wide, centre (0, 0), seat height 0.52, depth 0.5, back rest on the +Y side, people on it face -Y. bench_seats: list of 6 x positions, 0.58 apart, for a crowded bench.
- set_dry(v): 0 lush and green, 1 dried out: grass and leaves straw-brown, flowers drooped and shrunken, soil pale. Also the flower boxes and trees. Works by blending material colours and scaling/rotating plants, cheap to call.
- garden: empty at world (40, 0, 0). Nell's cottage: small, crooked, charming, round-topped blue door at (40, 3.0), warm window, mossy roof, and in front an overwhelmingly lush garden (dense flowers in many colours, big leaves, climbing roses on the wall, puddles, glistening wet leaves), a stone path of width 1.4 along x = 40 from y = 3 to y = -3, and a low white wooden gate with picket fence at y = -3 (height 0.9). Flowers stay below 0.9 high next to the path so they never hide people standing on it. Beyond the fence (y < -3) is dry, cracked, straw-coloured ground: the contrast is the joke. Behind the cottage: hills and trees.
- The view from the path at about (40, 1) looking toward -Y, at visitors standing outside the gate, must be finished too: dry fields, two distant dried trees, hazy hills.
- set_only('square' or 'garden'): hides the other place completely.
- set_flowers_sway(t): light wind.

Use linked duplicate meshes (same mesh data) for stones, tiles, leaves and flowers; under 5000 objects and under 1.5 million triangles; building must take under 40 seconds.

Reply with a short plan and then the complete file in one ```python block.
