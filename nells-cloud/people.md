# Your job: people.py
```
def build_people() -> dict   # {'nell','pip','baker','gent','tall','stout'} of Person
```
Follow the proportions of BLUEPRINT.md (convert axes), but with separate elbows and knees and completely new people:
- nell: about 30, gentle, a little tired but dignified. Bright yellow raincoat with big buttons, long wet-looking dark plum hair stuck flat to head and shoulders, teal rubber boots, freckles. The heroine: most saturated colours.
- pip: small child (scale 0.75), big round ears, messy ginger hair, red striped jumper, dungaree shorts.
- baker: sturdy woman, white cap, pink apron, brown skin, dark curls.
- gent: old man, white moustache, bowler hat, bottle-green waistcoat.
- tall: thin woman, 1.08 scale, silver bun, glasses, plum coat.
- stout: big round man, ginger beard, navy jacket, orange scarf.

Person API: root (empty on the floor between the feet), joints dict {Body, Chest, Head, Shoulder_L, Elbow_L, Hand_L, Hip_L, Knee_L, Ankle_L and the same with _R}, scale.
- reset(): standing pose, arms relaxed clear of the body, neutral face.
- place(x, y, yaw=0, z=0): yaw in radians, 0 faces -Y, positive turns toward the person's left (+X).
- foot(side, pos, yaw=0, pitch=0) and hand(side, pos, pole=None): two-bone IK to world points for sole centre and **wrist**; side is 'L' or 'R'; reach is clamped, limbs never stretch.
- hand_on_body(side, x, y, z, pole=None): uses the pose table of directing-standard.md section 4 (its x, y, z in y-up, converted inside), following a leaning chest.
- sit(x, y, seat_z=0.52, yaw=0): bottom on the seat, thighs forward (-Y), shins down, feet flat on the floor for adults; pip's legs dangle.
- walk(x0, y0, x1, y1, t, speed=1.1): deterministic walk along a line with planted feet, counterswinging arms, slight body bob; returns current (x, y).
- lean(forward, side=0, twist=0): chest angles. look(target, amount=1): head toward a world point, limited to 60 degrees sideways and 25 up/down; test the sign for targets on both sides.
- face(name, blink=0): neutral, smile, joy, sad, wow, shy (small uneven smile, brows up inside). Exactly one mouth visible.
- mouth(level): 0 closed, 1 half open, 2 wide, for speech, on top of the current brows.
- top() -> world point of the crown, for the cloud.

Eyes are simple dark ovals with a highlight, sitting proud of the face so nothing z-fights. A hand block reaches 0.11 past the wrist; keep it out of the body in every built-in pose. Coats must not let legs poke through, also when sitting (split panels follow the thighs). Use matrices computed from your own transforms, never stale matrix_world. Skin: sss 0.1-0.2. Clothes: sheen and fine bump.

Reply with a short plan and then the complete file in one ```python block.
