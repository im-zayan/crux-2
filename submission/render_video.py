#!/usr/bin/env python3
"""Render the 90-second Crux fossil-first trailer as deterministic frames."""

from __future__ import annotations

import math
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 1920, 1080
FPS = 20
DURATION = 90

INK = (232, 236, 226)
MUTED = (137, 146, 136)
FAINT = (61, 70, 62)
LIME = (190, 255, 50)
GREEN = (77, 238, 153)
RED = (255, 91, 87)
AMBER = (255, 192, 63)
PAPER = (18, 22, 18)
BLACK = (7, 9, 8)

ROOT = Path(__file__).resolve().parent
FRAME_DIR = ROOT / ".render-frames"
SILENT_VIDEO = ROOT / ".render-silent.mp4"
MIXED_AUDIO = ROOT / ".render-audio.wav"
OUTPUT = ROOT / "crux-fossil-first-90s.mp4"

FONT_SANS = "/System/Library/Fonts/SFNS.ttf"
FONT_MONO = "/System/Library/Fonts/SFNSMono.ttf"
FONT_SERIF = "/System/Library/Fonts/NewYork.ttf"

_fonts: dict[tuple[str, int], ImageFont.FreeTypeFont] = {}


def font(size: int, family: str = "sans") -> ImageFont.FreeTypeFont:
    path = {"sans": FONT_SANS, "mono": FONT_MONO, "serif": FONT_SERIF}[family]
    key = (path, size)
    if key not in _fonts:
        _fonts[key] = ImageFont.truetype(path, size)
    return _fonts[key]


def clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


def ease(value: float) -> float:
    value = clamp(value)
    return value * value * (3 - 2 * value)


def phase(t: float, start: float, duration: float = 0.7) -> float:
    return ease((t - start) / duration)


def fade_window(t: float, start: float, end: float, edge: float = 0.5) -> float:
    return min(phase(t, start, edge), phase(end - t, 0, edge))


def alpha(color: tuple[int, int, int], amount: float) -> tuple[int, int, int, int]:
    return (*color, int(255 * clamp(amount)))


def text_width(draw: ImageDraw.ImageDraw, value: str, fnt: ImageFont.FreeTypeFont) -> int:
    box = draw.textbbox((0, 0), value, font=fnt)
    return box[2] - box[0]


def centered(draw: ImageDraw.ImageDraw, value: str, y: int, fnt, fill=INK) -> None:
    draw.text(((W - text_width(draw, value, fnt)) / 2, y), value, font=fnt, fill=fill)


def label(draw: ImageDraw.ImageDraw, value: str, x: int, y: int, color=LIME) -> None:
    draw.line((x, y + 10, x + 28, y + 10), fill=color, width=3)
    draw.text((x + 42, y), value.upper(), font=font(19, "mono"), fill=color)


def base_frame(t: float, accent=LIME) -> Image.Image:
    # A restrained radial glow and grid make flat typography feel staged.
    y, x = np.ogrid[:H, :W]
    cx, cy = W * 0.73, H * 0.28
    dist = np.sqrt(((x - cx) / W) ** 2 + ((y - cy) / H) ** 2)
    glow = np.clip(1 - dist * 2.4, 0, 1)[..., None]
    base = np.zeros((H, W, 3), dtype=np.float32)
    base[:] = BLACK
    base += glow * np.array(accent, dtype=np.float32) * 0.035
    img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    d = ImageDraw.Draw(img)
    for gx in range(80, W, 80):
        d.line((gx, 0, gx, H), fill=(255, 255, 255, 5), width=1)
    for gy in range(60, H, 60):
        d.line((0, gy, W, gy), fill=(255, 255, 255, 4), width=1)
    # Progress is the quiet visual clock.
    d.rectangle((0, 0, int(W * t / DURATION), 5), fill=accent)
    return img


def panel(draw: ImageDraw.ImageDraw, box, stroke=FAINT, fill=(12, 15, 13, 235), width=2):
    draw.rounded_rectangle(box, radius=18, fill=fill, outline=stroke, width=width)


