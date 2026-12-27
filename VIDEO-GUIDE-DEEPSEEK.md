# How the DeepSeek version of "Rosie's Cloud" was made, end to end

This guide explains how the DeepSeek and Blender version of the 30-second film was made. The video file itself (`rosies-cloud.mp4`) is not in this repository; the [comparison picture](rosie-claude/deepseek-vs-claude.jpg) shows it. It covers what each tool did, which guides were used, every step in order, and how to make a new film the same way.

The guide for the Claude version is [VIDEO-GUIDE.md](VIDEO-GUIDE.md).

**Result:** 29.57 seconds, 8 shots, 1080 × 1920, 30 frames per second, with sound.

## 1. The short version

```
Claude: story + lines  ->  voices  ->  shot timing
                                          |
guides + Blender facts  ->  Claude's briefs  ->  DeepSeek writes Blender code
                                          |
                    4 shared files: base, people, place, weather  (+ music)
                                          |
                    test pictures  ->  Claude's notes  ->  DeepSeek fixes
                                          |
                    8 shot files  ->  drafts  ->  notes  ->  fixes
                                          |
                    Blender renders 887 frames  ->  MP4  ->  checks
```

- **DeepSeek wrote the film:** all the 3D objects, animation, camera, light and music, as Python code.
- **Claude directed it:** story, briefs, looking at the pictures and writing correction notes. Claude also wrote the scripts that connect everything.
- **Blender did all the 3D work.** There was no Sculta and no Three.js in this version.

## 2. What each thing was used for

### Tools

| Tool | Used for |
|---|---|
| **DeepSeek-V4.1-Flash-1214** (through its API) | Writing all film code and the music code, then fixing it |
| **Claude Opus 5.6** | Director: story, briefs, checking pictures, correction notes, helper scripts |
| **Blender 5.2.6, Eevee renderer** | Building the objects from code, lighting and rendering every frame, and joining the MP4 |
| **Ming-3.0-tts-0.5B** | The voices, made on this laptop. The narrator is based on your recording |
| **Whisper** (faster-whisper small) | Checks that each voice take says the right words |
| **Python 3.10** | Mixes voices and music, and makes the review sheets |

### Exact model names

| Short name in this guide | Full name | Name to use in code or downloads |
|---|---|---|
| DeepSeek | **DeepSeek-V4.1-Flash-1214** | `deepseek-flash` in the DeepSeek API |
| Claude Opus | **Claude Opus 5.6** | `claude-opus-5-6` |
| Ming (voices) | **Ming-3.0-tts-0.5B** by inclusionAI | `inclusionAI/Ming-3.0-tts-0.5B` on Hugging Face |
| Whisper (checks the words) | **faster-whisper small** by Systran | `Systran/faster-whisper-small` on Hugging Face |

The scripts ask for `deepseek-flash`. When we made these films in December 2026, DeepSeek's website listed that name as DeepSeek-V4.1-Flash-1214. It may point to a newer model later, so check their website before a new film.

### Kits and guides

| File | What it gave | Who received it |
|---|---|---|
| [directing-standard.md](directing-standard.md) | Camera maths, staging, hands, faces and light | DeepSeek, for the base file, the people and all eight shots |
| [BLUEPRINT.md](BLUEPRINT.md) | Body proportions | DeepSeek, for the people |
| [animation-standard.md](animation-standard.md) | Movement rules | Claude only, before writing the briefs |
| [CONSTRUCTION.md](CONSTRUCTION.md) | Building houses and objects | Not sent in this version |
| The two [kits](kits/) | Sample models | Not sent in this version |

So DeepSeek worked from **written rules**, not from sample models. In the Claude version, the agents also had the sample kits to look at. That is one more difference to remember when you compare the two films.

## 3. The steps

### Step 1. Story and lines

The story and lines are in [film.json](nells-cloud/film.json). Each shot has one clear idea and at most one short line.

| Shot | Seconds | What happens | Line |
|---|---|---|---|
| s1 | 3.2 | Neighbours stroll in the square, each under a white cloud | In this town, everyone has their own little cloud. |
| s2 | 2.9 | Rosie stands in her own rain | Rosie's never stopped raining. |
| s3 | 3.9 | The neighbours slide away from her on the bench | Nobody sat next to Rosie. |
| s4 | 3.4 | Drought: the plants wilt | Then came the summer without rain. Every garden died. |
| s5 | 3.5 | From one flower to Rosie's green garden | Except one. |
| s6 | 3.5 | The town stands at her gate | Um, can we borrow you? |
| s7 | 2.8 | Close-up: surprise, then a smile | (none) |
| s8 | 6.3 | Everyone sits in her rain, flowers open | In this town, everybody sits next to Rosie. |

