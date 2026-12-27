# How "Rosie's Cloud" was made, end to end

This guide explains how the Claude version of the 30-second film was made: [rosies-cloud-claude.mp4](rosie-claude/rosies-cloud-claude.mp4). It covers what each tool did, which kits and guides were used, every step in order, and how to make a new film the same way.

**Result:** 29.57 seconds, 8 shots, 1080 × 1920, 30 frames per second, with sound.

## 1. The short version

```
story + lines  ->  voices + music  ->  shot timing
                                          |
kits + guides  ->  written briefs  ->  Sonnet agents write Sculta models  ->  .glb files
                                          |
                    Three.js: people, sets, rain, light, camera, faces
                                          |
                    draft pictures  ->  look, fix, repeat  ->  final MP4  ->  checks
```

- **Sculta makes the objects.** It does not move anything.
- **Three.js makes the film.** It moves, lights and films the Sculta objects.
- **The kits and guides set the rules**, so separately made parts fit together.
- **Sound comes first**, because the voice decides how long each shot is.

## 2. What each thing was used for

### Tools

| Tool | Used for |
|---|---|
| **Claude Opus 5.6** | Directing: the briefs, the scripts, the animation, camera and light, and looking at drafts and fixing them |
| **Claude Sonnet 5.6** (6 agents at once) | Writing the Sculta models from the briefs |
| **Sculta 0.5.1** | 3D modelling with code. Turns a small text file (`.sculta`) into a 3D model (`.glb`) and a preview picture |
| **Three.js 0.170** | Everything that happens on screen |
| **Microsoft Edge, hidden** | Runs both Sculta and Three.js, so Node.js is not needed. It also turns the frames into video |
| **mp4-muxer 5.1.3** | Puts picture and sound into one MP4 |
| **Ming-3.0-tts-0.5B** | The voices, made on this laptop. The narrator is based on your recording |
| **Whisper** (faster-whisper small) | Checks that each voice take says the right words |
| **Python 3.10** | Mixes voices and music, and builds the comparison picture |
| **Blender** | Only used to check the finished MP4. It did not make any picture in this film |

### Exact model names

| Short name in this guide | Full name | Name to use in code or downloads |
|---|---|---|
| Claude Opus | **Claude Opus 5.6** | `claude-opus-5-6` |
| Claude Sonnet | **Claude Sonnet 5.6** | `claude-sonnet-5-6` |
| Ming (voices) | **Ming-3.0-tts-0.5B** by inclusionAI | `inclusionAI/Ming-3.0-tts-0.5B` on Hugging Face |
| Whisper (checks the words) | **faster-whisper small** by Systran | `Systran/faster-whisper-small` on Hugging Face |
| DeepSeek | **DeepSeek-V4.1-Flash-1214** | `deepseek-flash` in the DeepSeek API |

In this film, DeepSeek wrote only the music, which was reused.
The scripts ask for `deepseek-flash`. When we made these films in December 2026, DeepSeek's website listed that name as DeepSeek-V4.1-Flash-1214. It may point to a newer model later, so check their website before a new film.

### Kits and guides

| File | What it gave | Who used it |
|---|---|---|
| [BLUEPRINT.md](BLUEPRINT.md) | Body proportions: 2.0 high, chin height, head and shirt size | The agents making people |
| [CONSTRUCTION.md](CONSTRUCTION.md) | How to build a house from one repeated section | The agents making the town |
| [directing-standard.md](directing-standard.md) | Camera, posing, faces, crowds and light | Opus, before writing the shots |
| [animation-standard.md](animation-standard.md) | Movement rules, such as building an action from the contact points | Opus, read earlier in the project |
| [resident-character-kit](kits/resident-character-kit/) | A finished sample person; its turnaround picture was the quality bar | Opus and the agents |
| [town-object-kit](kits/town-object-kit/) | Sample objects, and `flashlight.sculta` as a language example | Opus and the agents |

The kit models themselves are **not in the film**. They were examples and measuring sticks. Every model you see was made new.

### Reused from the DeepSeek version

The story, voices, music and shot timing came from the `nells-cloud` folder. The music there was written by DeepSeek-V4.1-Flash-1214 as code. Reusing all this made the comparison fair, but it also means the 18 minutes below do **not** include making the story or the sound.

## 3. The steps

### Step 1. Story and lines

Each shot has one clear idea and at most one short line. The lines are in [film.json](nells-cloud/film.json).

