# Directing standard: camera, staging, poses and faces

Rules for any scene, cast and length. The episode brief supplies the story, durations and dialogue; if it conflicts with this guide, the brief wins. `animation-standard.md` covers contacts, foot plants and props; `BLUEPRINT.md` covers body proportions. This guide covers what the audience sees.

**H** is a standing adult's height (2.0 units). +Y is up, characters face local +Z, `_L` is on +X. Numbers marked *start* are sensible starting values, to be changed when the shot needs it. The others follow from the resident's dimensions.

## 1. Plan before coding

For each shot write one line: **what the viewer must understand → who must be visible → shot type → what changes → last image**. If a shot has no change, cut it or merge it.

- One idea per shot. Give the viewer about 0.5 s to find the subject before the important action, and hold the result for about 0.5 s (*start*).
- Cut when the viewer needs new information: a new subject, a reaction, a detail, a result. Consecutive shots should differ clearly in size or angle.
- Keep screen direction: someone moving left to right keeps doing so after the cut. Keep the camera on one side of the line between two people who interact.
- Stage only the people the shot needs. Someone outside the frame needs no place in it, but nobody may vanish or swap sides while the viewer can still notice. Anyone who matters to the story stays where they were.

## 2. Camera: calculate, never guess

List what must be visible as boxes, then let `fitCamera` find the closest position that contains them. Include the **whole range of motion**: raised arms, hats, steps, and where a moving person ends up.

**Tall 9:16 frames are narrow.** Visible width is only 0.56 × visible height. People stand at least 0.55 H apart, so the width decides how large they can be:

| People side by side | Largest height in the picture |
|---|---|
| 1, arms down | 85% |
| 1, arms spread wide | 50% |
| 2 | 46% |
| 3 | 30% |
| 4 | 23% |

If that is too small for the story, use more rows, fewer people, a closer crop or two shots. Do not squeeze people together.

| Situation | Recipe | Notes |
|---|---|---|
| Introduce a place | `wide` | People 20-28% of the height, buildings fill the rest. Something moves within the first second. |
| Whole-body action: dance, walk, fall | `full` | Feet and raised hands visible. The floor contact proves the action. |
| Two people talk or act together | `two` | Turn both 20-35° toward the camera, not in pure profile. |
| Dialogue, decision | `medium` | From the waist up, best with **one** person. In 9:16 two people only get closer if their outer arms are cropped; otherwise alternate singles. |
| Strong emotion | `close` | Head and shoulders. Short, and only after we know where we are. |
| Hands, prop, button | `detail` | The box is the prop plus both hands. Cut before contact, stay through the result. |
| Group or audience | `crowd` | Higher camera, staggered rows (section 3). |
| Someone walks or runs | `full`, moving | Fit once at the start and once at the end, then blend. Leave more space in front of them than behind. |

- Crop between joints: waist, mid-thigh or chest. Never at the neck, knees, ankles or fingers.
- Move the camera for a reason: push in as attention grows, pull back to reveal, pan to follow. Change subject size by at most about 10% per second unless it is a deliberate reveal (*start*). Ease in and out. Otherwise hold still.
- A final pose needs its own fit: calculate it with the arms where they end, not where they were.
- The camera must stay outside walls and objects. Foreground items may frame people, not cover them.
- If captions or app buttons will cover the bottom, raise `safe.b` to 0.20.

### Helpers: copy this block into the scene unchanged

