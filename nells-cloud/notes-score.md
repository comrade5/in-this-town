# Fix score.py (file attached)

Reply with JSON only: {"edits":[{"old":"exact text that occurs exactly once in score.py","new":"replacement"}]}.
1. _shape_music raises every sample to a power (`np.sign(y) * absy ** p`). That bends the waveform and is audible as distortion. Replace it by clean gain: a slow loudness envelope (moving RMS over about 0.4 s computed with np.cumsum, smoothed again), gain = target / envelope limited to a range of about 0.6 to 1.8, then one constant factor to reach the target RMS, and scaling down if the peak is above the target.
2. The drought (10.1-13.5) measures 0.145 RMS, louder than most of the film; it should be the emptiest part: about 0.05. The final part (23.2-29.6) measures 0.198 and s7 (20.4-23.2) 0.168: lower to about 0.13 and 0.10, mainly the rain noise.
3. Use no np.convolve with long kernels anywhere.