| Shot | Seconds | What happens | Line |
|---|---|---|---|
| s1 | 3.2 | The town walks toward us, a white cloud over each head | In this town, everyone has their own little cloud. |
| s2 | 2.9 | Rosie stands in her own rain | Rosie's never stopped raining. |
| s3 | 3.9 | Two men slide away from her on the bench | Nobody sat next to Rosie. |
| s4 | 3.4 | Drought: plants wilt, a cloud pops | Then came the summer without rain. Every garden died. |
| s5 | 3.5 | From one wet flower to Rosie's full garden | Except one. |
| s6 | 3.5 | The town stands at her gate | Um, can we borrow you? |
| s7 | 2.8 | Close-up: surprise, a tear, joy | (none) |
| s8 | 6.3 | Everyone sits in her rain, flowers open | In this town, everybody sits next to Rosie. |

`lead` and `tail` in that file are the silent seconds before and after a line. Give the emotional moments more of them.

### Step 2. Voices, music and timing

1. [voices.py](nells-cloud/voices.py) makes four takes of each line and keeps the best one. It also writes [timing.json](nells-cloud/timing.json): the length of every shot, when each line starts, and how far the mouth opens in each frame.
2. `score.py` makes the music with maths only. [score.md](nells-cloud/score.md) is the brief it was written from.
3. [mix.py](nells-cloud/mix.py) lowers the music while someone speaks and writes `mix.wav`.

From here on, `timing.json` is the master clock for every shot.

### Step 3. Test the tools on something small

Before giving out any work, one test cloud went through the whole Sculta step. It worked, but looked like a potato. So the cloud agent was told to use more spheres, more size difference and a smaller blend. A one-minute test like this is cheaper than fixing 30 models.

### Step 4. Write the briefs

There is one file of general rules and three job files:

- [assets.md](rosie-claude/assets.md): rules for every model
- [assets-people.md](rosie-claude/assets-people.md): the six characters
- [assets-town.md](rosie-claude/assets-town.md): houses, bench, tree, lamp, stones, flags
- [assets-garden.md](rosie-claude/assets-garden.md): flowers, pots, clouds, cottage, fence

The rules that mattered most:

1. **One size system.** Metres, ground at 0, adults 2.0 high, the same front direction for all.
2. **Fixed joints for people.** Every part belongs to a named joint, such as `Head` or `ArmU_L`, at an exact position. That is why one animation script can move all six people.
3. **Empty faces.** Modellers add only a nose, ears and hair. Eyes and mouth are drawn later, so they can move.
4. **Material names with a meaning.** `cloth_`, `hair_`, `wood_`, `petal_` and so on. Three.js reads the first word and adds the matching surface.
5. **Rounded edges everywhere.** They catch the light and give the toy look.
6. **Size limits.** Flowers repeated many times stay below 9,000 triangles, but the close-up flower may have 60,000.

### Step 5. Sonnet agents build the models

Six agents worked at the same time, each on its own files:

| Agent | Models | Time |
|---|---|---|
| 1 | rosie, pip, baker | 6.9 min |
| 2 | gent, tall, stout | 5.6 min |
| 3 | three houses | 6.3 min |
| 4 | bench, tree, lamp, flower bed, bush, stones, flag | 2.8 min |
| 5 | flowers, roses, pot, healthy and wilted plant | 11.4 min |
| 6 | clouds, cottage, fence, gate, path stones, dead tree, crate, birdbath | 5.6 min |

The prompt for each one was short, because the rules were in the files:

> You are a 3D asset modeller. Work in `<folder>`. First read assets.md, then `<job file>` and sculta-spec.txt. YOU build only `<names>`. Another agent builds `<other names>`. Look at the preview pictures yourself and improve each model in 2-3 passes. Only write those files. Do not spawn agents. Finish with the short report assets.md asks for.

A Sculta model is plain text. This is the soil in the flower pot:

```
soil = revolve([(0,0.160),(0.1055,0.160),(0.1065,0.195),(0.085,0.204),(0.05,0.208),(0,0.212)], segs=32)
  | smooth(60) | mat("soil_dark", color=(0.28,0.17,0.11), roughness=0.95)
```

To build one model and get its preview picture (about 1 to 3 seconds):

```powershell
.\rosie-claude\sculta.ps1 -Models garden\pot
```

### Step 6. Write the film in Three.js

This was done **while** the agents were still modelling, because the joint names and sizes were already fixed.

| File | Job |
|---|---|
| [lib.js](rosie-claude/lib.js) | The toolbox: loads models, adds surfaces, draws faces, moves arms and legs, makes rain, clouds, grass, sky and light, and places the town and garden |
| [shots.js](rosie-claude/shots.js) | The eight shots: who does what and when, the camera, the light and the colour |
| [film.js](rosie-claude/film.js) | Renders the frames and makes the MP4 |
| [film.ps1](rosie-claude/film.ps1) | The command that starts it |

What makes the picture look good:

