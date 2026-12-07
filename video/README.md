# Demo video — A2A × Internet Court × GenLayer (44 s, 9:16)

Vertical YouTube Short format, rendered from the real on-chain run — every
number, tx hash and the verdict text come from `ONCHAIN_PROOF.json`. Nothing
in the video is staged or invented.

- **File:** `a2a-internet-court-demo.mp4` — 44.0 s, 720×1280 (9:16), H.264,
  30 fps, ~0.6 MB
- **Renderer:** `src/render.py` — pure Python (Pillow) frames piped to ffmpeg.
  No Remotion/Node build needed; reproducible on any machine with Python 3 +
  Pillow + ffmpeg.
- **Logos:** `assets/` — GenLayer official wordmark (white recolour of the
  official SVG from the GenLayer brand kit / je26 repo) and the official A2A
  colour SVG from `a2aproject/A2A` (`docs/assets/a2a_logo/color/SVG/a2a_color.svg`).
  Internet Court has **no public logo file**, so it appears as a styled text
  wordmark "INTERNET COURT" — no fake official mark was invented.

## Scenes

| Time | Scene | What it shows (all real) |
| --- | --- | --- |
| 0–4 s | Title | "Negotiate. Escrow. Adjudicate." + GenLayer / Internet Court / A2A logos; live on Studio Next, chain 61997 |
| 4–12 s | A2A negotiation | Seller asks 0.08 GEN → buyer counters 0.05 GEN → seller accepts; A2A task `50666613…edf`, state `completed` |
| 12–20 s | Escrow | 0.05 GEN locked, deal-a2a-001, `A2ACourtEscrow` v1.0.1 `0x71b0…D686`, create tx `0xc8de…c052` |
| 20–27 s | Dispute | No file / link / message, 3 days passed; buyer disputes, tx `0xcc5a…0f22`, status `disputed` |
| 27–36 s | Verdict | Full on-chain verdict text, REFUND stamp, `resolved_refund`, adjudicate tx `0x0b84…585e4` |
| 36–39 s | Happy path | deal-a2a-002 logo design pack 0.03 GEN → DELIVERED, confirm tx `0x1575…3e69`, outcome `release` |
| 39–44 s | End card | Repo link, contract `0x71b0…D686`, explorer, Mission 101, three logos |

Full tx hashes are in `ONCHAIN_PROOF.md` / `ONCHAIN_PROOF.json`; the video
shows shortened `0x…` forms where space is tight.

## Re-render

```bash
cd video/src
python3 render.py            # writes ../a2a-internet-court-demo.mp4
# or: python3 render.py /path/to/out.mp4
```

Requires: Python 3, Pillow (`pip install pillow`), ffmpeg with libx264.
Logo PNGs in `assets/` are pre-rendered from the SVGs with cairosvg
(`svg2png`); re-render them if the SVGs change.

## Submission

The mission asks for a YouTube Short link. Upload
`a2a-internet-court-demo.mp4` as a YouTube Short and paste the URL into
`SUBMISSION.md` / the Portal (Mission 101). The mp4 itself is committed here
as the reproducible source of truth.
