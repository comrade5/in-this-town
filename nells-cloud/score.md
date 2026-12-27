# Your job: score.py, an original soundtrack made only with mathematics

```
def render_score(sr, seconds) -> numpy float32 array, mono, length round(seconds * sr), values within -1..1
```
Imports allowed: numpy, math only. No files, no open/exec/eval/getattr, no np.load/np.save. Whole 30 seconds must render in under 20 seconds: build each note once as a vectorised array and add it to the buffer. Seeded noise (np.random.default_rng).

Film: "Rosie's Cloud", 29.6 s, a tender, dry-humoured narrated short. Everybody has a little white cloud, Rosie's always rains, nobody sits next to her; a drought kills every garden except hers; the town asks to borrow her; finally everybody sits next to her in the rain.

**Music:** original tune, no quotation. Small chamber: plucked strings or music box (Karplus-Strong or decaying partials), soft low plucks as bass, a warm clarinet-like lead used sparingly, soft pad. 92 BPM, D major, a memorable motif of 5-7 notes.
| Seconds | Shot | Music |
|---|---|---|
| 0.0-3.2 | sunny square, white clouds | motif, light and bouncy |
| 3.2-6.1 | Rosie under her raining cloud | same motif in B minor, slower, solo music box |
| 6.1-10.1 | bench, neighbours slide away | sparse, comic low plucks: one pluck at 8.4, one at 8.9 |
| 10.1-13.5 | drought | dry, almost empty: a long low note, one wilting downward glide |
| 13.5-17.0 | reveal of the lush garden | at 14.1 a warm bloom: chord opens, harp-like upward run |
| 17.0-20.4 | the town at her gate, a child asks | hold breath: a soft pad only |
| 20.4-23.2 | she is surprised, then smiles | motif returns, hesitant, clarinet |
| 23.2-29.6 | everyone on the bench in the rain | full motif, warm, all instruments; last chord at 27.6 rings out and ends in silence at 29.6 |

**Sound effects,** gentle but clearly audible:
- rain: soft filtered noise with individual droplet pings. 3.2-6.1 clear, 6.1-10.1 a little softer, 13.5-17.0 soft with drips, 20.4-23.2 soft, 23.2-29.6 full and cosy, fading out at the end. No rain at all in the other parts; fade 0.15 s at the borders.
- two birds chirping, 0.2-1.4. Hot dry wind and one cicada, 10.1-13.4. A tiny dry "poof" at 12.6.
- wooden bench slide (short scrape) at 8.4 and 8.9. Three soft knocks on a wooden gate at 17.3, 17.5, 17.7.
- a small sparkling rise at 22.0. Six soft flower "pops", rising in pitch, at 26.3, 26.5, 26.7, 26.9, 27.1, 27.3.

A narrator speaks at 0.6-2.7, 3.5-4.8, 6.6-8.2, 10.5-13.0, 14.2-15.1, 18.2-19.7 (a child) and 24.0-26.1: during those times keep notes sparse between 300 and 3000 Hz. No clicks: every sound needs an attack and a release. Music without effects about 0.11 RMS, loudest peak about 0.85, every sample finite.

Reply with a short plan and then the complete file in one ```python block.