- **Many passes per frame.** Each final frame is the average of 32 pictures. The lens, sun, sky and time are shifted a little in each one. This gives background blur, soft shadows, movement blur and smooth edges.
- **Surfaces made by code.** Cloth has weave, wood has grain and hair has strands, with no image files.
- **Five light moods:** sunny, grey, drought, golden and after the rain. In shot 8, drought slowly changes to after the rain.
- **Faces drawn on a flat layer:** blinking, gaze, brows, smile, tears and mouth movement from `timing.json`.
- **Hands placed on a target.** You say where the palm goes and the elbow follows, so hands reach pots and laps.

### Step 7. Look at drafts and fix them

A draft shows 8 moments of a shot in one picture. It uses 10 passes at half size, so it is quick:

```powershell
.\rosie-claude\film.ps1 -Shots s1,s2
```

Then check a few frames at full size:

```powershell
.\rosie-claude\film.ps1 -Frames s2:40,s7:72
```

It took four rounds of fixes. All of them were in the light, camera and animation code; no model went back to an agent.

| Problem seen | Fix |
|---|---|
| Rosie's grey scene too dark, facial features too small | Brighter mood, bigger eyes, brows and mouth |
| People cut off, flowers covering faces | Camera moved back, plants made smaller and held lower |
| Elbows sticking out | Elbows told to point backwards |
| Drought too orange | Softer colours |
| No rain in shot 8 | The rain was made but never added to the scene |
| Gate across the big flower in shot 5 | Gate left out of that shot |
| Bright spots on the raincoat | Less shine on rubber |

### Step 8. Render and check

```powershell
.\rosie-claude\film.ps1 -Video -TimeoutSec 1500
```

This took 2.5 minutes for all 887 frames on the RTX 5060 laptop. It replaces the existing `rosies-cloud-claude.mp4`, so copy that file first if you want to keep it.

[check.py](rosie-claude/check.py) then read the film back and checked its length, size, frame rate and sound. [sheets.py](rosie-claude/sheets.py) made [the comparison picture](rosie-claude/deepseek-vs-claude.jpg). Still pictures cannot show everything, so always watch the film once with sound.

## 4. Time and cost

| Part | Clock time |
|---|---|
| Setup, tool test and briefs | about 2.5 min |
| Models by six agents, with the film code written alongside | about 11.5 min |
| Drafts and fixes (overlaps with the models) | about 6 min |
| Final render | 2.5 min |
| **Total, start to finish** | **18 min** |

Tokens: 27.4 million, about $14 at API prices. That is about $6.80 for Opus and $7.19 for Sonnet. Most of it was earlier context being read again, which is cheap per token.

## 5. Make a new film the same way

1. **Copy the pattern.** Make a new folder next to `rosie-claude`, and copy in `sculta.ps1`, `sculta-spec.txt`, `film.ps1`, `film.js`, `lib.js`, and `assets.md`.
2. **Write the story** as a new `film.json`. Keep one idea per shot and one short line.
3. **Make the sound.** Copy `voices.py` and `mix.py` next to `film.json`, have a new `score.py` written, then run voices first and mix second with `voice\env\Scripts\python.exe`. Voices need names that exist in `voice\cast`, such as `narrator` or `kid`.
4. **Change the fixed names.** `film.ps1` still points to `nells-cloud` for `timing.json` and `mix.wav`. The name `rosies-cloud-claude.mp4` is written in both `film.ps1` and `film.js`.
5. **List what you need to see.** Reuse finished models from `rosie-claude\models` first. Write job files only for new ones.
6. **Let agents build the new models**, each with its own list of files.
7. **Write a new `shots.js`.** For new characters, add their eye and brow colours in `lib.js`. For a new place, add a set there, like `kit.square` or `kit.garden`.
8. **Draft, look, fix.** Expect three or four rounds.
9. **Render, check, and watch it with sound.**

You can start with a message like this:

> Read VIDEO-GUIDE.md and make a new 30-second "In this town" film the same way. Idea: `<your idea>`. Show me the story and lines first. Reuse the models in rosie-claude\models where they fit, and let Sonnet agents build only the missing ones.

## 6. What to do better next time

- **Check the frame edges in every shot.** Some people are still cut off in shots 1, 3 and 8.
- **Fill the bottom of the last shot.** It has too much empty street.
- **Make smaller, softer hands.** The blocky fists look big in the close-up of shot 7.
- **Order only what the story needs.** The crate was built but never used.
- **Give the biggest job to two agents.** The flower agent took almost twice as long as the others.

## 7. Before you publish

- **Sculta** has a GPL-3.0 licence. That covers the program; check its terms if you plan to ship Sculta itself inside a product or website.
- **The voice** is based on a recording. Keep using only voices you own or have permission for.
- **Internet is needed** while rendering, because Three.js and mp4-muxer load from cdn.jsdelivr.net.