def terminal(draw: ImageDraw.ImageDraw, box, title: str, accent, command: str, amount: float):
    panel(draw, box, stroke=accent)
    x1, y1, x2, _ = box
    draw.rectangle((x1, y1, x2, y1 + 50), fill=(20, 24, 21, 255))
    for i, c in enumerate((RED, AMBER, GREEN)):
        draw.ellipse((x1 + 20 + i * 24, y1 + 18, x1 + 32 + i * 24, y1 + 30), fill=c)
    draw.text((x1 + 110, y1 + 14), title, font=font(18, "mono"), fill=MUTED)
    visible = command[: int(len(command) * clamp(amount))]
    draw.text((x1 + 34, y1 + 92), "$", font=font(24, "mono"), fill=accent)
    draw.text((x1 + 72, y1 + 92), visible, font=font(24, "mono"), fill=INK)
    if amount < 1:
        cursor_x = x1 + 72 + text_width(draw, visible, font(24, "mono"))
        draw.rectangle((cursor_x + 4, y1 + 94, cursor_x + 16, y1 + 124), fill=accent)


def scene_title(t: float) -> Image.Image:
    img = base_frame(t, AMBER)
    d = ImageDraw.Draw(img)
    a = fade_window(t, 0, 7)
    label(d, "the receipt", 180, 150, AMBER)
    d.text((180, 240), "In this run, native", font=font(88), fill=alpha(INK, a))
    d.text((180, 340), "confidently documented", font=font(88), fill=alpha(INK, a))
    d.text((180, 440), "a fossil.", font=font(116, "serif"), fill=alpha(AMBER, a))
    if t > 3.4:
        d.text((185, 625), "NOT A SCORE. A CHECK AGAINST THE PINNED CHECKOUT.",
               font=font(23, "mono"), fill=alpha(MUTED, phase(t, 3.4)))
    # A fossilized file label drifts down like a specimen tag.
    y = int(760 + 18 * math.sin(t * 1.4))
    panel(d, (180, y, 1730, y + 105), stroke=AMBER)
    d.text((220, y + 30), "orderProcessXPDL.xml", font=font(29, "mono"), fill=AMBER)
    d.text((1130, y + 34), "0 LIVE REFERENCES", font=font(22, "mono"), fill=RED)
    return img


def scene_fossil(t: float) -> Image.Image:
    local = t - 7
    img = base_frame(t, RED)
    d = ImageDraw.Draw(img)
    label(d, "native trajectory", 130, 90, RED)
    terminal(d, (130, 150, 1790, 420), "native · bash",
             RED, 'rg "cancelOrder|ORDER_CANCELLED|XPDL" applications/', phase(local, 0, 2.2))
    if local > 2:
        panel(d, (240, 500, 1680, 865), stroke=(94, 72, 59))
        d.text((300, 550), "FULL CANCELLATION WORKFLOW", font=font(25, "mono"), fill=MUTED)
        d.text((300, 625), "orderProcessXPDL.xml", font=font(58, "mono"), fill=INK)
        d.text((300, 720), "status → reservations → payments → notifications",
               font=font(29, "mono"), fill=MUTED)
        stamp = phase(local, 6.0, 0.18)
        if stamp:
            overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
            od = ImageDraw.Draw(overlay)
            od.rounded_rectangle((1110, 545, 1580, 790), radius=28,
                                 outline=alpha(RED, stamp), width=12)
            od.text((1160, 615), "FOSSIL", font=font(72), fill=alpha(RED, stamp))
            od.text((1188, 710), "NO ENGINE LOADS IT", font=font(18, "mono"), fill=alpha(RED, stamp))
            overlay = overlay.rotate(-8, center=(1345, 668))
            img = Image.alpha_composite(img, overlay)
            d = ImageDraw.Draw(img)
    if local > 8.5:
        d.text((W / 2 - 420, 930), "confident. coherent. dead.",
               font=font(39, "serif"), fill=alpha(RED, phase(local, 8.5)))
    return img