The heroine was first called Nell. That is why the folder is `nells-cloud` and the code still says `nell`.

### Step 2. Voices and timing

[voices.py](nells-cloud/voices.py) makes four takes of each line and keeps the best one. It writes [timing.json](nells-cloud/timing.json), which sets the length of every shot, the time of each line and the mouth movement.

### Step 3. Ask Blender for its real setting names

AI models often mix up old and new Blender versions. So [probe.py](nells-cloud/probe.py) first printed the names that really exist in version 5.2.6. The important ones went into the brief, along with old names that must not be used. This small step prevents many crashes.

### Step 4. Write the briefs

| File | What it says |
|---|---|
| [common.md](nells-cloud/common.md) | Rules for everyone: look, sizes, directions, safety rules, real Blender names |
| [base.md](nells-cloud/base.md) | Basic shapes, materials, camera helpers and the four light moods |
| [people.md](nells-cloud/people.md) | The six characters and the commands to pose them |
| [place.md](nells-cloud/place.md) | The town square, the bench, and Rosie's cottage and garden |
| [weather.md](nells-cloud/weather.md) | Clouds, rain, puddles, flower pots |
| [score.md](nells-cloud/score.md) | Music and sound effects, with exact seconds |
| [scene-common.md](nells-cloud/scene-common.md) | Rules for every shot |
| [brief-s1.md](nells-cloud/brief-s1.md) to [brief-s8.md](nells-cloud/brief-s8.md) | What happens in each shot |

The rules that mattered most:

1. **Fixed command names.** All workers write at the same time, so each file must know what the others will be called.
2. **Time decides everything.** Each shot has one `update(t)` function that sets the whole picture for time `t`. Any frame can then be rendered alone.
3. **One camera move per shot,** with no cuts inside it.
4. **Nothing may cover a face** or an important object.
5. **Closed mouths while the narrator speaks.**

### Step 5. DeepSeek writes the shared files and the music

[assets.ps1](nells-cloud/assets.ps1) sends four jobs at the same time through [ask.ps1](nells-cloud/ask.ps1), which makes one DeepSeek call. The music was a fifth job. The slowest answer took about 5.5 minutes.

**Safety:** DeepSeek's code runs on your computer, so it is checked first. [run.py](nells-cloud/run.py) blocks code that tries to open files, use the internet or control the system. [mix.py](nells-cloud/mix.py) does the same for the music code. This lowers the risk; it is not a perfect wall.

### Step 6. Look at test pictures and correct the shared files

[review.ps1](nells-cloud/review.ps1) renders the people, the places and the weather by themselves. Claude looked at them and sent back notes. All five files needed corrections:

- **Town:** copied parts lost their colours.
- **Rain:** looked like thick falling sticks, so it was made thinner and more even.
- **Clouds:** visible creases, so the balls were joined into one smooth shape.
- **Music:** distorted, and too loud in the drought.
- **Light:** too dark.

Do this **before** making shots. A mistake in a shared file appears in all eight.

### Step 7. DeepSeek writes the eight shots

[scenes.ps1](nells-cloud/scenes.ps1) does this in one go:

1. Sends all eight shots to DeepSeek at the same time. Each one gets the rules, its brief, the directing guide and the four finished shared files.
2. Renders 12 small pictures of each shot.
3. If Blender crashes, sends the error back to DeepSeek, up to three times.

The slowest shot took 9 minutes to write.

### Step 8. Look, write notes, fix

For each problem, Claude wrote a short file such as [notes-s8.md](nells-cloud/notes-s8.md). [revise.ps1](nells-cloud/revise.ps1) sent it to DeepSeek with the old code and the draft picture. There are two ways to ask:

- **Small fix:** DeepSeek returns only the lines to change. This keeps the rest safe and returns faster in most cases.
- **Big fix:** DeepSeek rewrites the whole file.

| Problem seen | Note that fixed it |
|---|---|
| Shot 1: people and clouds covering each other | Four clearly separate places, in two depths |
| Shot 3: elbows sticking up like wings | Upper arms hang down, elbows lower than shoulders |
| Shot 4: flowers covering mouths | Hold the pots 0.16 lower |
| Shot 5: water drops looked like white balls | Smaller, glassier and half as many |
| Shot 6: picture far too bright | Remove the shot's old light settings |
| Shot 8: people tiny, flowers covering mouths | Move two people behind the bench, put the pots on the ground |

