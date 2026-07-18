#!/usr/bin/env python3
"""Generate the low-volume score used under the live-demo cut."""

from __future__ import annotations

import sys
import wave
from pathlib import Path

import numpy as np

output = Path(sys.argv[1])
duration = float(sys.argv[2])
rate = 44_100
t = np.arange(int(duration * rate), dtype=np.float64) / rate

# Four-bar minor progression: intentionally simple, leaving room for live yap.
roots = (55.0, 65.41, 73.42, 49.0)
score = np.zeros_like(t)
bar = 4.0
for index, root in enumerate(roots * (int(duration / (bar * 4)) + 1)):
    start = index * bar
    if start >= duration:
        break
    mask = (t >= start) & (t < min(duration, start + bar))
    local = t[mask] - start
    fade = np.minimum(local / 0.3, 1) * np.minimum((bar - local) / 0.5, 1)
    chord = (
        np.sin(2 * np.pi * root * local)
        + 0.45 * np.sin(2 * np.pi * root * 1.5 * local)
        + 0.25 * np.sin(2 * np.pi * root * 2.0 * local)
    )
    score[mask] += 0.045 * fade * chord

# Mechanical clicks on beats, heavier at scene boundaries.
for beat in np.arange(0, duration, 1.0):
    start = int(beat * rate)
    n = min(int(0.08 * rate), len(score) - start)
    env = np.exp(-np.linspace(0, 8, n))
    score[start:start + n] += 0.025 * env * np.sin(2 * np.pi * 180 * np.arange(n) / rate)

for cut in (6, 12, 20, 29, 37, 47, 55, 59, 69, 78, 85):
    start = int(cut * rate)
    n = min(int(0.35 * rate), len(score) - start)
    noise = np.random.default_rng(cut).normal(0, 1, n)
    score[start:start + n] += 0.04 * np.exp(-np.linspace(0, 7, n)) * noise

score *= np.minimum(t / 1.5, 1)
score *= np.minimum((duration - t) / 3.0, 1)
pcm = (np.clip(score, -0.95, 0.95) * 32767).astype("<i2")

with wave.open(str(output), "wb") as target:
    target.setnchannels(1)
    target.setsampwidth(2)
    target.setframerate(rate)
    target.writeframes(pcm.tobytes())
