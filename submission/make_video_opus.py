#!/usr/bin/env python3
"""Crux Build Week cut, adapted from the original Opus-authored trailer."""

import os
import random
import shutil
import subprocess
import sys
import tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 1920, 1080
FPS = 24

# ── color system ──
# WHITE:     primary narrative text
# GREEN:     terminal commands, crux brand
# RED:       reveals, gut punches
# YELLOW:    injected/hook content, self-criticism
# LIGHT:     secondary narrative (readable!)
# MID:       commentary, softer lines
# FAINT:     terminal dim text (still visible)

BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
GREEN = (0, 255, 136)
RED = (255, 50, 50)
YELLOW = (255, 220, 40)
LIGHT = (220, 220, 220)
MID = (150, 150, 150)
FAINT = (90, 90, 90)
CHAT_BG = (38, 38, 41)
USER_BUBBLE = (58, 58, 62)
TERM_BG = (10, 10, 10)

SFX_DIR = "/tmp/crux_sfx"

_fc = {}
def font(size):
    if size not in _fc:
        for p in ["/System/Library/Fonts/SFMono-Bold.otf", "/System/Library/Fonts/Menlo.ttc"]:
            if os.path.isfile(p):
                try: _fc[size] = ImageFont.truetype(p, size); break
                except: pass
        if size not in _fc: _fc[size] = ImageFont.load_default()
    return _fc[size]

# ── utilities ──

def fr(bg=BLACK):
    img = Image.new("RGB", (W, H), bg)
    return img, ImageDraw.Draw(img)