```js
// HELPERS
// Corners of the space one person needs. arms: 'down' | 'raised' | 'wide' | 'cropped' (outer arms may leave the picture).
// from/to: visible part of the body as a share of H (0 = sole, 1 = crown). hat: extra height as a share of H.
function personBox(THREE, x, z, o = {}) {
  const H = o.H || 2, w = H * ({ down: 0.27, raised: 0.36, wide: 0.50, cropped: 0.16 }[o.arms || 'down']), d = H * 0.2;
  const y0 = H * (o.from || 0), y1 = H * ((o.to || 1.02) + (o.hat || 0)), out = [];
  for (const sx of [-w, w]) for (const y of [y0, y1]) for (const sz of [-d, d]) out.push(new THREE.Vector3(x + sx, y, z + sz));
  return out;
}
const SHOTS = { // angles in degrees; safe = empty border as a share of the picture: left, right, top, bottom
  wide:   { fov: 35, down: 9,  share: 0.25, safe: { l: 0.06, r: 0.06, t: 0.06, b: 0.10 } },
  crowd:  { fov: 32, down: 16, safe: { l: 0.05, r: 0.05, t: 0.08, b: 0.10 } },
  full:   { fov: 32, down: 3,  share: 0.80, safe: { l: 0.06, r: 0.06, t: 0.08, b: 0.10 } },
  two:    { fov: 32, down: 3,  safe: { l: 0.06, r: 0.06, t: 0.08, b: 0.12 } },
  medium: { fov: 30, down: 2,  safe: { l: 0.06, r: 0.06, t: 0.12, b: 0 } },
  close:  { fov: 28, down: 0,  safe: { l: 0.08, r: 0.08, t: 0.12, b: 0 } },
  detail: { fov: 28, down: 18, safe: { l: 0.15, r: 0.15, t: 0.20, b: 0.20 } }
};
// Closest camera that keeps every point inside the safe area. Exact, no iteration.
// o: a SHOTS entry, optionally with yaw (0 = camera on +Z, 30 = moved toward +X), aspect, H.
// share limits the size of a person of height H, so that surroundings stay visible.
function fitCamera(THREE, points, o) {
  const k = Math.PI / 180, yaw = (o.yaw || 0) * k, down = (o.down || 0) * k, s = o.safe;
  const f = new THREE.Vector3(-Math.sin(yaw) * Math.cos(down), -Math.sin(down), -Math.cos(yaw) * Math.cos(down));
  const r = new THREE.Vector3(Math.cos(yaw), 0, -Math.sin(yaw)), u = new THREE.Vector3().crossVectors(r, f);
  const ty = Math.tan(o.fov * k / 2), tx = ty * (o.aspect || 9 / 16);
  const R = tx * (1 - 2 * s.r), L = tx * (1 - 2 * s.l), T = ty * (1 - 2 * s.t), B = ty * (1 - 2 * s.b);
  let xr = -Infinity, xl = -Infinity, yt = -Infinity, yb = -Infinity, near = Infinity;
  for (const p of points) {
    const a = p.dot(r), b = p.dot(u), c = p.dot(f);
    xr = Math.max(xr, a - R * c); xl = Math.max(xl, -a - L * c);
    yt = Math.max(yt, b - T * c); yb = Math.max(yb, -b - B * c); near = Math.min(near, c);
  }
  let z = Math.min(-(xr + xl) / (R + L), -(yt + yb) / (T + B));
  if (o.share) z = Math.min(z, near - (o.H || 2) / (2 * ty * o.share));
  const x = (xr + R * z - xl - L * z) / 2, y = -yb - B * z; // centred sideways, lowest point on the bottom line
  const position = r.clone().multiplyScalar(x).addScaledVector(u, y).addScaledVector(f, z);
  const quaternion = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(r, u, f.clone().negate()));
  return { position, quaternion, fov: o.fov };
}
// Apply a fit, or an eased blend of two (w from 0 to 1).
function setCamera(camera, a, b = a, w = 0) {
  const e = w * w * (3 - 2 * w);
  camera.position.lerpVectors(a.position, b.position, e);
  camera.quaternion.slerpQuaternions(a.quaternion, b.quaternion, e);
  camera.fov = a.fov + (b.fov - a.fov) * e; camera.updateProjectionMatrix();
}
// Staggered audience places behind z = front. Returns [x, z] pairs, nearest row first.
function crowdSpots(counts, front, spacing = 1.2, gap = 1.3) {
  return counts.flatMap((n, row) => Array.from({ length: n }, (_, i) => [(i - (n - 1) / 2) * spacing, front - row * gap]));
}
// Hand target that follows the body: x, y, z as in the pose table, for an adult of H = 2.
function handOnBody(THREE, p, side, x, y, z, pole) {
  p.root.updateWorldMatrix(true, true);
  const q = p.joints.Chest.getWorldQuaternion(new THREE.Quaternion());
  p.hand(side, p.joints.Chest.localToWorld(new THREE.Vector3(x, y - 1.09, z)), pole && new THREE.Vector3(...pole).applyQuaternion(q));
}
// END HELPERS
```

### Examples: the same tools in different scenes

