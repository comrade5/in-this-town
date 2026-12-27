# Town object construction kit

Use the five GLBs as scale masters. The finished red-haired resident is 2.021 units high; use H = 2 for planning. Three.js uses Y up. Source timestamps refer to the supplied Darkness episode. Inspect the attached crops beside the built examples.

![Source shapes at five timestamps](kits/town-object-kit/town-kit/reference-details.jpg)

## Trees: two different canopy structures

**Garden tree.** Around 44.5–50.9 s the clearing tree has a visible narrow trunk and vertically stacked, egg-shaped crown masses. The prominent example in the clearing is pale; green foliage appears elsewhere in the town. The sample uses the stacked silhouette with garden-green materials. Its measured bounds are 1.32 × 4.11 × 1.38 (width × height × depth), about two residents tall. The trunk tapers from radius 0.16 to 0.09 over 2.38 units. Its first fork starts at Y 1.62. Stack three intersecting ellipsoidal crowns at Y 2.27, 2.92, and 3.49. Their diameters are 1.36/1.22/0.89 across X. A small lateral offset breaks the vertical symmetry. Use subdivided icosahedra with a deterministic radial perturbation so each cluster has one readable outline. The source's mottled, almost pebbled leaf surface is simplified to facets in the kit.

**Forest tree.** At 56.6–63 s the camera looks below broader crowns and between forked trunks. The constructed tree is 3.70 × 5.41 × 3.03. Taper the base from radius 0.32 to 0.20 at a fork around Y 2.52. Grow three lateral boughs from approximately Y 2.57. Place a flattened crown at the end of each bough and a fourth, larger elliptical crown at Y 4.62. The top mass is 2.48 × 1.52 × 2.04. Keep the lower trunk exposed so a character can be seen walking between trees. For a variant, move a branch endpoint and its crown together. Change azimuth first, height second; preserve the empty space below the fork. The neutral asset uses muted green-blue foliage. Deep night blue and the luminous mushrooms in the source belong to scene lighting and separate props.

## House: repeat one structural bay

At 33.5 s the side elevation has plaster panels, dark timber strips, a steep red roof with ribbed blue-gray inserts, cross-divided windows, red shutters and projecting flower boxes. The visible levels repeat that vocabulary. The model reconstructs an original three-storey exterior from it. The footprint, front door, hidden elevations and exact floor pitch are design choices.

| Construct | Dimensions and placement in the sample |
|---|---|
| Shell | 5.40 × 6.36 × 4.00 above a stone base. Finished bounds with roof, flues and threshold are 6.15 × 8.62 × 5.03. Origin is the ground center. The front door faces +Z. |
| Bay | The front's two equal bays are centered at X ±1.32. Floor beam centers are Y 0.36, 2.45, 4.54, 6.62. Uprights and floor beams are 0.14 wide. The beam line continues around the corner. |
| Window | Use a 1.15 × 1.16 casement, a recessed-looking blue pane, one 0.049-wide vertical mullion and a 0.052-high horizontal transom. Each front shutter is 0.28 wide. Place the planter 0.63 below the window center; it projects in front of the wall. Five simple foliage/flower clusters break the hard sill silhouette. |
| Roof | Rise 1.80 over half-span 2.70 gives a 33.7° roof pitch. Extend the fascia past both walls. Each plane has two framed, ribbed panels sitting parallel to the slope. The ridge, chimney and chimney cap are individual meshes. |
| Door | Leaf 1.10 × 2.12 × 0.10. Hinge at the left edge of the leaf. Rotate the named Door_hinge node around local Y. Entry geometry is open behind the leaf. The kit supplies an exterior; interiors would be a separate scene. |

**Create another building.** For a corner shop, preserve the floor pitch and roof pitch. Replace the ground-floor pair of openings with a door and a wider display window; keep the posts at both ends of the opening. Carry the upper-floor beam across the top of the shopfront. Reuse the upstairs casement and shutter profile. A variant made by stretching the entire model will also stretch the door, timber thickness and mullions.

## Wearable: use the wearer as the measuring stick