def scene_same_grep(t: float) -> Image.Image:
    local = t - 18
    img = base_frame(t, LIME)
    d = ImageDraw.Draw(img)
    centered(d, "Same question. Same model. Same grep.", 82, font(48), INK)
    command = 'rg "cancelOrder|cancel.*order|ORDER_CANCELLED" applications/'
    terminal(d, (90, 210, 930, 570), "native · bash", RED, command, phase(local, 1, 3))
    terminal(d, (990, 210, 1830, 570), "crux · bash", LIME, command, phase(local, 1, 3))
    if local > 4.4:
        draw_a = phase(local, 4.4)
        d.text((145, 655), "searches what was asked", font=font(26, "mono"), fill=alpha(MUTED, draw_a))
        d.text((1045, 655), "searches what was meant", font=font(26, "mono"), fill=alpha(LIME, draw_a))
        # The intervention sneaks under the tool boundary.
        y = int(730 - 45 * phase(local, 5.1))
        panel(d, (1000, y, 1820, y + 185), stroke=LIME, fill=(25, 37, 20, 245))
        d.text((1040, y + 30), "[ context arrived quietly ]", font=font(22, "mono"), fill=LIME)
        d.text((1040, y + 82), "5 revision-pinned semantic leads", font=font(31), fill=INK)
        d.text((1040, y + 132), "original grep still runs", font=font(21, "mono"), fill=MUTED)
    return img


def scene_injection(t: float) -> Image.Image:
    local = t - 30
    img = base_frame(t, LIME)
    d = ImageDraw.Draw(img)
    label(d, "the invisible intervention", 130, 90)
    d.text((130, 155), "The grep became a tiny statement of intent.", font=font(54), fill=INK)
    panel(d, (130, 265, 1790, 410), stroke=LIME)
    d.text((175, 310), "cancelOrder | ORDER_CANCELLED | reservation | release",
           font=font(32, "mono"), fill=LIME)
    cards = [
        ("#1", "OrderChangeHelper.java:L118", "full cancellation helper", LIME),
        ("#2", "OrderServices.java:L2263", "partial item cancellation", GREEN),
        ("#3", "InventoryReserveServices.xml:L645", "reservation release", AMBER),
    ]
    for i, (rank, path, desc, color) in enumerate(cards):
        p = phase(local, 2.0 + i * 0.65, 0.75)
        x = int(130 + (1 - p) * 1250)
        y = 470 + i * 145
        panel(d, (x, y, x + 1660, y + 115), stroke=color)
        d.text((x + 28, y + 34), rank, font=font(23, "mono"), fill=color)
        d.text((x + 105, y + 26), path, font=font(31, "mono"), fill=INK)
        d.text((x + 105, y + 68), desc, font=font(22), fill=MUTED)
    if local > 8.5:
        d.text((130, 965), "THE MODEL DID NOT ASK FOR ANY OF THIS.",
               font=font(25, "mono"), fill=alpha(LIME, phase(local, 8.5)))
    return img


def node(draw, x, y, title, subtitle, color, amount=1.0):
    radius = int(14 + 6 * amount)
    draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=alpha(color, amount))
    draw.text((x + 35, y - 30), title, font=font(28, "mono"), fill=alpha(INK, amount))
    draw.text((x + 35, y + 10), subtitle, font=font(20), fill=alpha(MUTED, amount))


def scene_live_path(t: float) -> Image.Image:
    local = t - 45
    img = base_frame(t, GREEN)
    d = ImageDraw.Draw(img)
    label(d, "lead #1 was executable", 120, 90, GREEN)
    d.text((120, 160), "OrderChangeHelper.cancelOrder", font=font(64, "mono"), fill=INK)
    d.text((120, 245), "line 118", font=font(30, "mono"), fill=GREEN)
    start_x, start_y = 280, 435
    p0 = phase(local, 1)
    node(d, start_x, start_y, "CheckOutHelper", "calls the live helper", GREEN, p0)
    d.line((520, start_y, 810, start_y), fill=alpha(GREEN, p0), width=5)
    d.polygon(((810, start_y), (785, start_y - 14), (785, start_y + 14)), fill=alpha(GREEN, p0))
    node(d, 830, start_y, "cancelOrder", "the live entry point", LIME, phase(local, 2))
    branches = [
        (660, "status", "order + items", RED),
        (790, "reservations", "inventory release", AMBER),
        (920, "payments", "authorization release", GREEN),
    ]
    for i, (y, title, subtitle, color) in enumerate(branches):
        p = phase(local, 3.2 + i * 0.75)
        d.line((1030, start_y + 24, 1030, y), fill=alpha(color, p), width=4)
        d.line((1030, y, 1290, y), fill=alpha(color, p), width=4)
        node(d, 1310, y, title, subtitle, color, p)
    if local > 8.4:
        panel(d, (120, 900, 1790, 1000), stroke=GREEN)
        d.text((165, 932), "checked-out behavior, not canonical folklore",
               font=font(29, "mono"), fill=alpha(GREEN, phase(local, 8.4)))
    return img


