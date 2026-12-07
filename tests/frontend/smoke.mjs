// Frontend smoke test — checks the built static site (site/out/) embeds
// the real on-chain data. Run after `npm run build` in site/:
//   node tests/frontend/smoke.mjs
import { readFileSync, existsSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const HTML = join(ROOT, "site", "out", "index.html");

if (!existsSync(HTML)) {
  console.error(`FAIL: built page not found at ${HTML} — run "npm run build" in site/ first.`);
  process.exit(1);
}
const html = readFileSync(HTML, "utf8");

const CONTRACT = "0x71b0CB5854947F6B9374F44CDf6912Bcb372D686";
const checks = [
  ["contract address", CONTRACT],
  ["deal-a2a-001", "deal-a2a-001"],
  ["resolved_refund status", "resolved_refund"],
  ["deal-a2a-002", "deal-a2a-002"],
  ["delivered status", "delivered"],
  ["verdict text", "refunded to the buyer"],
  ["A2A task id", "50666613-690a-46cd-ad76-5ff8eb632edf"],
  ["demo video", "/video/a2a-internet-court-demo.mp4"],
  ["Internet Court wordmark", "INTERNET COURT"],
  ["A2A spec link", "a2a-protocol.org"],
  ["explorer link", "explorer-studio-dev.genlayer.com"],
  ["try-live section", "Try the contract live"],
  ["wallet connect", "Connect wallet"],
  ["deal lookup", "Look up a deal"],
  ["create deal form", "Create a deal"],
  ["confirm delivery", "Confirm delivery"],
  ["dispute action", "Dispute this deal"],
  ["adjudicate action", "Adjudicate — ask the Internet Court"],
  ["no private key handling", "No private key is ever asked for"],
  ["test GEN funding note", "sim_fundAccount"],
  ["court timing note", "1–3 minutes"],
];

// No placeholder / fake tx hashes may leak into the built page.
if (html.includes("0x0000000000000000000000000000000000000000")) {
  console.error("FAIL: placeholder zero address found in built page");
  failed += 1;
} else {
  console.log("ok: no placeholder zero address");
}

let failed = 0;
for (const [name, needle] of checks) {
  if (html.includes(needle)) {
    console.log(`ok: ${name}`);
  } else {
    console.error(`FAIL: ${name} — missing ${JSON.stringify(needle)}`);
    failed += 1;
  }
}

// The video file itself must be exported too.
if (!existsSync(join(ROOT, "site", "out", "video", "a2a-internet-court-demo.mp4"))) {
  console.error("FAIL: exported video missing at site/out/video/a2a-internet-court-demo.mp4");
  failed += 1;
} else {
  console.log("ok: exported video present");
}

if (failed > 0) {
  console.error(`${failed} smoke check(s) failed.`);
  process.exit(1);
}
console.log("frontend smoke: all checks passed.");