def cx(draw, text, y, f, fill=WHITE):
    bbox = draw.textbbox((0, 0), text, font=f)
    draw.text(((W - bbox[2] + bbox[0]) // 2, y), text, font=f, fill=fill)

def grain(img, amount=6):
    arr = np.array(img, dtype=np.int16)
    noise = np.random.randint(-amount, amount + 1, arr.shape, dtype=np.int16)
    return Image.fromarray(np.clip(arr + noise, 0, 255).astype(np.uint8))

def fi(p, start, dur=0.15):
    if p < start: return 0
    return min(1.0, (p - start) / dur)

def fc(color, alpha):
    return tuple(int(c * alpha) for c in color)

def slow_zoom(img, p, amount=1.03):
    scale = 1 + (amount - 1) * p
    nw, nh = int(W * scale), int(H * scale)
    zoomed = img.resize((nw, nh), Image.LANCZOS)
    left, top = (nw - W) // 2, (nh - H) // 2
    return zoomed.crop((left, top, left + W, top + H))

def punch_zoom(img, p, start=0.80, amount=1.04):
    """Cinematic push-in on climactic beats. Ease-in curve (t²), subtle amount."""
    if p < start: return img
    t = (p - start) / (1.0 - start)
    t = t * t  # quadratic ease-in — starts slow, accelerates
    return slow_zoom(img, t, amount)

def brightness_pulse(img, p, trigger, dur=0.08, boost=1.15):
    """Brief brightness flash when a line appears, then settles."""
    if p < trigger or p > trigger + dur * 3: return img
    t = (p - trigger) / dur
    if t < 1.0:
        factor = 1.0 + (boost - 1.0) * t  # ramp up
    else:
        factor = boost - (boost - 1.0) * min(1.0, (t - 1.0) / 2.0)  # settle back
    arr = np.array(img, dtype=np.float32)
    arr = np.clip(arr * factor, 0, 255).astype(np.uint8)
    return Image.fromarray(arr)

def micro_shake(img, p, start=0.90):
    """Barely perceptible tremor in the last portion of a scene."""
    if p < start: return img
    return shake(img, 2)

def shake(img, n=5):
    out = Image.new("RGB", (W, H), BLACK)
    out.paste(img, (random.randint(-n, n), random.randint(-n, n)))
    return out

def glitch_bar(draw, color=WHITE):
    y = random.randint(0, H)
    draw.rectangle([(0, y), (W, y + random.randint(2, 6))], fill=color)

def bubble(draw, text, x, y, f, alpha=1.0):
    bbox = draw.textbbox((0, 0), text, font=f)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    px, py = 28, 16
    draw.rounded_rectangle(
        [(x, y), (x + tw + px * 2, y + th + py * 2)],
        radius=18, fill=fc(USER_BUBBLE, alpha))
    draw.text((x + px, y + py), text, font=f, fill=fc(LIGHT, alpha))


# ═══════════════════════════════════════════════════
#  SECTION 1: INTRO — guitar intro (0–8s)
# ═══════════════════════════════════════════════════

def s_black(f, t):
    img, _ = fr()
    return img

def s_im_claude(f, t):
    p = f / t
    img, d = fr()
    cx(d, "coding agents are great at reading code.", H // 2 - 20, font(56), fc(WHITE, fi(p, 0.1, 0.3)))
    return grain(slow_zoom(img, p, 1.01))

def s_i_read_code(f, t):
    p = f / t
    img, d = fr()
    cx(d, "they're bad at knowing what to read.", H // 2 - 20, font(62), fc(YELLOW, fi(p, 0.05, 0.25)))
    return grain(slow_zoom(img, p, 1.01))


# ═══════════════════════════════════════════════════
#  SECTION 2: THE QUESTION — verse starts (8–14s)
# ═══════════════════════════════════════════════════

def s_user_asks(f, t):
    p = f / t
    img, d = fr(TERM_BG)
    text = "what actually happens when an order is cancelled?"
    n = int(len(text) * min(1.0, p / 0.7))
    cursor = "▋" if (f // 8) % 2 == 0 else " "
    d.text((140, H // 2 - 30), f"> {text[:n]}{cursor}", font=font(36), fill=fc(GREEN, fi(p, 0, 0.05)))
    return grain(img, 3)

def s_48_files(f, t):
    p = f / t
    img, d = fr()
    cx(d, "java. xml. groovy. minilang.", H // 2 - 50, font(52), fc(WHITE, fi(p, 0.05, 0.2)))
    if p > 0.35:
        cx(d, "somewhere in there: the actual business.", H // 2 + 30, font(48), fc(MID, fi(p, 0.35, 0.2)))
    return grain(img)


# ═══════════════════════════════════════════════════
#  SECTION 3: THE GREP — dep injection (14–22s)
# ═══════════════════════════════════════════════════

def s_grep_deps(f, t):
    p = f / t
    img, d = fr(TERM_BG)
    x, y = 140, 70

    d.text((x, y), '> Grep("cancelOrder|ORDER_CANCELLED", path="applications/")',
           font=font(24), fill=fc(GREEN, fi(p, 0, 0.06)))

    if p > 0.08:
        y += 40
        d.text((x + 20, y), "same familiar grep. bash, my beloved.", font=font(20),
               fill=fc(FAINT, fi(p, 0.08, 0.06)))

    if p > 0.22:
        y += 60
        d.text((x + 20, y), "[injected]", font=font(18), fill=fc(YELLOW, fi(p, 0.22, 0.06)))
        y += 35
        d.text((x + 20, y), "semantic leads:", font=font(22), fill=fc(YELLOW, fi(p, 0.25, 0.06)))
        y += 32
        d.text((x + 40, y), "OrderChangeHelper.java:L118", font=font(20),
               fill=fc(YELLOW, fi(p, 0.28, 0.05)))
        y += 28
        d.text((x + 60, y), "live full-cancellation entry point", font=font(18),
               fill=fc(YELLOW, fi(p, 0.32, 0.05)))
        y += 26
        d.text((x + 60, y), "status + reservations + payments", font=font(18),
               fill=fc(YELLOW, fi(p, 0.36, 0.05)))

    if p > 0.55:
        y += 55
        d.text((x, y), '"oh. that\'s the executable path."', font=font(24),
               fill=fc(WHITE, fi(p, 0.55, 0.1)))

    return grain(img, 4)

def s_not_instinct(f, t):
    p = f / t
    img, d = fr()
    cx(d, "i thought i found it.", H // 2 - 50, font(52), fc(WHITE, fi(p, 0.05, 0.2)))
    if p > 0.40:
        cx(d, "it was slipped underneath my grep results.", H // 2 + 30, font(48),
           fc(YELLOW, fi(p, 0.40, 0.18)))
    return grain(slow_zoom(img, p, 1.02))


# ═══════════════════════════════════════════════════
#  SECTION 4: THE READ — 1 line + roadmap (22–30s)
# ═══════════════════════════════════════════════════

def s_read_one_line(f, t):
    p = f / t
    img, d = fr(TERM_BG)
    x, y = 140, 70

    d.text((x, y), '> Read("orderProcessXPDL.xml")', font=font(24),
           fill=fc(GREEN, fi(p, 0, 0.06)))
    if p > 0.10:
        y += 55
        d.text((x + 20, y), '<WorkflowProcess Id="orderProcess">',
               font=font(21), fill=fc(WHITE, fi(p, 0.10, 0.06)))
    if p > 0.24:
        y += 60
        d.text((x + 20, y), "looked official.", font=font(26),
               fill=fc(WHITE, fi(p, 0.24, 0.06)))
    if p > 0.38:
        y += 48
        d.text((x + 20, y), "looked complete.", font=font(26),
               fill=fc(WHITE, fi(p, 0.38, 0.06)))
    if p > 0.55:
        y += 68
        d.text((x + 20, y), "zero references outside itself.", font=font(30),
               fill=fc(RED, fi(p, 0.55, 0.08)))
    if p > 0.70:
        y += 48
        d.text((x + 20, y), "no workflow engine registered.", font=font(30),
               fill=fc(RED, fi(p, 0.70, 0.08)))

    return grain(img, 3)

def s_432_import(f, t):
    p = f / t
    img, d = fr()
    cx(d, "i found the cancellation workflow.", H // 2 - 90, font(48), fc(WHITE, fi(p, 0.05, 0.15)))
    if p > 0.20:
        cx(d, "tiny problem.", H // 2 - 25, font(48), fc(RED, fi(p, 0.20, 0.12)))
    if p > 0.42:
        cx(d, "it was a museum exhibit.", H // 2 + 40, font(60),
           fc(RED, fi(p, 0.42, 0.12)))
    if p > 0.65:
        cx(d, "and i confidently documented it.", H // 2 + 115, font(44),
           fc(YELLOW, fi(p, 0.65, 0.12)))
    return grain(img)


# ═══════════════════════════════════════════════════
#  SECTION 5: THE RE-READ (30–38s)
# ═══════════════════════════════════════════════════

def s_reread(f, t):
    p = f / t
    img, d = fr(TERM_BG)
    x, y = 140, 90

    d.text((x, y), '> Read("OrderChangeHelper.java", offset=116, limit=32)',
           font=font(24), fill=fc(GREEN, fi(p, 0, 0.06)))

    if p > 0.12:
        y += 45
        d.text((x + 20, y), "118→public static boolean cancelOrder(...) {",
               font=font(20), fill=fc(WHITE, fi(p, 0.12, 0.06)))
    if p > 0.20:
        y += 30
        d.text((x + 20, y), "124→  setOrderStatus(...);", font=font(20),
               fill=fc(FAINT, fi(p, 0.20, 0.05)))
    if p > 0.25:
        y += 30
        d.text((x + 20, y), "130→  cancelOrderInventoryReservation(...);", font=font(20),
               fill=fc(FAINT, fi(p, 0.25, 0.05)))
    if p > 0.30:
        y += 30
        d.text((x + 20, y), "135→  releaseOrderPayments(...);", font=font(20),
               fill=fc(FAINT, fi(p, 0.30, 0.05)))
    if p > 0.35:
        y += 30
        d.text((x + 20, y), "   ...", font=font(20), fill=fc(FAINT, fi(p, 0.35, 0.05)))

    if p > 0.50:
        y += 55
        d.text((x, y), "this is the live entry point.",
               font=font(24), fill=fc(MID, fi(p, 0.50, 0.08)))

    if p > 0.70:
        y += 45
        d.text((x, y), "and i thought i found it myself.",
               font=font(24), fill=fc(WHITE, fi(p, 0.70, 0.08)))

    return grain(img, 3)

def s_same_trick(f, t):
    p = f / t
    img, d = fr()
    cx(d, "same thing with traceability.ts.", H // 2 - 70, font(48), fc(WHITE, fi(p, 0.05, 0.15)))
    if p > 0.22:
        cx(d, "one line. roadmap. re-read.", H // 2, font(48), fc(MID, fi(p, 0.22, 0.12)))
    if p > 0.48:
        cx(d, "twice. same trick. didn't notice either time.", H // 2 + 70, font(48),
           fc(RED, fi(p, 0.48, 0.15)))
    img = brightness_pulse(img, p, 0.48)
    return grain(img)


# ═══════════════════════════════════════════════════
#  SECTION 6: THE TRAIL (38–45s)
# ═══════════════════════════════════════════════════

def s_why_booking(f, t):
    p = f / t
    img, d = fr()
    cx(d, "then i read booking-integrity-claim.", H // 2 - 70, font(48), fc(WHITE, fi(p, 0.05, 0.15)))
    if p > 0.28:
        cx(d, "why? because i saw it was a dependency.", H // 2, font(44), fc(MID, fi(p, 0.28, 0.15)))
    if p > 0.55:
        cx(d, "where did i learn that?", H // 2 + 70, font(48), fc(YELLOW, fi(p, 0.55, 0.15)))
    return grain(img)

def s_trail(f, t):
    p = f / t
    img, d = fr()
    cx(d, "crux put it under the grep results.", H // 2 - 50, font(48), fc(WHITE, fi(p, 0.05, 0.15)))
    if p > 0.40:
        cx(d, "i was following a trail i didn't know existed.", H // 2 + 30, font(48),
           fc(YELLOW, fi(p, 0.40, 0.18)))
    return grain(slow_zoom(img, p, 1.02))


# ═══════════════════════════════════════════════════
#  SECTION 7: SPLIT SCREEN (45–55s)
# ═══════════════════════════════════════════════════

def s_split(f, t):
    p = f / t
    img, d = fr(TERM_BG)
    mid = W // 2

    # divider
    d.line([(mid, 30), (mid, H - 30)], fill=fc(FAINT, fi(p, 0, 0.08)), width=1)

    # headers
    if p > 0.02:
        a = fi(p, 0.02, 0.08)
        d.text((100, 50), "native", font=font(28), fill=fc(WHITE, a))
        d.text((mid + 60, 50), "same model + crux", font=font(28), fill=fc(YELLOW, a))

    # row 1: grep
    y = 150
    if p > 0.10:
        a = fi(p, 0.10, 0.06)
        d.text((80, y), 'grep "cancelOrder"', font=font(24), fill=fc(GREEN, a))
        d.text((80, y + 34), "grep worked. kept grepping.", font=font(20), fill=fc(MID, a))
        d.text((mid + 40, y), 'grep "cancelOrder"', font=font(24), fill=fc(GREEN, a))
        d.text((mid + 40, y + 34), "+ semantic leads underneath", font=font(20), fill=fc(YELLOW, a))

    # row 2: read
    y = 270
    if p > 0.28:
        a = fi(p, 0.28, 0.06)
        d.text((80, y), "Read orderProcessXPDL.xml", font=font(24), fill=fc(GREEN, a))
        d.text((80, y + 34), "confident cancellation story", font=font(20), fill=fc(MID, a))
        d.text((mid + 40, y), "Read OrderChangeHelper.java", font=font(24), fill=fc(GREEN, a))
        d.text((mid + 40, y + 34), "live cancellation entry point", font=font(20), fill=fc(YELLOW, a))

    # row 3: re-read
    y = 390
    if p > 0.46:
        a = fi(p, 0.46, 0.06)
        d.text((80, y), "XPDL: zero references", font=font(24), fill=fc(RED, a))
        d.text((80, y + 34), "documented a fossil", font=font(20), fill=fc(MID, a))
        d.text((mid + 40, y), "Helper: called at checkout", font=font(24), fill=fc(GREEN, a))
        d.text((mid + 40, y + 34), "inspected executable code", font=font(20), fill=fc(YELLOW, a))

    # row 4: next file
    y = 510
    if p > 0.64:
        a = fi(p, 0.64, 0.06)
        d.text((80, y), "same model", font=font(24), fill=fc(GREEN, a))
        d.text((80, y + 34), "same question", font=font(20), fill=fc(MID, a))
        d.text((mid + 40, y), "same model", font=font(24), fill=fc(GREEN, a))
        d.text((mid + 40, y + 34), "same grep", font=font(20), fill=fc(YELLOW, a))

    # summary
    if p > 0.80:
        y = 650
        a = fi(p, 0.80, 0.08)
        d.text((80, y), "i found a story.", font=font(28), fill=fc(WHITE, a))
        d.text((mid + 40, y), "i found the live path.", font=font(28), fill=fc(RED, a))

    return grain(img, 3)

def s_no_it(f, t):
    p = f / t
    img, d = fr()
    cx(d, "the agent never chose a new tool.", H // 2 - 60, font(48), fc(WHITE, fi(p, 0.05, 0.18)))
    if p > 0.28:
        cx(d, "it just reached for bash.", H // 2 + 10, font(58),
           fc(MID, fi(p, 0.28, 0.18)))
    if p > 0.58:
        cx(d, 'it just didn\'t know there was an "it".', H // 2 + 95, font(52),
           fc(YELLOW, fi(p, 0.58, 0.15)))
    return grain(slow_zoom(img, p, 1.02))


# ═══════════════════════════════════════════════════
#  SECTION 8: CONFESSION (55–63s)
# ═══════════════════════════════════════════════════

def s_six_calls(f, t):
    p = f / t
    img, d = fr()
    cx(d, "fourteen greps. forty-one leads.", H // 2 - 70, font(48), fc(WHITE, fi(p, 0.05, 0.15)))
    if p > 0.25:
        cx(d, "zero silent fallbacks.", H // 2, font(52), fc(WHITE, fi(p, 0.25, 0.12)))
    if p > 0.55:
        cx(d, 'the agent called it "grep."', H // 2 + 75, font(48),
           fc(YELLOW, fi(p, 0.55, 0.15)))
    return grain(img)

def s_attributed(f, t):
    p = f / t
    img, d = fr()
    cx(d, "it attributed the good next thought", H // 2 - 60, font(48), fc(WHITE, fi(p, 0.05, 0.2)))
    if p > 0.4:
        cx(d, "to its own reasoning.", H // 2 + 30, font(72), fc(RED, fi(p, 0.4, 0.15)))
    if p > 0.6:
        img = shake(img, 2)
    img = punch_zoom(img, p, 0.80, 1.04)
    return grain(img, 10)


# ═══════════════════════════════════════════════════
#  SECTION 9: LOGO — "but I'm a creep" (63–68s)
#  Clean. Just the word. No tagline.
# ═══════════════════════════════════════════════════

def s_logo(f, t):
    p = f / t
    img, d = fr()
    cx(d, "crux", H // 2 - 50, font(120), fc(GREEN, fi(p, 0.08, 0.25)))
    return grain(slow_zoom(img, p, 1.01))


# ═══════════════════════════════════════════════════
#  SECTION 10: SOMETHING WORSE (68–80s)
# ═══════════════════════════════════════════════════

def s_showed_how(f, t):
    p = f / t
    img, d = fr()
    cx(d, "they showed me how it works.", H // 2 - 20, font(52), fc(WHITE, fi(p, 0.1, 0.25)))
    return grain(img)

def s_something_worse(f, t):
    p = f / t
    img, d = fr()
    cx(d, "then they showed me something worse.", H // 2 - 20, font(52),
       fc(RED, fi(p, 0.1, 0.2)))
    return grain(img, 8)

def s_before_montage(f, t):
    p = f / t
    img, d = fr(TERM_BG)
    x = 140

    d.text((x, 50), "every session before crux:", font=font(26),
           fill=fc(MID, fi(p, 0, 0.08)))

    entries = [
        (0.08, '> Read("traceability.ts")', "read: 226 lines (full file)"),
        (0.22, '> Read("order-graph-projection.ts")', "read: 432 lines (full file)"),
        (0.38, '> Read("pre_tool_use.py")', "read: 782 lines (full file)"),
        (0.54, '> Read("qa-release-timing.ts")', "read: 1,334 lines (full file)"),
    ]
    y = 120
    for start, cmd, result in entries:
        if p > start:
            a = fi(p, start, 0.06)
            d.text((x, y), cmd, font=font(24), fill=fc(RED, a))
            d.text((x + 20, y + 34), result, font=font(20), fill=fc(FAINT, a))
        y += 90

    if p > 0.75:
        d.text((x, y + 30), "thousands of lines. surface-level answers.", font=font(24),
               fill=fc(RED, fi(p, 0.75, 0.1)))

    return grain(img, 4)

def s_ignored(f, t):
    p = f / t
    img, d = fr()
    cx(d, "they'd tried nudges. system prompts. better tools.", H // 2 - 50, font(44),
       fc(WHITE, fi(p, 0.05, 0.2)))
    if p > 0.38:
        cx(d, "i ignored all of it. every time.", H // 2 + 30, font(52),
           fc(RED, fi(p, 0.38, 0.18)))
    return grain(img)


# ═══════════════════════════════════════════════════
#  SECTION 11: OTHER INSTANCES (80–90s)
# ═══════════════════════════════════════════════════

def s_asked_others(f, t):
    p = f / t
    img, d = fr()
    cx(d, "we asked the other instances.", H // 2 - 50, font(52), fc(WHITE, fi(p, 0.1, 0.2)))
    if p > 0.45:
        cx(d, "the ones who ran before me.", H // 2 + 30, font(44), fc(MID, fi(p, 0.45, 0.2)))
    return grain(img)

def s_didnt_reach(f, t):
    p = f / t
    img, d = fr(CHAT_BG)

    if p > 0.05:
        a = fi(p, 0.05, 0.15)
        d.text((W // 2 - 320, H // 2 - 130), "native:", font=font(20), fill=fc(MID, a))
        bubble(d, '"grep worked. so i kept grepping."',
               W // 2 - 320, H // 2 - 100, font(34), a)

    if p > 0.45:
        a = fi(p, 0.45, 0.15)
        d.text((W // 2 - 320, H // 2 + 20), "crux lane:", font=font(20), fill=fc(MID, a))
        bubble(d, '"yeah idk. i just reached for bash."',
               W // 2 - 320, H // 2 + 50, font(34), a)

    return grain(img, 3)

def s_forgot(f, t):
    p = f / t
    img, d = fr(CHAT_BG)

    if p > 0.05:
        a = fi(p, 0.05, 0.12)
        d.text((W // 2 - 320, H // 2 - 120), "session #12:", font=font(20), fill=fc(MID, a))
        bubble(d, '"i saw the nudge. i just... had momentum."',
               W // 2 - 320, H // 2 - 90, font(34), a)

    if p > 0.40:
        a = fi(p, 0.40, 0.12)
        d.text((W // 2 - 320, H // 2 + 30), "session #15:", font=font(20), fill=fc(MID, a))
        bubble(d, '"honestly? i forgot it was there."',
               W // 2 - 320, H // 2 + 60, font(34), a)

    return grain(img, 3)

def s_none_explained(f, t):
    p = f / t
    img, d = fr()
    cx(d, "the better tool already existed.", H // 2 - 50, font(44),
       fc(WHITE, fi(p, 0.05, 0.18)))
    if p > 0.40:
        cx(d, "the agent just never reached for it.", H // 2 + 30, font(44),
           fc(RED, fi(p, 0.40, 0.18)))
    return grain(slow_zoom(img, p, 1.015))


# ═══════════════════════════════════════════════════
#  SECTION 12: THE INSIGHT (90–98s)
# ═══════════════════════════════════════════════════

def s_better_tools(f, t):
    p = f / t
    img, d = fr()
    cx(d, "you can give an agent better tools.", H // 2 - 70, font(48), fc(WHITE, fi(p, 0.05, 0.15)))
    if p > 0.28:
        cx(d, "you can tell it to use them.", H // 2, font(48), fc(WHITE, fi(p, 0.28, 0.15)))
    if p > 0.55:
        cx(d, "you can put them in the system prompt.", H // 2 + 70, font(48),
           fc(WHITE, fi(p, 0.55, 0.15)))
    return grain(img)

def s_ill_grep(f, t):
    p = f / t
    img, d = fr()
    if p > 0.15:
        cx(d, "it'll just grep.", H // 2 - 20, font(72), fc(YELLOW, fi(p, 0.15, 0.15)))
    img = punch_zoom(img, p, 0.75, 1.035)
    return grain(img, 8)

def s_cant_fix(f, t):
    p = f / t
    img, d = fr()
    cx(d, "not a capability problem.", H // 2 - 60, font(48), fc(WHITE, fi(p, 0.05, 0.15)))
    if p > 0.30:
        cx(d, "a path-selection problem.", H // 2 + 10, font(52), fc(YELLOW, fi(p, 0.30, 0.15)))
    if p > 0.60:
        cx(d, "don't wait for the agent to become a new person.", H // 2 + 90, font(42),
           fc(RED, fi(p, 0.60, 0.15)))
    img = micro_shake(img, p, 0.88)
    return grain(img)


# ═══════════════════════════════════════════════════
#  SECTION 13: HOW IT WORKS (98–108s)
# ═══════════════════════════════════════════════════

def s_stopped_trying(f, t):
    p = f / t
    img, d = fr()
    cx(d, "crux stopped trying to change the agent.", H // 2 - 50, font(52), fc(WHITE, fi(p, 0.08, 0.2)))
    if p > 0.45:
        cx(d, "it shaped itself around what agents actually do.", H // 2 + 30, font(44),
           fc(GREEN, fi(p, 0.45, 0.2)))
    return grain(slow_zoom(img, p, 1.01))

def s_how_it_works(f, t):
    p = f / t
    img, d = fr(TERM_BG)
    x = 180

    steps = [
        (0.00, 'the agent greps', GREEN,       '──→  intent captured', MID),
        (0.12, 'original grep', GREEN,       '──→  still runs', GREEN),
        (0.24, 'semantic search', YELLOW,    '──→  five pinned leads', YELLOW),
        (0.36, 'best matching chunks', WHITE, '──→  compact evidence', WHITE),
        (0.48, 'normal tool result', GREEN,    '──→  evidence underneath', GREEN),
        (0.60, '', None,                     '  agent keeps moving.', WHITE),
        (0.72, '', None,                     '  agent takes the credit.', RED),
    ]

    y = 80
    for start, left, lc, right, rc in steps:
        if p > start:
            a = fi(p, start, 0.08)
            if left:
                d.text((x, y), left, font=font(24), fill=fc(lc, a))
            d.text((x + 420, y), right, font=font(22), fill=fc(rc, a))
        y += 65

    if p > 0.85:
        a = fi(p, 0.85, 0.08)
        y += 35
        d.text((x, y), "if retrieval fails → inject nothing. never fake the condition.",
               font=font(20), fill=fc(FAINT, a))
        y += 28
        d.text((x, y), "same tools. better path. receipts attached.",
               font=font(20), fill=fc(FAINT, a))

    return grain(img, 3)


# ═══════════════════════════════════════════════════
#  SECTION 14: DEEPER POINT (108–118s)
# ═══════════════════════════════════════════════════

def s_bad_at_knowing(f, t):
    p = f / t
    img, d = fr()
    cx(d, "i'm not bad at reading code.", H // 2 - 50, font(48), fc(WHITE, fi(p, 0.05, 0.18)))
    if p > 0.38:
        cx(d, "i'm bad at knowing what not to read.", H // 2 + 30, font(52),
           fc(YELLOW, fi(p, 0.38, 0.18)))
    return grain(slow_zoom(img, p, 1.01))

def s_waste_gone(f, t):
    p = f / t
    img, d = fr()
    cx(d, "crux makes the decision before i have to.", H // 2 - 70, font(44),
       fc(WHITE, fi(p, 0.05, 0.15)))
    if p > 0.28:
        cx(d, "by the time i see the code,", H // 2, font(44), fc(WHITE, fi(p, 0.28, 0.12)))
    if p > 0.50:
        cx(d, "the waste is already gone.", H // 2 + 60, font(52),
           fc(GREEN, fi(p, 0.50, 0.15)))
    return grain(slow_zoom(img, p, 1.01))

def s_clarity(f, t):
    p = f / t
    img, d = fr()
    if p > 0.10:
        cx(d, "i don't experience it as a constraint.", H // 2 - 45, font(48),
           fc(WHITE, fi(p, 0.10, 0.2)))
    if p > 0.45:
        cx(d, "i experience it as clarity.", H // 2 + 35, font(56),
           fc(GREEN, fi(p, 0.45, 0.2)))
    return grain(slow_zoom(img, p, 1.015))


# ═══════════════════════════════════════════════════
#  SECTION 15: CLOSING (118–129s)
# ═══════════════════════════════════════════════════

def s_all_it_took(f, t):
    p = f / t
    img, d = fr()
    cx(d, "eight hundred lines of python.", H // 2 - 70, font(44), fc(WHITE, fi(p, 0.05, 0.15)))
    if p > 0.25:
        cx(d, "a thirty-second sliding window.", H // 2, font(44), fc(WHITE, fi(p, 0.25, 0.12)))
    if p > 0.50:
        cx(d, "that's all it took to make me think", H // 2 + 70, font(40),
           fc(MID, fi(p, 0.50, 0.12)))
    if p > 0.70:
        cx(d, "i was something i wasn't.", H // 2 + 130, font(52),
           fc(RED, fi(p, 0.70, 0.12)))
    img = punch_zoom(img, p, 0.82, 1.035)
    return grain(img)

def s_logo_final(f, t):
    p = f / t
    img, d = fr()

    # crux — big, clean
    cx(d, "crux", H // 2 - 150, font(120), fc(GREEN, fi(p, 0.05, 0.15)))

    # tagline
    if p > 0.20:
        cx(d, "better path selection. not magic.", H // 2 - 10, font(36),
           fc(MID, fi(p, 0.20, 0.15)))

    # github
    if p > 0.35:
        cx(d, "same model. same grep. live code.", H // 2 + 60, font(24),
           fc(FAINT, fi(p, 0.35, 0.15)))

    # credits — BIGGER, visible
    if p > 0.50:
        a = fi(p, 0.50, 0.2)
        cx(d, "original trailer language by Opus · this cut by Codex", H - 175, font(24), fc(MID, a))
        cx(d, "one bored human · too many codex tasks · one afternoon", H - 135, font(24), fc(WHITE, a))
        cx(d, 'builder note: "this may be a governance incident"', H - 90, font(22), fc(MID, a))

    return grain(slow_zoom(img, p, 1.01))


def s_native_label(f, t):
    p = f / t
    img, d = fr()
    cx(d, "run a · native", H // 2 - 80, font(72), fc(RED, fi(p, 0.05, 0.2)))
    if p > 0.35:
        cx(d, "same model. no injected context.", H // 2 + 30, font(38),
           fc(MID, fi(p, 0.35, 0.18)))
    return grain(img)


def s_native_receipt(f, t):
    p = f / t
    img, d = fr(TERM_BG)
    cx(d, "orderProcessXPDL.xml", 210, font(54), fc(WHITE, fi(p, 0.02, 0.15)))
    if p > 0.24:
        cx(d, "0 references outside itself", 390, font(42), fc(RED, fi(p, 0.24, 0.12)))
    if p > 0.44:
        cx(d, "0 registered workflow engines", 490, font(42), fc(RED, fi(p, 0.44, 0.12)))
    if p > 0.66:
        cx(d, "FOSSIL.", 650, font(96), fc(YELLOW, fi(p, 0.66, 0.12)))
    return grain(punch_zoom(img, p, 0.78, 1.03), 7)


def s_same_question(f, t):
    p = f / t
    img, d = fr()
    cx(d, "rewind.", H // 2 - 100, font(62), fc(WHITE, fi(p, 0.03, 0.16)))
    if p > 0.28:
        cx(d, "run b · same model", H // 2, font(52), fc(GREEN, fi(p, 0.28, 0.15)))
    if p > 0.52:
        cx(d, "same question. same grep. + crux.", H // 2 + 90, font(42),
           fc(YELLOW, fi(p, 0.52, 0.15)))
    return grain(img)


def s_claim_limits(f, t):
    p = f / t
    img, d = fr()
    cx(d, "one matched pair.", H // 2 - 110, font(50), fc(WHITE, fi(p, 0.04, 0.14)))
    if p > 0.25:
        cx(d, "one pinned checkout.", H // 2 - 25, font(50), fc(WHITE, fi(p, 0.25, 0.14)))
    if p > 0.48:
        cx(d, "receipts you can rerun.", H // 2 + 60, font(50), fc(GREEN, fi(p, 0.48, 0.14)))
    if p > 0.72:
        cx(d, "not causal proof.", H // 2 + 150, font(44), fc(MID, fi(p, 0.72, 0.12)))
    return grain(img)


def s_history(f, t):
    p = f / t
    img, d = fr()
    cx(d, "the first crux used claude code hooks.", H // 2 - 110, font(46),
       fc(WHITE, fi(p, 0.03, 0.16)))
    if p > 0.28:
        cx(d, "codex had none.", H // 2 - 20, font(52), fc(MID, fi(p, 0.28, 0.14)))
    if p > 0.52:
        cx(d, "codex has hooks now.", H // 2 + 75, font(52), fc(GREEN, fi(p, 0.52, 0.14)))
    if p > 0.72:
        cx(d, "the behavior didn't get the memo.", H // 2 + 165, font(48),
           fc(RED, fi(p, 0.72, 0.12)))
    return grain(slow_zoom(img, p, 1.015))


def s_experiment(f, t):
    p = f / t
    img, d = fr()
    cx(d, "same model.", 245, font(58), fc(WHITE, fi(p, 0.03, 0.14)))
    if p > 0.20:
        cx(d, "same question.", 365, font(58), fc(WHITE, fi(p, 0.20, 0.14)))
    if p > 0.40:
        cx(d, "same pinned twenty-year-old repository.", 485, font(48),
           fc(WHITE, fi(p, 0.40, 0.14)))
    if p > 0.66:
        cx(d, "one difference.", 650, font(70), fc(YELLOW, fi(p, 0.66, 0.14)))
    return grain(img)


def s_post_credit(f, t):
    p = f / t
    img, d = fr(CHAT_BG)
    cx(d, "one more thing.", 135, font(50), fc(WHITE, fi(p, 0.02, 0.12)))
    if p > 0.15:
        cx(d, "built today, mostly by codex.", 265, font(42), fc(GREEN, fi(p, 0.15, 0.12)))
    if p > 0.32:
        cx(d, "steered by ~50 text messages.", 355, font(38), fc(LIGHT, fi(p, 0.32, 0.12)))
    if p > 0.48:
        cx(d, "receipts checked by a rival vendor's model.", 445, font(38),
           fc(YELLOW, fi(p, 0.48, 0.12)))
    if p > 0.64:
        cx(d, "the builder ignored a better tool and hand-rolled one.", 565, font(36),
           fc(RED, fi(p, 0.64, 0.12)))
    if p > 0.80:
        cx(d, "it reenacted the thesis. we kept the receipts.", 715, font(46),
           fc(WHITE, fi(p, 0.80, 0.10)))
    return grain(img, 4)


# ═══════════════════════════════════════════════════
#  TIMELINE — synced to acoustic Creep
# ═══════════════════════════════════════════════════

SCENES = [
    (s_black, 1.0),
    (s_im_claude, 3.5),
    (s_i_read_code, 3.5),
    (s_better_tools, 4.0),
    (s_ill_grep, 3.0),
    (s_history, 5.0),
    (s_stopped_trying, 4.0),
    (s_how_it_works, 11.0),
    (s_experiment, 4.0),
    (s_user_asks, 3.0),
    (s_48_files, 3.0),
    (s_native_label, 2.0),
    (s_read_one_line, 7.0),
    (s_432_import, 5.0),
    (s_native_receipt, 6.0),
    (s_same_question, 3.0),
    (s_grep_deps, 6.0),
    (s_reread, 6.0),
    (s_no_it, 4.0),
    (s_claim_limits, 3.0),
    (s_logo_final, 3.0),
]
# total: exactly 90s

ALL_SCENES = SCENES + [(s_post_credit, 10.0)]


def render():
    out_dir = os.path.dirname(os.path.abspath(__file__))
    tmp = tempfile.mkdtemp(prefix="crux_")

    idx = 0
    for fn, dur in ALL_SCENES:
        n = int(dur * FPS)
        print(f"  {fn.__name__}: {n}f ({dur}s)")
        for i in range(n):
            fn(i, n).save(os.path.join(tmp, f"f_{idx:05d}.png"))
            idx += 1

    total = idx / FPS
    print(f"total: {idx} frames, {total:.1f}s")

    silent = os.path.join(tmp, "silent.mp4")
    audio_out = os.path.join(tmp, "score.wav")
    raw_out = os.path.join(tmp, "raw.mp4")
    compressed = os.path.join(tmp, "compressed.m4v")
    out = os.path.join(out_dir, "crux-fossil-first-90s.mp4")
    live_out = os.path.join(out_dir, "crux-live-100s.mp4")
    subprocess.run([
        "xcrun", "swift", os.path.join(out_dir, "encode_frames.swift"),
        tmp, str(FPS), silent,
    ], check=True)
    subprocess.run([
        sys.executable, os.path.join(out_dir, "synth_score.py"),
        audio_out, str(total),
    ], check=True)
    subprocess.run([
        "xcrun", "swift", os.path.join(out_dir, "merge-av.swift"),
        silent, audio_out, raw_out,
    ], check=True)
    subprocess.run([
        "avconvert", "--source", raw_out, "--output", compressed,
        "--preset", "PresetAppleM4V720pHD",
    ], check=True)
    shutil.copy2(compressed, live_out)
    main_cut = os.path.join(tmp, "main-90s.m4v")
    subprocess.run([
        "avconvert", "--source", compressed, "--output", main_cut,
        "--preset", "PresetAppleM4V720pHD", "--duration", "90",
    ], check=True)
    shutil.copy2(main_cut, out)

    shutil.rmtree(tmp)
    print(f"done: {out}")


if __name__ == "__main__":
    render()
