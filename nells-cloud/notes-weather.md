# Revise weather.py (previous version and a sheet of test pictures attached)

Clouds and pots are lovely in shape. Keep the API. Return the complete new file.

1. Rain streaks are far too thick and too white: like falling sticks. Make them 0.007-0.011 wide and 0.12-0.24 long, about 130 of them, rounded, pale blue-white, partly transparent (alpha about 0.55, small emission), slightly slanted 3 degrees. They must be spread evenly over the full width and depth under the cloud: now the left part is empty at the top and the column has a diagonal gap. Streaks start inside the cloud's underside.
2. The rain cloud's dark belly looks like a separate lozenge with a hard edge. Blend the colour smoothly from light blue-grey on top to darker below with a gradient based on the object-space height in the shader, one material for the whole cloud. The balls intersect with visible creases: fuse them (metaballs converted to a mesh, or a bmesh cloud smoothed at creases with a voxel-like remesh modifier evaluated once through the depsgraph and stored with bpy.data.meshes.new_from_object). Same for the white cloud.
3. The puddle has a jagged star outline and floating layers. Make a smooth rounded blob outline (sum of 3-4 low sine waves, 64 points), one flat disc 0.004 thick, dark blue-grey, roughness 0.03, with 3 thin soft concentric ripple rings that expand and fade.
4. Splashes: small thin rings plus 3 tiny drops each, clearly smaller than now.
5. Pot flowers: the blooming flower head should be bigger (0.2 wide), facing half up and half to the front (-Y), so the petals are visible from the front.
6. The umbrella canopy is flat and thin like a sheet when seen from the side: give it a real dome 0.35 high.