def scene_joke(t: float) -> Image.Image:
    local = t - 58
    img = base_frame(t, AMBER)
    d = ImageDraw.Draw(img)
    label(d, "the funniest part", 170, 125, AMBER)
    bubble_y = int(250 - 25 * phase(local, 0.5))
    panel(d, (170, bubble_y, 1750, bubble_y + 380), stroke=AMBER, fill=(25, 24, 18, 248), width=3)
    d.text((240, bubble_y + 55), '“yeah idk', font=font(72, "serif"), fill=INK)
    d.text((240, bubble_y + 145), 'i just reached for Bash...”', font=font(72, "serif"), fill=INK)
    d.text((240, bubble_y + 275), "— the agent, after being helped underneath Bash",
           font=font(23, "mono"), fill=AMBER)
    if local > 5:
        centered(d, "It did not notice the retrieval system.", 750, font(47), MUTED)
        centered(d, "It noticed a better next thought.", 835, font(59), LIME)
    # Tiny shrugging cursor.
    d.text((1620, 905), "¯\\_(ツ)_/¯", font=font(26, "mono"), fill=AMBER)
    return img


def receipt(draw, x, y, w, title, body, footer, color, amount):
    panel(draw, (x, y, x + w, y + 340), stroke=color)
    draw.text((x + 32, y + 30), title, font=font(21, "mono"), fill=alpha(color, amount))
    lines = body.split("\n")
    for i, line in enumerate(lines):
        draw.text((x + 32, y + 92 + i * 57), line, font=font(31), fill=alpha(INK, amount))
    draw.line((x + 32, y + 270, x + w - 32, y + 270), fill=alpha(FAINT, amount), width=2)
    draw.text((x + 32, y + 292), footer, font=font(17, "mono"), fill=alpha(color, amount))


def scene_receipts(t: float) -> Image.Image:
    local = t - 68
    img = base_frame(t, LIME)
    d = ImageDraw.Draw(img)
    label(d, "receipts beat vibes", 115, 80, LIME)
    d.text((115, 145), "No model judge required.", font=font(64), fill=INK)
    d.text((115, 225), "You can check these in thirty seconds.", font=font(34), fill=MUTED)
    a = phase(local, 1.2)
    receipt(d, 115, 360, 535, "01 · FOSSIL",
            "native anchors\non XPDL", "zero references outside itself", RED, a)
    receipt(d, 690, 360, 535, "02 · DEAD END",
            "no workflow\nengine registered", "serviceengine.xml:L47–61", AMBER, phase(local, 2))
    receipt(d, 1265, 360, 535, "03 · LIVE PATH",
            "injected lead\nis executable", "OrderChangeHelper.java:L116–136", LIME, phase(local, 2.8))
    if local > 7:
        centered(d, "IN THIS RUN: BETTER PATH SELECTION. NOT MAGIC.", 860,
                 font(28, "mono"), alpha(LIME, phase(local, 7)))
    return img


