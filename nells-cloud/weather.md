# Your job: weather.py: clouds, rain and hand props
```
class Cloud:  Cloud(name, kind, size=1.0)        # kind 'white', 'rain', 'dry'
  update(t, over, bob=1.0, grow=1.0)             # over = world point of a crown; floats about 0.45 above it, slow bobbing and sway that depend only on t
class Rain:   Rain(name, width=1.0, depth=0.8)
  update(t, center, top_z, ground_z=0, amount=1.0, width=None, depth=None)   # falls from top_z to ground_z under the cloud
class Puddle: Puddle(name, radius) ; place(x, y, z=0.012, v=1.0) ; update(t)
def umbrella(name, color) -> obj
class Pot:    pot(name, color) -> Pot ; set_bloom(v)
```
- Clouds are the stars: thick, puffy, hand-made-looking, about 0.95 wide and 0.5 high at size 1, a smooth fused shape (metaballs converted to a mesh through the depsgraph with bpy.data.meshes.new_from_object, or overlapping balls whose creases look good), flatter underneath, soft white with a little subsurface and a faint cool underside. 'rain' = heavier, blue-grey, darker belly, still attractive. 'dry' = tiny (45%), thin, cream-coloured, slightly wispy. Visible under every look, never see-through.
- Rain: about 90 thin bright streaks (one or two mesh objects, not 90 objects), falling about 5 units/s in seeded places, looping seamlessly in t, readable against both light and dark backgrounds on a phone, yet faces behind it remain clear. Plus 10-14 small splash crowns/rings on ground_z that pop and fade in time with drops. amount scales the number of streaks. No streak below ground_z or above top_z.
- Puddle: thin irregular glossy disc, dark, reflective, with two or three expanding ripple rings.
- umbrella: origin = grip on the handle, +Z up along the shaft, canopy 1.5 wide at 0.95 above the grip, eight panels with scalloped edge, thickness, curved handle.
- Pot: .obj with origin at the pot's base centre, terracotta 0.26 wide, 0.24 high, with one plant about 0.4 high. set_bloom(v): 0 = brown, drooping, sad; 1 = upright, green, big happy flower in the given colour.

Everything must be deterministic in t. Every class has .obj as its root, shown and hidden through base.show.

Reply with a short plan and then the complete file in one ```python block.
