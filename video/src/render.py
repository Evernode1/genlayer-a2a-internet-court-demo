#!/usr/bin/env python3
"""Render the A2A x Internet Court x GenLayer demo video (44s, 720x1280, 30fps).
Every number / hash / verdict shown comes from ONCHAIN_PROOF.json — nothing invented.
Frames are piped as raw RGB to ffmpeg (libx264, yuv420p) — no intermediate files.
Usage: python3 render.py [out.mp4]   (default: ../a2a-internet-court-demo.mp4)
"""
import json, math, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
W, H, FPS, DUR = 720, 1280, 30, 44.0
BG = (7, 7, 7)
PANEL = (22, 22, 30)
PANEL2 = (30, 30, 44)
COBALT = (17, 15, 255)
COBALT_LT = (90, 120, 255)
GREEN = (0, 255, 102)
RED = (255, 43, 43)
AMBER = (255, 176, 32)
WHITE = (255, 255, 255)
GREY = (170, 175, 190)
DGREY = (120, 125, 140)
A2A_BLUE = (59, 130, 246)

FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FM = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
FMB = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"

def font(p, s):
    return ImageFont.truetype(p, s)

def ease_out(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3

def ease_in_out(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)

def fade(t, dur, fi=0.35, fo=0.35):
    """Scene fade in/out alpha 0..1."""
    a = min(1.0, t / fi) if fi else 1.0
    b = min(1.0, (dur - t) / fo) if fo else 1.0
    return max(0.0, min(1.0, a, b))

def slide_appear(t, delay, span=0.45):
    return ease_out((t - delay) / span)

def wrap(draw, text, fnt, maxw):
    words, lines, cur = text.split(), [], ""
    for w_ in words:
        t = (cur + " " + w_).strip()
        if draw.textlength(t, font=fnt) <= maxw:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w_
    if cur:
        lines.append(cur)
    return lines

def text(draw, xy, s, fnt, fill, anchor="la"):
    draw.text(xy, s, font=fnt, fill=fill, anchor=anchor)

def center(draw, y, s, fnt, fill, cx=W // 2):
    draw.text((cx, y), s, font=fnt, fill=fill, anchor="ma")

def rrect(draw, box, r, fill=None, outline=None, width=1):
    draw.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=width)

def chip(draw, x, y, label, fnt, fg, bgc, pad=14):
    w_ = draw.textlength(label, font=fnt) + pad * 2
    h_ = fnt.size + pad
    rrect(draw, [x, y, x + w_, y + h_], h_ // 2, fill=bgc)
    draw.text((x + pad, y + pad // 2 - 1), label, font=fnt, fill=fg)
    return w_

def mono_hash(s):
    return s[:6] + "…" + s[-4:]

def bg_gradient():
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):
        k = y / H
        d.line([(0, y), (W, y)], fill=(int(7 + 10 * k), int(7 + 8 * k), int(7 + 26 * k)))
    # cobalt glow top-right, subtle
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([-220, -260, 420, 260], fill=(28, 22, 120))
    img = Image.blend(img, Image.blend(img, glow, 0.55), 0.5)
    return img

def header(draw, t, kicker, title_lines, accent=COBALT_LT):
    a = slide_appear(t, 0.0)
    y = 92 + int((1 - a) * 30)
    draw.text((48, y), kicker, font=font(FB, 26), fill=accent)
    yy = y + 44
    for ln in title_lines:
        draw.text((48, yy), ln, font=font(FB, 58), fill=WHITE)
        yy += 68
    return yy

def footer(draw, t, dur, scene_no, total=7):
    # progress bar + scene dots
    prog = (scene_no - 1 + min(1.0, t / dur)) / total
    draw.rectangle([48, H - 56, W - 48, H - 50], fill=(50, 50, 66))
    draw.rectangle([48, H - 56, 48 + int((W - 96) * prog), H - 50], fill=COBALT_LT)
    draw.text((48, H - 42), "A2A × INTERNET COURT × GENLAYER  ·  TEST GEN ONLY",
              font=font(FM, 17), fill=DGREY)

def tx_line(draw, x, y, label, h, fnt_label=None, fnt_hash=None):
    fnt_label = fnt_label or font(FB, 22)
    fnt_hash = fnt_hash or font(FM, 24)
    draw.text((x, y), label, font=fnt_label, fill=GREY)
    draw.text((x, y + 30), mono_hash(h), font=fnt_hash, fill=WHITE)

# ---- logo assets -----------------------------------------------------------
GL = Image.open(HERE.parent / "assets" / "genlayer-white.png").convert("RGBA")
A2A = Image.open(HERE.parent / "assets" / "a2a.png").convert("RGBA")

def paste_logo(img, logo, box_w, box_h, cx, cy, alpha=1.0):
    lw, lh = logo.size
    s = min(box_w / lw, box_h / lh)
    lg = logo.resize((int(lw * s), int(lh * s)), Image.LANCZOS)
    if alpha < 1.0:
        a = lg.split()[3].point(lambda v: int(v * alpha))
        lg.putalpha(a)
    img.paste(lg, (int(cx - lg.width / 2), int(cy - lg.height / 2)), lg)
    return lg.height

def logo_row(img, draw, cy, scale=1.0, alpha=1.0):
    """Three logos in a row: GenLayer | INTERNET COURT text | A2A."""
    # GenLayer (left), A2A (right), INTERNET COURT wordmark centre
    paste_logo(img, GL, 200 * scale, 60 * scale, 150, cy, alpha)
    paste_logo(img, A2A, 200 * scale, 60 * scale, 570, cy, alpha)
    # centre wordmark
    f1 = font(FB, int(30 * scale))
    f2 = font(FB, int(24 * scale))
    draw.text((360, cy - 34 * scale), "⚖", font=font(FB, int(34 * scale)),
              fill=(255, 255, 255), anchor="ma")
    draw.text((360, cy + 6 * scale), "INTERNET", font=f1, fill=WHITE, anchor="ma")
    draw.text((360, cy + 38 * scale), "COURT", font=f2, fill=COBALT_LT, anchor="ma")

# ---- scenes ----------------------------------------------------------------
# Each scene(img, draw, t, dur) draws its frame; t = local seconds.

def scene_title(img, draw, t, dur):
    a = slide_appear(t, 0.1)
    y = 300 + int((1 - a) * 40)
    center(draw, y, "NEGOTIATE.", font(FB, 74), WHITE)
    center(draw, y + 84, "ESCROW.", font(FB, 74), WHITE)
    center(draw, y + 168, "ADJUDICATE.", font(FB, 74), COBALT_LT)
    a2 = slide_appear(t, 0.7)
    if a2 > 0:
        center(draw, y + 268, "Two AI agents. One deal.", font(FR, 30), GREY)
        center(draw, y + 312, "One court decides on-chain.", font(FR, 30), GREY)
    a3 = slide_appear(t, 1.3)
    if a3 > 0:
        rrect(draw, [48, 880, W - 48, 1060], 24, fill=PANEL, outline=(60, 60, 80), width=2)
        logo_row(img, draw, 970, scale=0.92, alpha=a3)
    a4 = slide_appear(t, 1.9)
    if a4 > 0:
        center(draw, 1108, "LIVE ON GENLAYER STUDIO NEXT  ·  CHAIN 61997",
               font(FM, 21), DGREY)

def chat_bubble(draw, x, y, w_, lines, fnt, who, who_color, align_left=True, alpha=1.0):
    lh = fnt.size + 10
    h_ = 34 + lh * len(lines)
    rrect(draw, [x, y, x + w_, y + h_], 22,
          fill=(38, 38, 56) if align_left else (24, 40, 90),
          outline=(70, 70, 95) if align_left else (50, 90, 200), width=2)
    draw.text((x + 22, y + 12), who, font=font(FB, 20), fill=who_color)
    for i, ln in enumerate(lines):
        draw.text((x + 22, y + 40 + i * lh), ln, font=fnt, fill=WHITE)

def scene_negotiate(img, draw, t, dur):
    yy = header(draw, t, "01  ·  A2A NEGOTIATION", ["Agents agree", "the terms."])
    f_body = font(FR, 27)
    bubbles = [
        (0.3, True, "SELLER", A2A_BLUE, ["10-page market-research report.", "My price: 0.08 GEN."]),
        (2.0, False, "BUYER", GREEN, ["I can pay 0.05 GEN.", "Deal?"]),
        (3.7, True, "SELLER", A2A_BLUE, ["Deal. 0.05 GEN, delivery", "within 3 days."]),
    ]
    y = yy + 36
    for delay, left, who, col, lines in bubbles:
        a = slide_appear(t, delay)
        if a <= 0:
            continue
        bx = 48 if left else W - 48 - 520
        by = y + int((1 - a) * 26)
        chat_bubble(draw, bx, by, 520, lines, f_body, who, col, left)
        y += 34 + (f_body.size + 10) * len(lines) + 22
    a = slide_appear(t, 5.2)
    if a > 0:
        rrect(draw, [48, 1000, W - 48, 1120], 22, fill=PANEL, outline=(60, 60, 80), width=2)
        draw.text((72, 1028), "0.08 GEN", font=font(FB, 32),
                  fill=DGREY, anchor="la")
        # strikethrough
        draw.line([(72, 1048), (72 + draw.textlength("0.08 GEN", font=font(FB, 32)), 1048)],
                  fill=RED, width=4)
        draw.text((262, 1028), "→  0.05 GEN  AGREED", font=font(FB, 32), fill=GREEN)
        draw.text((72, 1078), "A2A task 50666613…edf  ·  state: completed",
                  font=font(FM, 20), fill=GREY)

def scene_escrow(img, draw, t, dur):
    yy = header(draw, t, "02  ·  GENLAYER ESCROW", ["Payment locked", "in escrow."])
    a = slide_appear(t, 0.5)
    if a > 0:
        rrect(draw, [48, yy + 30, W - 48, yy + 190], 26, fill=(16, 28, 60),
              outline=COBALT_LT, width=3)
        center(draw, yy + 52, "0.05 GEN", font(FB, 84), WHITE)
        center(draw, yy + 146, "LOCKED  ·  deal-a2a-001", font(FB, 26), COBALT_LT)
    a2 = slide_appear(t, 1.4)
    if a2 > 0:
        y = yy + 230
        draw.text((48, y), "10-page market-research report (English, PDF)",
                  font=font(FR, 27), fill=WHITE)
        draw.text((48, y + 44), "Buyer 0xA933…85e5  →  Seller 0x48Ea…676",
                  font=font(FM, 22), fill=GREY)
        y += 120
        rrect(draw, [48, y, W - 48, y + 190], 22, fill=PANEL, outline=(60, 60, 80), width=2)
        draw.text((72, y + 20), "A2ACourtEscrow  v1.0.1", font=font(FB, 28), fill=WHITE)
        tx_line(draw, 72, y + 66, "CONTRACT", "0x71b0CB5854947F6B9374F44CDf6912Bcb372D686")
        tx_line(draw, 380, y + 66, "CREATE TX", "0xc8de2093de17b60b615baed912f4e62bf9660cfd272297e84925b6d03993c052")

def scene_dispute(img, draw, t, dur):
    yy = header(draw, t, "03  ·  DISPUTE", ["Seller delivered", "nothing."])
    a = slide_appear(t, 0.5)
    if a > 0:
        items = ["✕  No file sent", "✕  No link sent", "✕  No message after payment",
                 "✕  3 days passed — nothing"]
        y = yy + 36
        for i, it in enumerate(items):
            aa = slide_appear(t, 0.5 + i * 0.55)
            if aa <= 0:
                continue
            rrect(draw, [48, y, W - 48, y + 78], 18, fill=(46, 18, 22),
                  outline=(120, 40, 40), width=2)
            draw.text((72, y + 20), it, font=font(FB, 30), fill=(255, 180, 180))
            y += 94
    a2 = slide_appear(t, 3.4)
    if a2 > 0:
        y = yy + 36 + 94 * 4 + 26
        rrect(draw, [48, y, W - 48, y + 150], 22, fill=PANEL, outline=(60, 60, 80), width=2)
        draw.text((72, y + 18), "BUYER DISPUTES  →  status: disputed",
                  font=font(FB, 28), fill=AMBER)
        tx_line(draw, 72, y + 62, "DISPUTE TX",
                "0xcc5a211b45c701e4f4062c238806d271fbbc618ec197083c9f9b9eef16090f22")

def scene_verdict(img, draw, t, dur):
    yy = header(draw, t, "04  ·  INTERNET COURT", ["The court", "decides."])
    verdict = ("“The seller failed to deliver the promised 10-page "
               "market-research report, providing no file, link, or message "
               "after payment. The funds must therefore be refunded "
               "to the buyer.”")
    a = slide_appear(t, 0.5)
    if a > 0:
        y = yy + 30
        rrect(draw, [48, y, W - 48, y + 330], 24, fill=PANEL, outline=(60, 60, 80), width=2)
        draw.text((72, y + 18), "ON-CHAIN VERDICT  ·  LLM CONSENSUS",
                  font=font(FB, 22), fill=COBALT_LT)
        lines = wrap(draw, verdict, font(FR, 29), W - 48 - 48 - 48)
        ly = y + 58
        for ln in lines:
            draw.text((72, ly), ln, font=font(FR, 29), fill=WHITE)
            ly += 40
    a2 = slide_appear(t, 2.6)
    if a2 > 0:
        # REFUND stamp
        y = yy + 30 + 330 + 28
        f_stamp = font(FB, 64)
        tw = draw.textlength("REFUND", font=f_stamp)
        cx = W // 2
        # slight tilt via separate image
        stamp = Image.new("RGBA", (int(tw) + 60, 110), (0, 0, 0, 0))
        sd = ImageDraw.Draw(stamp)
        sd.rounded_rectangle([4, 4, int(tw) + 56, 106], radius=18,
                             outline=RED, width=6)
        sd.text((30, 18), "REFUND", font=f_stamp, fill=RED)
        stamp = stamp.rotate(-4, expand=True, resample=Image.BICUBIC)
        img.paste(stamp, (int(cx - stamp.width / 2), y), stamp)
        draw.text((48, y + 130), "status: resolved_refund  ·  outcome: refund",
                  font=font(FB, 26), fill=GREEN)
        tx_line(draw, 48, y + 176, "ADJUDICATE TX",
                "0x0b84283ed79d2de3833d9fea1c69f9c9a3692b073c99592fe2ab7457ea5585e4")

def scene_happy(img, draw, t, dur):
    yy = header(draw, t, "05  ·  HAPPY PATH", ["When delivery", "happens…"])
    a = slide_appear(t, 0.5)
    if a > 0:
        rrect(draw, [48, yy + 30, W - 48, yy + 230], 26, fill=(12, 40, 26),
              outline=GREEN, width=3)
        center(draw, yy + 52, "✓  DELIVERED", font(FB, 64), GREEN)
        center(draw, yy + 140, "deal-a2a-002  ·  Logo design pack  ·  0.03 GEN",
               font(FR, 26), WHITE)
    a2 = slide_appear(t, 1.2)
    if a2 > 0:
        y = yy + 270
        draw.text((48, y), "Buyer confirms delivery → escrow releases",
                  font=font(FR, 28), fill=WHITE)
        draw.text((48, y + 46), "the funds to the seller. No court needed.",
                  font=font(FR, 28), fill=GREY)
        y += 130
        rrect(draw, [48, y, W - 48, y + 150], 22, fill=PANEL, outline=(60, 60, 80), width=2)
        draw.text((72, y + 18), "outcome: release", font=font(FB, 28), fill=GREEN)
        tx_line(draw, 72, y + 62, "CONFIRM_DELIVERY TX",
                "0x1575d234f53f9f615cca90d446d04a1885d4624b2b9c8c34f15a761eb6e43e69")

def scene_end(img, draw, t, dur):
    a = slide_appear(t, 0.1)
    y = 260 + int((1 - a) * 30)
    center(draw, y, "Negotiate. Escrow.", font(FB, 52), WHITE)
    center(draw, y + 64, "Adjudicate — on-chain.", font(FB, 52), COBALT_LT)
    a2 = slide_appear(t, 0.8)
    if a2 > 0:
        rrect(draw, [48, 560, W - 48, 760], 24, fill=PANEL, outline=(60, 60, 80), width=2)
        logo_row(img, draw, 660, scale=0.92, alpha=a2)
    a3 = slide_appear(t, 1.3)
    if a3 > 0:
        draw.text((48, 800), "github.com/Evernode1/", font=font(FM, 26), fill=WHITE)
        draw.text((48, 836), "genlayer-a2a-internet-court-demo", font=font(FM, 26), fill=WHITE)
        draw.text((48, 900), "Contract:", font=font(FB, 24), fill=GREY)
        draw.text((48, 932), "0x71b0…D686  ·  explorer-studio-dev.genlayer.com",
                  font=font(FM, 21), fill=GREY)
        draw.text((48, 968), "Mission 101  ·  Internet Court: Partner Demo Lab",
                  font=font(FM, 21), fill=GREY)

SCENES = [
    (0.0, 4.0, scene_title),
    (4.0, 8.0, scene_negotiate),
    (12.0, 8.0, scene_escrow),
    (20.0, 7.0, scene_dispute),
    (27.0, 9.0, scene_verdict),
    (36.0, 3.0, scene_happy),
    (39.0, 5.0, scene_end),
]

def render_frame(idx):
    t_global = idx / FPS
    # find scene
    for i, (start, dur, fn) in enumerate(SCENES):
        if start <= t_global < start + dur or (i == len(SCENES) - 1 and t_global >= start):
            t = t_global - start
            img = bg_gradient()
            draw = ImageDraw.Draw(img, "RGBA")
            fn(img, draw, t, dur)
            footer(draw, t, dur, i + 1)
            a = fade(t, dur)
            if a < 1.0:
                black = Image.new("RGB", (W, H), (0, 0, 0))
                img = Image.blend(img, black, 1 - a)
            return img
    return bg_gradient()

def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / "a2a-internet-court-demo.mp4"
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p",
           "-crf", "20", "-preset", "medium", "-movflags", "+faststart",
           "-r", str(FPS), str(out)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    n = int(DUR * FPS)
    for i in range(n):
        frame = render_frame(i)
        proc.stdin.write(frame.tobytes())
        if i % 300 == 0:
            print(f"frame {i}/{n}", flush=True)
    proc.stdin.close()
    proc.wait()
    print("ffmpeg exit:", proc.returncode, "->", out)

if __name__ == "__main__":
    main()
