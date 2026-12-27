# In This Town

Short vertical films about a small blocky town, made with AI models and code. This repository holds the guides, the construction kits and the latest film with its source.

**Latest film:** [Rosie's Cloud](rosie-claude/rosies-cloud-claude.mp4) (30 seconds, 1080 × 1920, with sound)

![Both versions of Rosie's Cloud side by side](rosie-claude/deepseek-vs-claude.jpg)

## Guides

| Guide | What it explains |
|---|---|
| [VIDEO-GUIDE.md](VIDEO-GUIDE.md) | How the latest film was made with Claude, Sculta and Three.js |
| [VIDEO-GUIDE-DEEPSEEK.md](VIDEO-GUIDE-DEEPSEEK.md) | How the same story was made with DeepSeek and Blender |
| [VIDEO-GUIDE-COMBINED.md](VIDEO-GUIDE-COMBINED.md) | The plan for the next film: Opus, DeepSeek, Sculta and Three.js together (not tested yet) |

## Blueprints and standards

| File | What it sets |
|---|---|
| [BLUEPRINT.md](BLUEPRINT.md) | Body proportions of the town's people |
| [CONSTRUCTION.md](CONSTRUCTION.md) | How to build houses, trees and objects |
| [animation-standard.md](animation-standard.md) | How people move |
| [directing-standard.md](directing-standard.md) | Camera, posing, faces and light |

## Folders

| Folder | What is inside |
|---|---|
| [kits](kits/) | Sample character and town objects |
| [rosie-claude](rosie-claude/) | The latest film: video, models, animation and render scripts |
| [nells-cloud](nells-cloud/) | The DeepSeek version: briefs, notes and Blender code. Also the story, timing and sound used by both films |

## Render the film again

You need Windows with Microsoft Edge, a graphics card and internet access. Run this in PowerShell from the main folder:

```powershell
.\rosie-claude\film.ps1 -Shots s2
```

That makes a quick draft of one shot. The whole film replaces the MP4 in `rosie-claude`:

```powershell
.\rosie-claude\film.ps1 -Video -TimeoutSec 1500
```

## Not included

| Missing | Needed for | Where to get it |
|---|---|---|
| Sculta | Building or changing models | npm package `sculta-3d`, version 0.5.1, unpacked to `sculta\package` |
| Blender 5.2.6 | The DeepSeek version and the film check | blender.org, unpacked to `blender\blender-5.2.6-windows-x64` |
| The `voice` folder | Making new voice lines | Kept private, because it holds voice recordings |
| DeepSeek key | Requests to DeepSeek | Copy `.env.example` to `.env` and add your own key. Never commit `.env` |
