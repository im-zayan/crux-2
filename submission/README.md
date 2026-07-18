# Submission video

`crux-fossil-first-90s.mp4` is a deterministic 90-second live-demo cut, not a
screen recording. `make_video_opus.py` is a direct edit of the original
Opus-authored Crux trailer: same confession-shaped scene language, new pinned
fossil-vs-live-path receipts.

On macOS with Python, Pillow, and NumPy installed:

```bash
python3 submission/make_video_opus.py
```

The renderer generates frames, synthesizes a quiet score that leaves room for
live narration, encodes H.264 with AVFoundation, and merges the tracks.
