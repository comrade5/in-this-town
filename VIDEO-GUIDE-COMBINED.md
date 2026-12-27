# A new film with Opus + DeepSeek + Sculta + Three.js

This is the plan I recommend for the next film. It takes the best part of each earlier film:

- the **look and fast rendering** of the [Claude version](VIDEO-GUIDE.md) (Sculta + Three.js)
- the **low price** of the [DeepSeek version](VIDEO-GUIDE-DEEPSEEK.md)

> **Not tested yet.** Each tool has worked in one of our films, but DeepSeek has never written Sculta models for us. Do the small test in step 1 before a whole film.

## 1. Who does what

| Part | Who | Why |
|---|---|---|
| Story, lines, briefs | **Claude Opus 5.6** | Everything else depends on these |
| 3D models | **DeepSeek-V4.1-Flash-1214** writes, **Sculta** builds | This is the most text to write, and DeepSeek is far cheaper. In the last film, Sonnet's models cost $7.19 of about $14 |
| Music | **DeepSeek-V4.1-Flash-1214** | It already wrote the music for "Rosie's Cloud" |
| Voices | **Ming-3.0-tts-0.5B**, on this laptop | No API cost, and it already has your narrator voice |
| Animation, camera, light | **Claude Opus 5.6**, in Three.js | See below |
| Rendering | **Three.js** in hidden Edge | 2.5 minutes, compared with about 21 in Blender |
| Final check | **Opus, then you** | Opus cannot hear the sound |

### Exact model names

| Short name in this guide | Full name | Name to use in code or downloads |
|---|---|---|
| Claude Opus | **Claude Opus 5.6** | `claude-opus-5-6` |
| DeepSeek | **DeepSeek-V4.1-Flash-1214** | `deepseek-flash` in the DeepSeek API |
| Ming (voices) | **Ming-3.0-tts-0.5B** by inclusionAI | `inclusionAI/Ming-3.0-tts-0.5B` on Hugging Face |
| Whisper (checks the words) | **faster-whisper small** by Systran | `Systran/faster-whisper-small` on Hugging Face |
| Claude Sonnet | **Claude Sonnet 5.6** | `claude-sonnet-5-6` |

Sonnet is only the backup, in case DeepSeek's models are not good enough. Sculta is version 0.5.1 and Three.js is version 0.170.
The scripts ask for `deepseek-flash`. When we made these films in December 2026, DeepSeek's website listed that name as DeepSeek-V4.1-Flash-1214. It may point to a newer model later, so check their website before a new film.

**Why not let DeepSeek animate too?** Shots were the most common thing to fix in both DeepSeek films. Every fix means Opus must look, write a note and look again. The shot file for a whole 30-second film is only about 23 KB, so it is cheaper for Opus to write it once than to correct it many times.

## 2. The main idea: DeepSeek checks its own models first

Sonnet agents could run Sculta and look at their own pictures. DeepSeek cannot: it only answers one message at a time. So a small script does those steps for it:

```
rules + brief  ->  DeepSeek writes a .sculta file
                        |
                 Sculta builds it  ->  error?  ->  send the error back
                        |
                 preview picture   ->  send it back: "compare with the brief, fix it"
                        |
                 up to 3 rounds, then stop
                        |
                 one sheet with all models  ->  Opus looks once
```

Opus does not take part in these rounds, so they use no Opus tokens. In the DeepSeek film, about $6.57 of the $8.26 was Claude directing, so this is where money can be saved.

**This script does not exist yet.** It can be built from two we have:

- [ask.ps1](nells-cloud/ask.ps1) sends text and pictures to DeepSeek and saves the code it returns. Its system message must change from "Blender artist" to "Sculta modeller".
- [sculta.ps1](rosie-claude/sculta.ps1) builds a model and saves its preview picture, errors, size and triangle count.

## 3. What to reuse

| Reuse | From |
|---|---|
| Renderer: `film.ps1`, `film.js` | [rosie-claude](rosie-claude/) |
| Toolbox: `lib.js` (surfaces, faces, arms, walking, rain, light) | [rosie-claude](rosie-claude/) |
| Finished models: 6 people, 3 houses, cottage, trees, flowers, clouds, props | [rosie-claude/models](rosie-claude/models/) |
| Model rules: [assets.md](rosie-claude/assets.md) and the joint rules in [assets-people.md](rosie-claude/assets-people.md) | rosie-claude |
| Sculta language: [sculta-spec.txt](rosie-claude/sculta-spec.txt) | rosie-claude |
| Voices and sound: [voices.py](nells-cloud/voices.py), [mix.py](nells-cloud/mix.py) | nells-cloud |
| Camera and posing rules: [directing-standard.md](directing-standard.md) | main folder |

**Reusing models saves the most time and money.** If the new film happens in the same town, you may need only a few new models.

## 4. The steps

### Step 1. Small test (do this first)

Ask DeepSeek for **one easy model and one hard one**, for example a mailbox and a new person. Go on only if:

- both build without errors within 3 rounds
- they look as good as the models in `rosie-claude\models`
- the person has the right joint names, so it can walk and sit