```js
// EXAMPLES
const examples = {
  // One person, arms may go up at any time
  solo: () => fitCamera(THREE, personBox(THREE, 0, 0, { arms: 'raised' }), SHOTS.full),
  // Two people talking, seen slightly from one side
  talk: () => fitCamera(THREE, [...personBox(THREE, -0.6, 0), ...personBox(THREE, 0.6, 0)], { ...SHOTS.two, yaw: 12 }),
  // The same talk, closer: only the upper bodies count, and the outer arms may be cropped
  talkMedium: () => fitCamera(THREE, [-0.55, 0.55].flatMap(x => personBox(THREE, x, 0, { from: 0.42, arms: 'cropped' })), SHOTS.medium),
  // A reaction
  reaction: () => fitCamera(THREE, personBox(THREE, 0, 0, { from: 0.55 }), SHOTS.close),
  // A small object at table height, seen from above
  prop: () => fitCamera(THREE, [new THREE.Vector3(-0.3, 0.95, 0.2), new THREE.Vector3(0.3, 1.25, 0.6)], SHOTS.detail),
  // A performer in front of seven onlookers in two rows
  audience: () => fitCamera(THREE, [[0, 0.6], ...crowdSpots([4, 3], -0.9)].flatMap(([x, z]) => personBox(THREE, x, z)), SHOTS.crowd)
};
// A walk from x = -1.5 to x = 1.5: fit both ends (box widened toward the walking direction) and blend with the walk
const walkFit = x => fitCamera(THREE, [...personBox(THREE, x, 0), ...personBox(THREE, x + 0.5, 0)], SHOTS.full);
const walkShot = (camera, w) => setCamera(camera, walkFit(-1.5), walkFit(1.5), w);
// END EXAMPLES
```

Compute fits once in `build`, not every frame.

## 3. Groups and crowds

- Neighbours in a row: 0.55-0.65 H between centres. Rows: 0.6-0.7 H apart, each shifted by half a space so faces show **between** the heads in front. `crowdSpots([4, 3], z)` does this; alternate even and odd rows. Behind a single performer in the centre, start with an **even** row so nobody stands directly behind them.
- At most 3-4 people per row in a 9:16 frame. For more, add a row or show only part of the group.
- Tall hats go in the back row, children in the front row or at the edges.
- The main character gets clear space: nearer to the camera, brighter or more colourful, with nobody directly behind the head.
- Faces matter more than bodies. Bodies may overlap; every visible person's eyes and mouth must be unobstructed. Either show a person clearly or leave them out.
- Give each onlooker one simple, slow action that suits their job or prop. Offset the timing so they do not move in unison. Reactions spread through a group over 0.2-0.5 s.

## 4. Hands and bodies

Hands sink into bodies because the target is set for the **wrist** while the hand is a large block around it. Keep the wrist at least 0.32 in front of the chest's centre or 0.45 to its side. When a hand is in front of the body, point the elbow outward and slightly **forward**, otherwise the forearm cuts through the ribs. Add the thickness of coats, aprons, bags and instruments.

Tested wrist positions for the standard resident (H = 2, left hand; for the right hand negate x and the first `pole` number). Use `handOnBody` so they follow a leaning or twisting chest.

| Pose | x, y, z | Elbow direction (`pole`) |
|---|---|---|
| Relaxed at the side | 0.45, 0.93, 0.04 | default |
| On the hip | 0.48, 1.04, 0.08 | default |
| In front of the chest | 0.22, 1.20, 0.34 | [0.8, -0.3, 0.6] |
| Clap, hands meeting | 0.18, 1.32, 0.32 | [0.8, -0.3, 0.6] |
| Holding something out | 0.30, 1.16, 0.36 | [0.8, -0.3, 0.6] |
| Wave | 0.62, 1.62, 0.12 | default |
| Fist up | 0.50, 1.76, 0.07 | default |
| Pointing sideways | 0.78, 1.42, 0.12 | default |

- The arm reaches only 0.45 from the shoulder at (±0.385, 1.34). For anything further, step closer or lean.
- Check the path as well as the ends: a hand going from hip to chest must swing **around** the front. Add a middle pose in front of the body.
- Two hands on one object: place the object first, put a grip point on each side, then solve both arms to the grips.
- Hands of different people meet at one shared world point halfway between them.
- Standing legs are nearly straight. Bend knees only to land, crouch, step or bounce.

## 5. Movement that reads

