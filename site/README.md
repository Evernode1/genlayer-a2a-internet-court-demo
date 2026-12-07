# Demo site — A2A × Internet Court × GenLayer

Next.js (App Router) single-page site, **static export** (`output: "export"`).
It shows the two live deals (re-read from Studio Next in the browser, with the
verified on-chain snapshot as fallback), the live-cases table with every tx
linked, the embedded 44 s demo video, and interactive replays of the A2A
negotiation and the dispute → verdict flow.

## Develop / build

```bash
cd site
npm install
npm run dev      # local dev server
npm run build    # static export -> out/
```

## Deploy on Vercel (one click)

1. Open [vercel.com/new](https://vercel.com/new) and import
   `Evernode1/genlayer-a2a-internet-court-demo`.
2. Set **Root Directory** to `site` (the repo root has no framework; the
   Next.js app lives here).
3. Framework preset: **Next.js** (auto-detected). No build-command override
   needed (`next build`, output is static).
4. Environment variables (optional — the site falls back to the verified
   values in `src/data/proof.json`):
   - `NEXT_PUBLIC_CONTRACT_ADDRESS` (default `0x71b0CB5854947F6B9374F44CDf6912Bcb372D686`)
   - `NEXT_PUBLIC_STUDIO_RPC_URL` (default `https://studio-next.genlayer.com/api`)
   - `NEXT_PUBLIC_EXPLORER_URL` (default `https://explorer-studio-dev.genlayer.com`)
5. **Deploy.** No server, no secrets, no wallet needed at runtime — the page
   only *reads* the contract.

Or from the CLI (needs a logged-in Vercel account):

```bash
cd site
vercel deploy --prod
```

## Data

`src/data/proof.json` is an exact copy of the repo-root `ONCHAIN_PROOF.json`
(the verified on-chain run). `tests/test_proof_snapshot.py` fails the build
if the two ever drift apart. Never edit `src/data/proof.json` by hand — copy
it from the repo root after a new verified run.

Logos in `public/logos/` are the official GenLayer wordmark and the official
A2A colour logo (same files as `video/assets/`). The Internet Court mark is a
styled text wordmark: a real Internet Court logo file exists in the accepted
Authena submission's public repo, but this repo could not verify that file's
contents directly, so no copy is used and none was invented.