If the easy one passes and the person fails, let DeepSeek make objects and use Sonnet or Opus for people.

### Step 2. Story and lines (Opus)

- One idea per shot, at most one short line, about 8 shots for 30 seconds.
- Write it as `film.json`, like [this one](nells-cloud/film.json).
- **You approve the story here.** Changes later cost much more.

### Step 3. Sound (Ming + DeepSeek)

1. Make the voices. This also creates `timing.json`, which sets the length of each shot.
2. Opus writes the music brief with exact seconds, like [score.md](nells-cloud/score.md).
3. DeepSeek writes `score.py`, and `mix.py` checks it and mixes the sound.

The music can be made while the models are being built.

### Step 4. Model list and briefs (Opus)

List every object the story needs, and mark each one **reuse**, **recolour** or **new**. Write a brief only for the new ones. A good brief gives numbers:

> **mailbox**: 1.2 high, 0.4 wide, on a wooden post. Rounded red box with a small door at the front, a brass handle and a little flag on the side. Materials: `metal_red`, `metal_brass`, `wood_post`. Below 10,000 triangles. Front faces -Y, stands on z = 0 at the origin.

### Step 5. DeepSeek builds the models

Each request must contain everything, because DeepSeek cannot open your files:

1. `assets.md`, but without the parts about running tools and opening files
2. `sculta-spec.txt`
3. the brief for this model
4. for a person: the joint rules and [BLUEPRINT.md](BLUEPRINT.md)
5. one finished `.sculta` file as an example, such as `models\people\baker.sculta` for a person
6. a preview picture of that example, as the quality bar

Run several models at the same time. Put **one model in each request**, so one failure does not spoil the others.

### Step 6. Shots (Opus)

Opus writes `shots.js` while the models are being built. Sizes and joint names are already fixed in the briefs, so there is no need to wait. A new place needs a new set in `lib.js`, like `kit.square` or `kit.garden`.

### Step 7. One look at all models (Opus)

Opus looks at one sheet with every new model and sends all notes together. One good round is better than five small ones. If a model is still wrong after that, Opus fixes it directly.

### Step 8. Drafts and fixes (Opus)

```powershell
.\<new folder>\film.ps1 -Shots all
```

Check every shot for the problems we have already had:

- [ ] Nobody is cut off at the frame edge
- [ ] Nothing covers a face
- [ ] Elbows hang down, hands do not sink into bodies
- [ ] People are large enough to read on a phone
- [ ] No big empty area at the top or bottom
- [ ] Not too dark, not burnt out

Then look at two or three full-size frames, because small drafts hide surface problems.

### Step 9. Render and check

```powershell
.\<new folder>\film.ps1 -Video -TimeoutSec 1500
```

Check the length, size and sound of the file. Then **you watch it once with sound**.

## 5. Expected time and cost

These are **estimates** for a 30-second film, based on our two films. The test in step 1 will show whether they are right.

| | Same town, a few new models | New town and new people |
|---|---|---|
| Time | about 25 to 35 min | about 40 to 60 min |
| DeepSeek | under $1 | about $1 to $3 |
| Opus | about $4 to $6 | about $6 to $9 |
| **Total** | **about $5 to $7** | **about $7 to $12** |

For comparison: the Claude film cost about $14 with story and sound already made, and the DeepSeek film about $8.26.

**The saving is not guaranteed.** If DeepSeek's models need many notes from Opus, the cost of Opus grows and Sonnet may be the better choice.

## 6. How to keep Opus cheap

1. Start a **new chat** for each film. Every Opus request reads the whole chat again.
2. Look at **one sheet** instead of many single pictures.
3. Let scripts handle errors and repeats.
4. Reuse `lib.js` instead of writing it again.
5. Collect all notes for a round and send them together.

## 7. Setup for a new film

1. Make a new folder next to `rosie-claude`. Copy in `sculta.ps1`, `sculta-spec.txt`, `film.ps1`, `film.js`, `lib.js`, `assets.md` and the models you want to reuse.
2. Copy `voices.py`, `mix.py` and `ask.ps1` from `nells-cloud`.
3. In `film.ps1`, change the `nells-cloud` paths for `timing.json` and `mix.wav`. In both `film.ps1` and `film.js`, change the name `rosies-cloud-claude.mp4`.
4. Change the system message in `ask.ps1`, and write the model script from section 2.
5. Keep the DeepSeek key only in `.env`. Never put it in a chat or a brief.

**Safety:** Sculta files are lower risk than Python, because they run inside a locked browser page that cannot reach your files. The music is still Python, so keep the check in `mix.py`.

**Privacy:** briefs, model code and preview pictures go to DeepSeek. Voices and rendering stay on this laptop.

## 8. Message to start with

> Read VIDEO-GUIDE-COMBINED.md. Make a new 30-second "In this town" film that way: you direct and animate in Three.js, DeepSeek writes the Sculta models and the music. Idea: `<your idea>`. First do the small test in step 1 and show me the pictures. Then show me the story and lines before you build anything else.
