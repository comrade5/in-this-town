# Resident character construction sheet

Build target: the red-haired resident standing beside the window at 13.60 s in the supplied video. The expression details also use the three-quarter close-up at 40.00 s. This kit includes the starting character, a fitted cap variation, two animation clips, the dimension manifest and a rebuild script. Use the GLB as the scale master when building the next resident or wearable.

## 1. Establish the silhouette

![Source measurements](kits/resident-character-kit/character-kit/landmarks.jpg)

Use sole-to-crown height H. At 13.60 s the crown is around image y=575, the chin around 750, the partly obscured shirt/trouser transition near 920, and the lowest sole around 1136. The standing projection is about 561 px. Therefore the chin sits at (1136−750)/561 ≈ 0.69 H above ground, the waist ≈ 0.38 H, and the **head including styled hair occupies about 31% of standing height**. At 12.60 s the front-facing reader gives a second check: the head is approximately 220–230 px wide against roughly 855 px standing height, or 0.26 H. Hair style, camera perspective and pose introduce uncertainty. Use ±0.02 H for the vertical landmarks and ±0.025 H for the head-width comparison. The 40 s close-up is suitable for surface shapes and facial placement; its camera angle distorts widths.

The sample uses a nominal H of 2.00 scene units. The completed bareheaded mesh measures 2.021 units including the angled hair tips. The constructed chin is at 1.38 (0.683 of finished height), and the hip pivot at 0.78 (0.386). Depths, hidden pivots, bevel radii, material values and clip timings are reconstruction choices. No orthographic source, rest pose or original rig was available.

## 2. Build the rigid masses

Use +Y up, +Z forward, and X across the shoulders. The root sits on the floor midway between the feet. Dimensions below are **width × height × depth** in scene units. Use a rounded cuboid with planar face centers and a constant-radius edge fillet. Edge rounding is local to each rigid mass. Maintain a flat front plane for facial graphics.

| Piece | W × H × D | Edge radius | Placement or construction |
|---|---|---|---|
| Head shell | 0.490 × 0.404 × 0.430 | 0.044 | Center 0.202 above neck. Width is 1.21 × shell height. Depth is 0.88 × width. Jaw terminates in a short radius and a flat underside. |
| Shirt | 0.558 × 0.596 × 0.293 | 0.014 | Center at world Y 1.084. Width is 1.14 × head width. Box shoulders; aligned vertical side seams. Collar and hem are separate shallow bands. |
| Upper sleeve | 0.245 × 0.445 × 0.300 | 0.012 | Arm hangs straight down from the shoulder. Its front plane nearly aligns with the shirt front. |
| Cuff | 0.249 × 0.054 × 0.304 | 0.006 | Thin contrasting ring at sleeve end. The 0.002-unit overhang on each side catches the light. |
| Hand | 0.235 × 0.132 × 0.280 | 0.012 | One warm-colored blunt block beneath cuff, with a small inset on all sides. |
| Each trouser leg | 0.270 × 0.632 × 0.282 | 0.009 | Centers at X ±0.139. Leaves a 0.008 center seam. Use one uninterrupted shin-to-thigh silhouette. |
| Shoe upper | 0.274 × 0.121 × 0.340 | 0.017 | Toe projects forward beyond trouser plane. Two cream graphic lace marks sit on the toe face. |
| Outsole | 0.281 × 0.056 × 0.350 | 0.009 | Lower surface sits at world Y 0. Slight lip around the shoe separates it from the ground. |

The assembled neutral arm span from outer cuff to outer cuff is 1.019 units. A full-size figure should show a nearly 2:1 ratio between outer-arm width and head-shell width. Use the torso and head width as the shared fit dimensions when making coats, uniforms and helmets.

## 3. Rig and animate

Each visible piece is rigidly parented to one transform. In Three.js use the named rotation nodes loaded from the GLB and an AnimationMixer. No skin weights or deforming elbows are required for these clips. Shoes, laces and trousers follow their hip as a single leg. Head, facial marks and fitted accessories rotate together.

| Joint | Parent | Local pivot (X, Y, Z) | Motion |
|---|---|---|---|
| Root | Scene | (0, 0, 0) | Place in world; translate along the path for a traveling walk. |
| Chest | Root | (0, 1.09, 0) | Owns shirt, shoulders and neck. Add small torso yaw for turns. |
| Head | Chest | (0, 0.29, 0) | World Y 1.38. Pitch around X, turn around Y, tilt around Z. |
| Shoulder L/R | Chest | (±0.385, 0.25, 0) | World Y 1.34. Forward swing is negative X rotation for a downward limb. |
| Hip L/R | Root | (±0.139, 0.78, 0) | Rotate the whole leg about X for the stride. Left is +X in this rig. |

**Included walk.** Loop period 0.80 s. Keys at 0, 0.20, 0.40, 0.60 and 0.80 s. Left hip pitch goes −23°, 0°, +23°, 0°, −23°; the right hip takes the opposite sign. The corresponding shoulder counterswings at 17°. Interpolate quaternion tracks. This is an in-place locomotion sample. For traveling shots, set character translation from the world path and tune speed against a planted shoe in the camera view. The endpoints of the loop match. **Included look-up.** Move from neutral to −13° pitch at 0.22 s, then −18° pitch / +8° yaw at 0.52 s and hold through 0.88 s. This provides a quick neck-pivot and accessory-fit test.

