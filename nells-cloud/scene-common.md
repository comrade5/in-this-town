# Your job: one shot of "Rosie's Cloud"

Write a module `<id>.py` with exactly:
```
def build(ctx):            # called once. ctx.cam (camera object), ctx.seconds, ctx.frames, ctx.lines (list with who, start, end, first, digits), ctx.scene
    ...                    # create place, people, clouds, props, look, camera fits
    def update(t): ...     # sets everything for time t; called for every frame, in any order
    return update
```
The heroine is called **Rosie**; in people.py her key is still 'nell'. The attached modules are finished and tested: read their code and use their real names and signatures. Never change them. common.md contains the conventions and safety rules; directing-standard.md the camera, staging, hand and face rules (y-up there: convert).

Requirements for every shot
- **One continuous camera set-up, no cuts inside the shot.** It fills the whole duration given in the brief and starts and ends on a readable picture.
- First lines of update: reset() everyone who is used; hide everyone and everything that is not used (once, in build).
- Every person has their own cloud over their head (white by default) from weather.py, updated from person.top(). Clouds, faces and required props must be completely inside the picture: include each cloud in the camera box (about 1.1 above the crown, 0.55 to each side).
- Frame with fit_camera and person_box or explicit points; test by thinking through the numbers. Picture 9:16 is narrow. Faces at most 35 degrees away from the camera. Nothing covers a face or key prop, at the start and at the end.
- People stand on z = 0, sit with sit(). Hands never inside bodies or props. Two people never overlap: at least 0.58 apart on the bench, 0.75 standing.
- Everyone is alive: small breathing, a blink every 2-4 s at different times, head turns with ease. Clear poses, anticipation, a small overshoot. No robotic constant motion and nobody moves in unison.
- During narration all mouths stay closed. Only a speaker uses mouth(level) with digits[frame - first].
- Use depth of field gently (focus on the key face, fstop 2.8-5.6) except in wide shots.
- Call only what the shot needs; build_place() once.

Reply with: the shot in five sentences, a check of the camera numbers, then the complete file in one ```python block.
