# Submission video

`crux-fossil-first-90s.mp4` is a deterministic 90-second render, not a screen
recording. It adapts the authored-frame approach from the original Crux trailer
to this repository's pinned fossil-vs-live-path receipts.

On macOS with Python, Pillow, and NumPy installed:

```bash
python3 submission/render_video.py
```

The renderer generates frames, synthesizes a quiet procedural score under the
checked-in voiceover, encodes H.264 with AVFoundation, and merges the tracks.
