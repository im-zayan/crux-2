#!/usr/bin/env python3
"""Mix a quiet procedural score and interface SFX under the narration."""

from __future__ import annotations

import sys
import wave
from pathlib import Path

import numpy as np

voice_path, output_path = map(Path, sys.argv[1:3])
with wave.open(str(voice_path), "rb") as source:
    rate = source.getframerate()
    voice = np.frombuffer(source.readframes(source.getnframes()), dtype="<i2").astype(np.float32) / 32768

duration = 90
length = duration * rate
voice = np.pad(voice, (0, max(0, length - len(voice))))[:length]
t = np.arange(length) / rate

# Soft mechanical pulse: it should be felt, not compete with narration.
bed = 0.018 * np.sin(2 * np.pi * 55 * t) * (0.55 + 0.45 * np.sin(2 * np.pi * 0.5 * t))
bed += 0.008 * np.sin(2 * np.pi * 82.5 * t)

for beat in np.arange(0, duration, 2.0):
    start = int(beat * rate)
    n = min(int(0.16 * rate), length - start)
    if n <= 0:
        continue
    env = np.exp(-np.linspace(0, 7, n))
    bed[start:start + n] += 0.045 * env * np.sin(2 * np.pi * 105 * np.arange(n) / rate)

for cut in (7, 18, 30, 45, 58, 68, 79, 86):
    start = int(cut * rate)
    n = min(int(0.42 * rate), length - start)
    env = np.exp(-np.linspace(0, 6, n))
    noise = np.random.default_rng(int(cut)).normal(0, 1, n)
    bed[start:start + n] += 0.035 * env * noise

# Duck the bed whenever narration is active.
window = max(1, int(rate * 0.08))
activity = np.convolve(np.abs(voice), np.ones(window) / window, mode="same")
duck = np.clip(1 - activity * 18, 0.22, 1)
mix = np.clip(voice * 0.96 + bed * duck, -0.98, 0.98)

with wave.open(str(output_path), "wb") as target:
    target.setnchannels(1)
    target.setsampwidth(2)
    target.setframerate(rate)
    target.writeframes((mix * 32767).astype("<i2").tobytes())
