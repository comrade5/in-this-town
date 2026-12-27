# Animation standard for the town shorts

Version 1.0 · Directing, character animation and review

Give this guide and one filled-in motion card to the worker making a shot. Use the same characters and clips across episodes. The director owns what the audience should understand; the animator owns how the movement reads on screen.

## 1. Write the motion card

Use one sentence with an observable ending. “Nori puts her ticket into the slot; the needle flips only after the ticket disappears” gives the animator a contact, a release and a visible consequence. “Make Nori interact with the machine” leaves all three open.

| Field | What to supply |
|---|---|
| Action and ending | Who acts, what moves, and the image that proves the action finished. |
| Rig, prop and starting pose | Asset names; which hand is free; where the feet, gaze and prop begin. |
| Timing | Duration, frame rate, and key frames or musical counts. Use 30 fps for these shorts. Frame numbers start at zero. |
| Contact schedule | Which foot, hand or prop touches what, over which frames. Name the frame a held object changes owner. |
| Movement through the scene | State whether the character stays in place, moves along a scene path, or carries movement inside the clip. |
| Camera and exit | What must remain visible, the last pose, and whether the action loops or leads into another shot. |
| Acceptance | A visible result and one measurable contact or timing check, where relevant. |

## 2. Choose a compatible character

Use the Pier Shuffle rigs for new actions that need bending elbows or knees. The older resident rig suits stiff-legged walks and simple turns. It lacks independent knees and elbows; an animation addressing those joints needs a rig upgrade or a separately authored version.

The Pier Shuffle character faces local +Z, stands on Y=0 and uses +Y as up. Left and right refer to the character. The character container places it in the world. Inside it, Body moves the weight, Chest turns the torso and Head directs the gaze. The arm chains are Shoulder_L → Elbow_L → Hand_L and their right-side equivalents. The legs are Hip_L → Knee_L → Ankle_L and their right-side equivalents. Shoes follow the ankles. Hats and glasses follow the head.

For a new costume, preserve joint names, rest positions, axes and parent relationships. Before reusing a clip on a different build, preview a deep knee bend, an overhead reach and a head turn with the accessories attached. Matching names alone cannot account for different limb lengths.

## 3. Build the action from contacts outward

1. **Block the event.** Pose the start, the instant of contact and the finish. Use a fixed camera first. Someone watching with captions and audio off should be able to say what changed.
2. **Choose the support.** Identify the planted foot and mark its contact point on the floor. Move the hips over that leg before lifting the other. For a heel pivot, mark the heel; for a toe pivot, mark the toe. On a moving boat, measure against the deck.
3. **Place the target.** Put the palm at the handle, button, ticket edge or dance partner’s hand. Solve the elbow and shoulder back from there. If the hand falls short, move the body closer, turn the chest or take a step. Keep the limb length consistent.
4. **Give the action a lead and a follow-through.** For an intentional reach, let the gaze find the target, turn the head or chest, then send the hand. For a surprise, the external event happens first. Use a brief settle after the main motion so the viewer can register the result.
5. **Check the intended camera.** Hands can touch correctly in 3D yet hide the object on screen. Rotate the wrist, separate the silhouettes, or move the camera until the contact is visible at phone size.

## 4. Recipes for recurring shots

| Action | How to animate it | What to look for |
|---|---|---|
| Walk and stop | Mark alternating heel strikes and toe-offs. Match forward body travel to stride length. On the last step, lower the hips slightly, catch the weight on the planted foot, then let the torso settle. | Watch the sole against one paving joint. It should stay there for the plant. |
| Turn and react | Pick the discovery frame. Move the eyes or head toward the cue, allow the chest to catch up, then hold the face long enough to see the expression. For a large turn, release a foot and step around. | The audience can locate the cue and identify the reaction without dialogue. |
| Pick up and carry | Move the empty hand to the prop’s grip. On contact, preserve the prop’s world position and orientation while attaching it to the hand. Then lift the combined hand and prop. Reverse the sequence to put it down. | The prop rests until contact and keeps the same grip through the carry. |
| Hand an object over | The giver owns it through the approach. Briefly pose both hands on different edges. Switch it to the receiver while preserving its world pose; release the giver and separate the hands. | Exactly one owner drives the object each frame. Its edges stay visible and it keeps its orientation through the transfer. |
| Operate a machine | Mark approach, contact, travel and response. Give a door its hinge, a wheel its axle, and a button its travel limit. Time the response to the moment the mechanism would trigger. | The button compresses under the fingertip. The indicator or machine reacts on the designated frame. |
| Dance | Lay out steps on a beat grid. Mark support foot, traveling foot, direction and height. Animate feet and pelvis first, then add opposing arm swings, chest rotation and a character-specific gesture. | The planted foot holds while weight moves above it. For a clap, the palms meet on the chosen accent. |