Good notes say **what is wrong, where, and give a number**. "Hold both pots 0.16 lower" works better than "fix the flowers".

**In total:** 40 DeepSeek requests, 13 for first versions and 27 for fixes. Two of the fixes were for crashes, after a changed lamp no longer matched shots 6 and 7.

### Step 9. Render and join

One shot at full quality:

```powershell
& .\blender\blender-5.2.6-windows-x64\blender.exe -b --factory-startup --offline-mode -P .\nells-cloud\run.py -- full s1
```

It saves one picture per frame and skips frames that already exist, so an interrupted render can continue. Delete a shot's old pictures in `nells-cloud\frames` before rendering a changed version. Two shots were rendered at a time, and all 887 frames took about 21 minutes.

Mix the sound:

```powershell
& .\voice\env\Scripts\python.exe .\nells-cloud\mix.py
```

Join everything into the MP4 (19 seconds). This replaces the existing `rosies-cloud.mp4`:

```powershell
& .\blender\blender-5.2.6-windows-x64\blender.exe -b --factory-startup --offline-mode -P .\nells-cloud\movie.py
```

### Step 10. Check

[movie_check.py](nells-cloud/movie_check.py) reads the film back and checks length, size, frame rate and sound level, and saves 24 pictures from it. Always watch the film once with sound too.

## 4. Time and cost

| Part | Clock time |
|---|---|
| Install Blender, story, voices, briefs | about 6 min (the voices finished while DeepSeek had started) |
| Shared files and music: first version and corrections | about 15 min |
| Eight shots: first version | about 10 min |
| Fix rounds | about 25 min |
| Rendering and joining (began during the last fixes) | about 21 min |
| **Total, start to finish** | **71 min** |

| | DeepSeek film (this guide) | Claude film |
|---|---|---|
| Total time | 71 min | 18 min, with story and sound already made |
| Final render | about 21 min | 2.5 min |
| All tokens | 16.0M | 27.4M |
| Cost at API prices | about $8.26 | about $14 |

The $8.26 is $1.69 for DeepSeek and about $6.57 for Claude directing. So **most of the cost was the directing, not DeepSeek**.

## 5. Make a new film the same way

1. **Make a new folder** next to `nells-cloud`. Copy in `ask.ps1`, `assets.ps1`, `review.ps1`, `scenes.ps1`, `revise.ps1`, `run.py`, `preview.py`, `sheet.py`, `voices.py`, `mix.py`, `movie.py`, `common.md` and `scene-common.md`.
2. **Do not copy** the old `notes-*.md` or `s1.py` to `s8.py`. The scripts would treat them as work to fix or already done.
3. **Write a new `film.json`** and run `voices.py`.
4. **Update the text** in `common.md` and `scene-common.md` for the new story.
5. **Reuse what fits.** `base.py` and `weather.py` can go into the new folder, and so can `people.py` or `place.py` if you want the same town. `assets.ps1` skips files that already exist, which saves time and money.
6. **Write briefs** only for new things, one per shot, and one for the music.
7. **Run in this order:** shared files, review, fixes, shots, fixes, full render, sound, movie.
8. **Change the name** `rosies-cloud.mp4` inside `movie.py`. If you have new characters, change their names in `preview.py` too.

Your DeepSeek key stays in the `.env` file. Never paste it into a chat or a brief. **Running `assets.ps1`, `scenes.ps1` or `revise.ps1` can send paid requests to DeepSeek.** To redraw drafts only, use `scenes.ps1 -DraftOnly`; that sends nothing unless a shot crashes and needs a repair.

You can start with a message like this:

> Read VIDEO-GUIDE-DEEPSEEK.md and make a new 30-second "In this town" film the same way: you direct, DeepSeek writes the Blender code. Idea: `<your idea>`. Show me the story and lines first. Reuse base.py, weather.py and the town where they fit.

## 6. What to do better next time

- **Send DeepSeek the sample kits as well.** It had only written rules here, and the objects came out simpler than in the Claude version.
- **Put people closer to the camera.** They are small in shots 1, 3 and 8.
- **Use stronger light and colour.** The picture is a little flat and dull.
- **Improve Rosie's hair.** It looks like a helmet in the close-up.
- **Change shared files early.** The late lamp change broke two finished shots.
- **Keep Claude's part short.** Fewer, clearer notes save the most money.

## 7. Before you publish

- **The voice** is based on a recording. Keep using only voices you own or have permission for.
- **What goes online:** the briefs, code and draft pictures are sent to DeepSeek. The voices and rendering stay on this laptop.