def scene_interface(t: float) -> Image.Image:
    local = t - 79
    img = base_frame(t, LIME)
    d = ImageDraw.Draw(img)
    label(d, "what changed", 170, 120, LIME)
    d.text((170, 255), "THE GREP", font=font(126), fill=INK)
    d.text((170, 395), "BECAME THE", font=font(126), fill=INK)
    d.text((170, 535), "INTERFACE.", font=font(150, "serif"), fill=LIME)
    if local > 3:
        panel(d, (1160, 240, 1740, 730), stroke=LIME)
        d.text((1220, 300), "agent chooses", font=font(21, "mono"), fill=MUTED)
        d.text((1220, 350), "grep", font=font(54, "mono"), fill=INK)
        d.text((1220, 460), "crux infers", font=font(21, "mono"), fill=MUTED)
        d.text((1220, 510), "intent", font=font(54, "mono"), fill=LIME)
        d.text((1220, 620), "context arrives", font=font(21, "mono"), fill=MUTED)
        d.text((1220, 660), "silently", font=font(40, "mono"), fill=INK)
    return img


def scene_final(t: float) -> Image.Image:
    local = t - 86
    img = base_frame(t, LIME)
    d = ImageDraw.Draw(img)
    centered(d, "CRUX", 260, font(170, "serif"), LIME)
    centered(d, "better path selection. not magic.", 485, font(48), INK)
    centered(d, "ONE BORED HUMAN · TOO MANY CODEX TASKS · ONE AFTERNOON",
             655, font(22, "mono"), MUTED)
    if local > 1.3:
        centered(d, "BUILD WEEK 2026", 780, font(25, "mono"), alpha(LIME, phase(local, 1.3)))
    return img


def render_frame(t: float) -> Image.Image:
    if t < 7:
        img = scene_title(t)
    elif t < 18:
        img = scene_fossil(t)
    elif t < 30:
        img = scene_same_grep(t)
    elif t < 45:
        img = scene_injection(t)
    elif t < 58:
        img = scene_live_path(t)
    elif t < 68:
        img = scene_joke(t)
    elif t < 79:
        img = scene_receipts(t)
    elif t < 86:
        img = scene_interface(t)
    else:
        img = scene_final(t)

    d = ImageDraw.Draw(img)
    d.text((W - 245, H - 44), f"{t:05.1f} / 90", font=font(17, "mono"), fill=(85, 95, 86))
    return img.convert("RGB")


def render_frames() -> None:
    shutil.rmtree(FRAME_DIR, ignore_errors=True)
    FRAME_DIR.mkdir(parents=True)
    total = FPS * DURATION
    for index in range(total):
        if index % FPS == 0:
            print(f"render {index // FPS:02d}s / {DURATION}s", flush=True)
        render_frame(index / FPS).save(
            FRAME_DIR / f"frame_{index:05d}.jpg",
            quality=88,
            subsampling=1,
            optimize=False,
        )


def synthesize_audio() -> None:
    voice_aiff = Path("/tmp/crux-voice.aiff")
    voice_wav = Path("/tmp/crux-voice.wav")
    if not voice_aiff.exists():
        subprocess.run([
            "say", "-v", "Daniel", "-r", "145", "-o", str(voice_aiff),
            "-f", str(ROOT / "voiceover.txt"),
        ], check=True)
    subprocess.run([
        "afconvert", str(voice_aiff), str(voice_wav),
        "-f", "WAVE", "-d", "LEI16@22050", "-c", "1",
    ], check=True)
    # Mix a tiny procedural pulse bed and scene-change impacts under narration.
    mixer = ROOT / "synth_audio.py"
    subprocess.run([sys.executable, str(mixer), str(voice_wav), str(MIXED_AUDIO)], check=True)


def encode() -> None:
    subprocess.run([
        "xcrun", "swift", str(ROOT / "encode_frames.swift"),
        str(FRAME_DIR), str(FPS), str(SILENT_VIDEO),
    ], check=True)
    subprocess.run([
        "xcrun", "swift", str(ROOT / "merge-av.swift"),
        str(SILENT_VIDEO), str(MIXED_AUDIO), str(OUTPUT),
    ], check=True)


def main() -> None:
    render_frames()
    synthesize_audio()
    encode()
    shutil.rmtree(FRAME_DIR, ignore_errors=True)
    SILENT_VIDEO.unlink(missing_ok=True)
    MIXED_AUDIO.unlink(missing_ok=True)
    print(f"done: {OUTPUT}")


if __name__ == "__main__":
    main()