At 50.9 s the blond wearer's rear projection is about 200 px high in the source crop. The pack body spans roughly 55 px wide and 65 px high, approximately 0.27 H wide and 0.32 H high. The green-jacketed character carries a roll above a similar bag. At 52.1 s the side angle reveals the projecting pocket and flap. These two views support the front silhouette and layer order; the strap backs, unseen thicknesses and bevel radii are construction choices.

- **Main envelope:** 0.555 × 0.648 × 0.274, corner radius 0.055. Build it in wearer coordinates, with +Z toward the wearer. The body's center sits 0.152 units behind the mounting plane.
- **Layer order:** body, upper flap shadow, rounded flap, two fasteners, lower box pocket. Pocket size is 0.442 × 0.222 × 0.105 with radius 0.035. Keep the flap and pocket volumes distinct in side view. Two gold buckle faces are 0.055 × 0.047 × 0.016.
- **Optional bedroll:** radius 0.086, length 0.54, axis along X, center 0.371 above pack origin. The full model including the roll is 0.783 high. Hide Optional_bedroll to get the simpler silhouette on the blond wearer.
- **Attachment:** on the existing resident attach the loaded backpack to Chest at (0, −0.014, −0.168). The rigid rear straps are built for this torso. A thicker coat or a different rig needs its own clearance check.

## Hand tool: establish the grip, then build outward

At 52.1 s a compact dark flashlight hangs from the hand with a flared head and a bright circular face. Preserve those features when it is only a few pixels wide. The switch, grip rings and detailed reflector proportions are additions for closer shots.

Use the grip center as the object origin. The grip is a 12-sided cylinder, radius 0.057 and length 0.271. Flare from radius 0.057 to 0.098 over 0.098 length. Add a 16-sided bezel, radius 0.102, and an emissive lens just forward of it. The whole light measures 0.204 × 0.402 × 0.204. Three low rings mark the back of the grip. In the delivered GLB the beam direction is local +Y. A named Light_emitter transform marks the lens exit. Add a Three.js SpotLight there and point its target along that axis if a shot needs a beam on the ground.

For a new hammer or screwdriver, begin with the same hand-fit test. Establish the handle center and the working direction, then choose the head size by checking it beside the character's hand in the intended shot. A hammer's head needs a readable sideways projection; a screwdriver needs a readable axial tip. Preserve the grip origin as the outer silhouette changes.

## Runtime and editable sources

GLTFLoader returns a scene for each asset. This example targets the previously delivered resident GLB; handR is the loader's right-hand mesh name.

```js
const chest = resident.scene.getObjectByName('Chest');
chest.add(pack.scene);
pack.scene.position.set(0, -0.014, -0.168);

const hand = resident.scene.getObjectByName('handR');
hand.add(torch.scene);
torch.scene.position.set(0, -0.01, 0.07);
torch.scene.rotation.x = 2.35;

house.scene.getObjectByName('Door_hinge').rotation.y = -Math.PI / 2;
```

- **For Sculta workers:** flashlight.sculta is the geometry source for the delivered flashlight. It was evaluated with sculta-3d 0.5.0 in strict assembly mode. To reproduce its raw mesh, run `sculta eval --strict --scene --pivot origin --out flashlight-raw.glb flashlight.sculta`. The DSL uses Z along the tool; this GLB export maps that axis to +Y. The delivered assembly adds the grip and emitter nodes for Three.js.
- **For Three.js workers:** town-assets.mjs exposes independent constructors for the house, garden tree, forest tree and pack, plus a compatible procedural flashlight. It imports Three.js and its RoundedBoxGeometry addon. The material palette and each mesh's named dimensions, transforms and parent are included. For many repeated houses, use instancing or batch static meshes by material after selection; the editable house keeps the repeated elements separate.
- **For the director:** use catalog.json to find the file, root and bounds. For each new asset, specify the closest existing example, its intended screen size, and the dimensions or attachment points that must survive the variation. Preview the new asset both alone and beside its wearer or doorway.

All five GLBs loaded in Three.js and passed glTF validation with zero errors and warnings. The supplied hand mount followed the animated resident's wrist through the walk. A ray through the entrance hit the closed leaf and cleared the open doorway. The kit contains newly constructed geometry; inferred depths, materials under neutral light and unseen surfaces are approximations.