## 5. Worked motion card: a two-second ticket handoff

Proposed timing for a new shot. At 30 fps the displayed frames are 0–59.

| Frames | Staging and ownership |
|---|---|
| 0–9 | Ida holds the ticket by its left edge. Nori sees it. Both have a planted stance. |
| 10–24 | Ida extends the ticket. Nori opens her hand toward the free edge. Leave a visible strip of paper between the hands. |
| 25–29 | Both hands touch their assigned edges. The ticket still follows Ida. |
| 30 | Transfer to Nori’s hand, preserving the ticket’s world transform. The ticket should occupy the same place immediately before and after the ownership change. |
| 31–44 | Ida releases. Nori draws the ticket toward herself. Her eyes follow it. |
| 45–59 | Nori holds it for inspection; Ida’s hand relaxes. End with the ticket face readable for the next cut. |

Frame a medium two-shot if both grips are legible. Otherwise cut to the hands before frame 25 and keep that view through release. For a timing variant, shift the anticipation and hold first; preserve the order of contact, transfer and release.

## 6. Worked motion card: an eight-second dance loop

The shipped Pier Shuffle runs at 120 beats per minute. One beat is 0.5 seconds or 15 frames at 30 fps. Sixteen beats give 240 displayed frames, numbered 0–239. The animation also has an endpoint key at 8.0 seconds so playback can interpolate cleanly back to the beginning.

- **Counts 1–4:** mirrored side steps and touches. Establish the rhythm with a visible weight transfer.
- **Counts 5–8:** alternating forward heel digs. Counterbalance with opposite arms.
- **Counts 9–12:** quicker forward-and-back foot accents. Ida briefly tips her cap while Nori keeps the arm pattern.
- **Counts 13–16:** bring the feet back under the body, close the palms for the clap, open the arms, then recover the starting stance.

For another song, derive the beat duration as 60 divided by BPM. Keep exact beat times in seconds and round each event to its nearest output frame. Rounding one beat and repeatedly adding it will drift on tempos that do not divide evenly into the frame rate.

## 7. Review and release

Use these as initial house tolerances. Let H be the character’s standing height without tall accessories. An intentional slide, moving support or deliberately sharp loop should be marked on the motion card so it gets the appropriate check.

| Check | Review method and starting tolerance |
|---|---|
| Foot plant | Track one point on the contact surface of the sole from the first to the last frame of each declared plant. Maximum displacement from the starting position ≤ 0.005 H. Measure the entire interval; tiny errors per frame can accumulate. |
| Floor clearance | Check the lowest shoe point throughout the action against the supporting surface. Allow up to 0.0025 H penetration as a starting tolerance. Check toe and heel separately on rolls. |
| Prop continuity | At a transfer, compare the world pose immediately before and after changing parent at the same instant. It should be unchanged apart from numerical rounding. Scrub the adjacent frames for a jump or sudden spin. |
| Loop seam | Compare the endpoint with the start. For an in-place loop, use ≤ 0.0025 H translation difference and ≤ 1° rotation difference per animated joint. Watch three loops at speed for a hitch from mismatched incoming and outgoing motion. |
| Shot readability | Watch once muted at phone size and once at normal speed with the intended sound. The deciding contact, the character’s response and the exit pose should all be readable. |
| Export | Load the delivered GLB in Three.js and play the named clip. Check its duration, its joint targets and any attachments. Check the encoded video frame count against duration × frame rate. |

**Reference check already performed.** Both exported Pier Shuffle characters were reloaded in Three.js. Across the 16 declared support intervals, maximum displacement of the tested sole contact point was below 0.000001 scene units for each dancer. First-to-last keyed translation matched; maximum measured joint rotation difference was below 0.03°. These results cover plant drift and endpoint pose. They do not establish floor clearance on every swinging-foot frame or quality on another rig.

## 8. Handoff to the production team

The director supplies the motion card and chooses the reusable rig and clip. The geometry worker supplies a sized prop with a grip point, hinge or axle when needed. The animation worker handles posing, contacts, timing, attachments and camera in Three.js. Save reusable character motion in the GLB; keep episode-specific cameras, paths and story events in the scene.

Deliver the named clip, its compatible rig, duration, loop setting, contact schedule, and a phone-size preview. That is enough for the next episode’s director to select the move and for another animator to reproduce its timing.