- **Silhouette first.** The action must be recognisable as a black shape. Hands belong beside the body or clearly in front of it, not lost against the torso.
- **Vary the shape.** Consecutive actions change at least two of: arm height, stance width, body height, facing. No arm pose lasts more than about a quarter of a shot unless the story needs it; both arms up is reserved for peaks.
- **Key poses on time.** Put actions in a table `{ time, pose }`. Move for 0.12-0.35 s, then hold long enough to read. With music, key poses land on beats: `beat = 60 / BPM`.
- **Contrast.** A quiet moment before a big action makes it bigger. Only one thing on screen asks for attention at a time.
- **Copying or answering** another character comes 0.2-0.4 s later, with a small difference in size or style.
- **End** with a stable pose that says how the story turned out, then only breathing and blinks.

## 6. Eyes, faces and speech

- Characters look at what matters to them, before they act on it. For a face pointing to +Z, a target at local `(x, y, z)` needs `yaw = Math.atan2(x, z)` and `pitch = -Math.atan2(y, Math.hypot(x, z))`. **Check the sign:** a target on the character's left (+X) needs positive yaw. Limit to ±60° and ±25°; turn the chest or feet for more.
- Keep faces at least three-quarters toward the camera during important expressions. No hard shadow across the eyes.
- The expression follows the story: *before → discovery → result*. Change it at the moment of the cause, not on a timer. Show exactly one mouth at a time.
- Blink every 2-5 s, at different times for each character, and not during the key expression.
- **Only the speaker's mouth moves.** During someone else's line or narration use closed mouths; even a still open grin looks like talking. Open laughs wait for gaps in the dialogue.
- With recorded audio, drive the mouth from its loudness, once per video frame, compared with the loud parts of that line (95th percentile): below 40% closed, 40-80% half open, above 80% wide (*start*). The brief supplies the digits; use them as given.
- Without audio, open and close about 4-5 times per second in groups that match the words, and close at every comma and full stop.
- The speaker is visible and among the largest people in the shot, or clearly off screen.

### Keep the important thing visible (the most common mistake)

- In every shot, name the one face or object the viewer must see. Nothing may stand between it and the camera: no hand, sleeve, prop, cap, post or other person.
- **Cheat toward the camera, as in theatre.** Turn the body so the face is at most 35° away from the camera, even if the person then does not quite face what they look at. This matters most when they speak.
- **Raised hands go beside the face**, at least 0.35 to the side. Objects being read or shown are held at belly or chest height, not in front of the face.
- **Hands touch objects from the side or below.** The palm never covers letters, a dial or the point of contact. In a detail shot only the hand and sleeve enter, from one edge of the picture; the head stays out.
- To look up at something high, use about half of the full head turn, so eyes stay visible under hair and caps.
- At night, add a soft fill light from the camera side until faces are clearly readable.
- At the start of every update hide **all** people and props, then show only what this shot needs. Forgotten props on the ground are a frequent mistake.
## 7. Light and picture

- One main light from the front side, about 30-50° above and 30-50° to the side of the camera, soft fill, a weak light from behind. Faces are brighter than the background behind them.
- Clothes contrast with the wall behind them. If they match, move the person or change the background.
- Fill a tall frame in layers: people below, buildings, signs, trees or bunting above. No large empty floor or sky unless emptiness is the point.

## 8. Shot card with a filled example

| Field | Example: a baker's surprise |
|---|---|
| Must understand | The bread she takes out of the oven is enormous. |
| Visible | Baker, oven door, bread; one customer. |
| Shots | `full` she pulls, nothing moves → `detail` hands slip on the handle → `two` bread pops out, customer steps back. |
| Boxes | Shot 3 includes the bread at its **final** size and both people's final positions. |
| Eyes | Baker: handle → bread → customer. Customer: baker → bread. |
| Faces | Focus → strain → wide eyes; the customer reacts 0.3 s later. Mouths closed while the narrator speaks. |
| Last image | Baker hugging the bread, both faces visible, hands on the crust and not inside it. |

## 9. Check before replying

1. Is every required face visible, in every shot, at the start **and** at the end?
2. Does the frame contain the raised arms, hats, props and final positions?
3. Could any wrist be closer to a body than the clearances in section 4?
4. Do heads turn **toward** their targets? Test one on the left and one on the right.
5. Does anyone other than the speaker have an open mouth during speech?
6. Do consecutive poses look different as silhouettes?
7. Is anything large empty, cropped at a joint, or hidden by a foreground object?
8. In every shot: is the key face or object uncovered for the whole shot, and are unused people and props hidden?