## 4. Construct the face and hair

**Face.** The local head origin is the middle of the jaw underside. The front plane sits at Z +0.215. Place eye centers at (±0.105, 0.175, 0.216). Each eye is a very shallow 0.045 × 0.063 × 0.012 dark oval; center separation is 43% of head width. Add a single 0.013 × 0.016 cream highlight toward the upper left of each eye. Set brows at Y 0.240, width 0.070, thickness 0.017, just forward of the face plane. The sample has a shallow three-piece smile centered near Y 0.09. To match the startled 40 s frame, swap the smile for a single vertical dark oval about 0.035 × 0.050, with a small muted pink lower inset. The swap is an expression recipe, not an included animation. Keep all marks attached to the face transform.

**Hair.** Build a dark rounded base, a nape block, two narrow side pieces, four overlapping fringe locks, three upper locks, and a rear filler. The locks are thick beveled rectangular solids. Example: the second fringe lock measures 0.126 × 0.244 × 0.210 with a 0.032 radius; rotate (−26°, −2°, +13°) in XYZ order and center at (−0.074, 0.424, +0.154) relative to the head pivot. Its front edge projects beyond the forehead and casts a small contact shadow. Stagger neighboring tips in height and lean. Preserve gaps where the outer contour crosses the background. The manifest supplies every lock’s transform. Use darker color on the underlayer so the fringe remains legible against the same-colored crown. Broad locks should still read when the image is reduced to 180 px wide.

**Materials.** PBR base colors are specified as sRGB hex in the manifest and converted to linear values when exported. All sample surfaces use metallic 0 and roughness 0.8. Skin is #E8B59B, shirt #2258BD, trousers #204398, shoe #832B29; the three hair values are #541A1D, #8B261F and #A33827. These are neutral-light construction colors. Warm window light and blue forest fill will shift them in the rendered scene. Apply directional lighting in Three.js after the neutral silhouette passes review.

## 5. Fit a new wearable: short-bill town cap

This is an original extrapolation for adding unseen accessories. Use the same flat planes, softened perimeter edges and small number of solid color regions as the resident. Parent each piece to Head. All coordinates below are local.

| Cap piece | Construction |
|---|---|
| Crown | Rounded box, 0.550 × 0.222 × 0.505, radius 0.084, center (0, 0.438, −0.010). Overall width is 112% of the head shell. Keep the center top planar and the corners broad. |
| Lower band | Rounded box, 0.539 × 0.069 × 0.486, radius 0.031, center (0, 0.350, −0.006). Use the darker cap material. |
| Bill | Rounded rectangular slab, 0.480 × 0.041 × 0.276, radius 0.019, center (0, 0.335, +0.218). Pitch −5°. Front extent is near Z +0.356, about 0.14 forward of the face. |
| Top button | Flattened ellipsoid, 0.052 × 0.025 × 0.050, center (0, 0.556, −0.012). |
| Hair fit | Hide the base, crown, fringe and rear filler under this cap. Retain nape and side pieces. The bill stays above the brows. Inspect the overlap in side and three-quarter views, then play look_up. |

For another cap or helmet, vary crown height, bill shape and material while preserving the head interface. For a taller hat the visible height may change; keep the chin, eyes, shoulders and hips at the existing coordinates.

## 6. Agent handoff and checks

1. **Director / Opus.** Give the worker a specific base model and list only the intended changes. Example: “Duplicate resident-cap. Make a transit worker with an ochre cap crown, navy band, a uniform jacket and a small enamel badge. Keep head_shell, Face, pivots and shoe-to-floor placement. Return front, side and three-quarter previews at the same scale.”
2. **Geometry / DeepSeek with Sculta.** Build an accessory in head-local coordinates from the supplied width, clearance, center and front direction. Export separate rigid pieces where material or movement differs. Include origin, units and attach-point name. For example the complete cap attaches to Head. Preserve any local transforms when adding it to the scene.
3. **Rig and rendering / Sonnet with Three.js.** Load the GLB with GLTFLoader, retain its node hierarchy and play the embedded clips. Place the scene root once. Compare first in orthographic front and side views, then reproduce the 13.60 s three-quarter camera and lighting to judge resemblance. Check that the gaze, chin and brim stay readable at phone size.
4. **Accept a new resident** when chin is 0.67–0.71 H and waist 0.36–0.40 H for a comparable hairstyle, head width stays within 0.235–0.285 H, feet meet the floor, the shoulder drives cuff and hand together, and accessories stay attached through a head turn. A tall hat can deliberately change H; use the bareheaded height for that test.
5. **Known differences.** The preview uses orthographic ambient/directional shading. The source uses perspective and colored scene light. The sample uses open eyes and simplified hair, cuffs, trouser seams and shoes. The source’s blue-shirt resident has half-lidded eyes at the window. Match that expression and the window lighting for a shot-level reconstruction.

![Constructed model in neutral orthographic views](kits/resident-character-kit/character-kit/turnaround.png)

## Files

- resident.glb and resident-cap.glb contain original meshes, materials, named rigid transforms and both clips. They load directly in Three.js.
- dimensions.json is the editable construction manifest. build_character.py uses Python, NumPy and Pillow to rebuild the two models and turnaround in the same directory. Fine facial graphics and shirt graphics are defined in the builder.
- landmarks.jpg contains two annotated source crops for comparison. turnaround.png shows the generated meshes.
