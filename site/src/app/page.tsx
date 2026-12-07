"use client";

import { useEffect, useState } from "react";
import { createClient } from "genlayer-js";
import { studioDevnet } from "genlayer-js/chains";
import proofData from "../data/proof.json";
import ContractPlayground from "../components/ContractPlayground";

const PROOF: any = proofData;
const CONTRACT: string =
  process.env.NEXT_PUBLIC_CONTRACT_ADDRESS || PROOF.contract;
const RPC: string =
  process.env.NEXT_PUBLIC_STUDIO_RPC_URL || PROOF.rpc;
const EXPLORER: string =
  process.env.NEXT_PUBLIC_EXPLORER_URL || PROOF.explorer;
const REPO = "https://github.com/Evernode1/genlayer-a2a-internet-court-demo";
const A2A_SPEC = "https://a2a-protocol.org/";

type Deal = {
  buyer?: string;
  seller?: string;
  a2a_task_id?: string;
  item?: string;
  amount?: string;
  status: string;
  dispute_reason?: string;
  verdict?: string;
  outcome?: string;
};

const SNAPSHOT: Record<string, Deal> = {
  "deal-a2a-001": {
    status: PROOF.deals["deal-a2a-001"].status,
    outcome: PROOF.deals["deal-a2a-001"].outcome,
    buyer: PROOF.buyer,
    seller: PROOF.seller,
    a2a_task_id: PROOF.a2a_task_id,
    item: PROOF.deals["deal-a2a-001"].item,
    amount: PROOF.deals["deal-a2a-001"].amount_gen,
    dispute_reason: PROOF.deals["deal-a2a-001"].dispute_reason,
    verdict: PROOF.deals["deal-a2a-001"].verdict,
  },
  "deal-a2a-002": {
    status: PROOF.deals["deal-a2a-002"].status,
    outcome: PROOF.deals["deal-a2a-002"].outcome,
    buyer: PROOF.buyer,
    seller: PROOF.seller,
    a2a_task_id: PROOF.a2a_task_id,
    item: PROOF.deals["deal-a2a-002"].item,
    amount: PROOF.deals["deal-a2a-002"].amount_gen,
    dispute_reason: "",
    verdict: "",
  },
};

const TRANSCRIPT: { who: "buyer" | "seller"; text: string; method: string }[] = [
  {
    who: "buyer",
    text: "Hi, I'd like to order: 10-page market-research report (English, PDF). What is your price?",
    method: "message/send",
  },
  {
    who: "seller",
    text: "I can write that 10-page market-research report (English, PDF). My price is 0.08 GEN, delivery within 3 days. What do you say?",
    method: "message/send · task working",
  },
  {
    who: "buyer",
    text: "That is above my budget. I can pay 0.05 GEN. Deal?",
    method: "message/send",
  },
  {
    who: "seller",
    text: "Deal. 0.05 GEN for the 10-page market-research report (English, PDF), delivery within 3 days. Agreed terms attached — please escrow the payment.",
    method: "message/send · task completed · artifact agreed-terms.json",
  },
];

const FLOW_STEPS = [
  {
    title: "1 · create_deal",
    text: "Buyer escrows 0.05 GEN. Deal created on-chain.",
    tx: PROOF.steps["deal-001-create"],
  },
  {
    title: "2 · dispute",
    text: "Seller sends nothing for 3 days. Buyer disputes with the reason on-chain.",
    tx: PROOF.steps["deal-001-dispute"],
  },
  {
    title: "3 · adjudicate",
    text: "Internet Court (GenLayer LLM consensus) reads the deal + evidence and returns the verdict.",
    tx: PROOF.steps["deal-001-adjudicate"],
  },
  {
    title: "4 · resolved_refund",
    text: "Verdict: seller failed to deliver — funds refunded to the buyer.",
    tx: null,
  },
];

function short(hash: string) {
  return hash.slice(0, 10) + "…" + hash.slice(-6);
}

export default function Home() {
  const [deals, setDeals] = useState<Record<string, Deal>>(SNAPSHOT);
  const [liveNote, setLiveNote] = useState("Reading live from Studio Next…");
  const [replayIdx, setReplayIdx] = useState(0);
  const [flowIdx, setFlowIdx] = useState(0);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const chain: any = {
          ...studioDevnet,
          id: 61997,
          rpcUrls: { default: { http: [RPC] } },
        };
        const client: any = createClient({ chain, endpoint: RPC });
        const next: Record<string, Deal> = {};
        for (const dealId of ["deal-a2a-001", "deal-a2a-002"]) {
          const raw = await client.readContract({
            address: CONTRACT,
            functionName: "get_deal",
            args: [dealId],
          });
          next[dealId] = raw ? (JSON.parse(raw as string) as Deal) : SNAPSHOT[dealId];
        }
        if (!cancelled) {
          setDeals(next);
          setLiveNote("Live data from Studio Next (reads are free, no wallet needed).");
        }
      } catch {
        if (!cancelled) {
          setLiveNote(
            "Studio Next did not answer this read — showing the verified on-chain snapshot. Reload in a moment."
          );
        }
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  const d1 = deals["deal-a2a-001"];
  const d2 = deals["deal-a2a-002"];

  return (
    <main>
      <header className="topbar">
        <div className="brand">
          A2A <span>×</span> Internet Court <span>×</span> GenLayer
        </div>
        <span className="mission-badge">Mission 101 · Partner Demo Lab</span>
        <nav>
          <a href={REPO} target="_blank" rel="noopener">GitHub</a>
          <a href={`${EXPLORER}/address/${CONTRACT}`} target="_blank" rel="noopener">Contract</a>
          <a href={`${REPO}/blob/main/ONCHAIN_PROOF.md`} target="_blank" rel="noopener">Proof</a>
        </nav>
      </header>

      <section className="hero">
        <div className="logo-bar">
          <img src="/logos/genlayer-logo-white.svg" alt="GenLayer" />
          <img src="/logos/a2a_color.svg" alt="A2A — Agent2Agent protocol" />
          <span className="ic-wordmark">INTERNET COURT</span>
        </div>
        <p className="logo-note">
          GenLayer and A2A marks are the official logos. The Internet Court mark is a
          styled wordmark: a real Internet Court logo file exists in the accepted
          Authena submission&apos;s public repo, but this repo could not verify that
          file&apos;s contents directly, so no copy is used and none was invented.
        </p>

        <span className="eyebrow">Negotiate · Escrow · Adjudicate</span>
        <h1>
          A2A × Internet Court × <span>GenLayer</span>
        </h1>
        <p className="sub">
          Negotiate, escrow, adjudicate. Two agents, one intelligent escrow, one court
          verdict — live on GenLayer Studio Next (chain 61997). Built for the GenLayer{" "}
          <b>Internet Court: Partner Demo Lab</b> (Mission 101). Partner:{" "}
          <a href={A2A_SPEC} target="_blank" rel="noopener">
            A2A
          </a>{" "}
          — the agent-to-agent protocol, the Internet Court stack&apos;s negotiation layer.
        </p>

        <div className="stat-chips">
          <span className="chip"><span className="dot" />Live on Studio Next · chain 61997</span>
          <span className="chip">Contract <span className="mono">{short(CONTRACT)}</span></span>
          <span className="chip"><b>2</b> live deals</span>
          <span className="chip"><b>44 s</b> demo video</span>
        </div>
      </section>

      <div className="steps">
        <div className="step"><span className="n">1</span><b>Negotiate</b><span>Buyer + seller agree terms over A2A</span></div>
        <div className="step"><span className="n">2</span><b>Escrow</b><span>Agreed payment locked in GenLayer</span></div>
        <div className="step"><span className="n">3</span><b>Dispute</b><span>Seller fails to deliver; buyer disputes</span></div>
        <div className="step"><span className="n">4</span><b>Judge</b><span>Internet Court verdict settles it</span></div>
      </div>

      <div className="card flow-card">
        <div className="label">How it works</div>
        <pre className="flow">{`buyer agent ──A2A negotiate──► seller agent
     │  agree: 10-page market-research report, 0.05 GEN, 3 days
     ▼
A2ACourtEscrow (GenLayer intelligent contract)
     │  funds locked · deal facts stored · A2A task id on record
     ├─ confirm_delivery() ──► delivered → funds released
     └─ dispute(reason) ──► adjudicate() ──► Internet Court verdict
                              release → seller · refund → buyer`}</pre>
        <p id="live-note" className="live-note">{liveNote}</p>
      </div>

      <section>
        <div className="section-head">
          <span className="eyebrow">On-chain · Studio Next</span>
          <h2>Live deals</h2>
          <p className="lead">Both deals, read live from the contract — with the verified on-chain snapshot as fallback.</p>
        </div>

      <div className="card hoverable">
        <div className="deal-head">
          <div className="label">deal-a2a-001 — disputed → court verdict</div>
          <span className={`status ${d1.status}`}>{d1.status}</span>
        </div>
        <h3>10-page market-research report</h3>
        <div className="meta-grid">
          <div className="meta">
            <div className="k">Amount held in escrow</div>
            <div className="v"><b>{d1.amount} GEN</b></div>
          </div>
          <div className="meta">
            <div className="k">Buyer</div>
            <div className="v mono">{d1.buyer || "—"}</div>
          </div>
          <div className="meta">
            <div className="k">Seller</div>
            <div className="v mono">{d1.seller || "—"}</div>
          </div>
          <div className="meta">
            <div className="k">A2A task</div>
            <div className="v mono">{d1.a2a_task_id || "—"}</div>
          </div>
        </div>
        <p>
          <b>Dispute:</b> {d1.dispute_reason || "—"}
        </p>
        <p>
          <b>Court verdict:</b>
        </p>
        <blockquote>{d1.verdict || "—"}</blockquote>
      </div>

      <div className="card hoverable">
        <div className="deal-head">
          <div className="label">deal-a2a-002 — happy path</div>
          <span className={`status ${d2.status}`}>{d2.status}</span>
        </div>
        <h3>Logo design pack</h3>
        <div className="meta-grid">
          <div className="meta">
            <div className="k">Amount held in escrow</div>
            <div className="v"><b>{d2.amount} GEN</b></div>
          </div>
          <div className="meta">
            <div className="k">Outcome</div>
            <div className="v"><b>{d2.status}</b> — outcome: {d2.outcome}</div>
          </div>
        </div>
      </div>
      </section>

      <section>
        <div className="section-head">
          <span className="eyebrow">Evidence · Every transaction linked</span>
          <h2>Live cases — every transaction linked</h2>
          <p className="lead">Both cases, end to end — every step on-chain, every hash verifiable in the explorer.</p>
        </div>
        <div className="card">
          <div className="table-wrap">
            <table className="cases">
          <thead>
            <tr>
              <th>Case</th>
              <th>What happened</th>
              <th>Outcome</th>
              <th>Transactions</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td>
                <b>deal-a2a-001</b>
                <br />
                <span className="mono">10-page report · 0.05 GEN</span>
              </td>
              <td>Seller sent no file, no link, no message for 3 days. Buyer disputed; the court read the deal + evidence.</td>
              <td>
                <span className="status resolved_refund">resolved_refund</span> — refund
              </td>
              <td>
                <a className="tx" href={`${EXPLORER}/tx/${PROOF.steps["deal-001-create"]}`} target="_blank" rel="noopener">create {short(PROOF.steps["deal-001-create"])}</a>
                <br />
                <a className="tx" href={`${EXPLORER}/tx/${PROOF.steps["deal-001-dispute"]}`} target="_blank" rel="noopener">dispute {short(PROOF.steps["deal-001-dispute"])}</a>
                <br />
                <a className="tx" href={`${EXPLORER}/tx/${PROOF.steps["deal-001-adjudicate"]}`} target="_blank" rel="noopener">adjudicate {short(PROOF.steps["deal-001-adjudicate"])}</a>
              </td>
            </tr>
            <tr>
              <td>
                <b>deal-a2a-002</b>
                <br />
                <span className="mono">Logo design pack · 0.03 GEN</span>
              </td>
              <td>Seller delivered; buyer confirmed delivery.</td>
              <td>
                <span className="status delivered">delivered</span> — release
              </td>
              <td>
                <a className="tx" href={`${EXPLORER}/tx/${PROOF.steps["deal-002-create"]}`} target="_blank" rel="noopener">create {short(PROOF.steps["deal-002-create"])}</a>
                <br />
                <a className="tx" href={`${EXPLORER}/tx/${PROOF.steps["deal-002-confirm"]}`} target="_blank" rel="noopener">confirm {short(PROOF.steps["deal-002-confirm"])}</a>
              </td>
            </tr>
          </tbody>
        </table>
        </div>
        <p className="proof-links">
          Contract:{" "}
          <a className="mono" href={`${EXPLORER}/address/${CONTRACT}`} target="_blank" rel="noopener">
            {CONTRACT}
          </a>
          <br />
          Deploy tx:{" "}
          <a className="mono" href={`${EXPLORER}/tx/${PROOF.deploy_tx}`} target="_blank" rel="noopener">
            {PROOF.deploy_tx}
          </a>
          <br />
          Consensus contract:{" "}
          <span className="mono">{PROOF.consensus_contract}</span>
          <br />
          Full proof:{" "}
          <a href={`${REPO}/blob/main/ONCHAIN_PROOF.md`} target="_blank" rel="noopener">
            ONCHAIN_PROOF.md
          </a>{" "}
          ·{" "}
          <a href={`${REPO}/blob/main/deployments/release-manifest.json`} target="_blank" rel="noopener">
            release-manifest.json
          </a>
        </p>
      </div>
      </section>

      <ContractPlayground />

      <section>
        <div className="section-head">
          <span className="eyebrow">Watch · 44 seconds</span>
          <h2>Demo video — 44 seconds</h2>
          <p className="lead">The full story in under a minute — negotiation, escrow, dispute, and the court&apos;s verdict.</p>
        </div>
        <div className="video-wrap">
          <video className="demo" controls preload="metadata" src="/video/a2a-internet-court-demo.mp4">
            Your browser does not support the video tag.
          </video>
          <p className="caption">
            Title → A2A negotiation (0.08 → 0.05 GEN) → escrow → dispute → on-chain
            verdict (REFUND) → happy-path delivery. Every number, tx hash and the verdict
            text are the real values from ONCHAIN_PROOF.json.
          </p>
        </div>
      </section>

      <section>
        <div className="section-head">
          <span className="eyebrow">Replay · A2A JSON-RPC</span>
          <h2>Replay the negotiation</h2>
          <p className="lead">
            The messages the two agents actually exchanged over A2A, step by step.
            Buyer and seller are two independent agents speaking JSON-RPC 2.0 (<code>message/send</code>, <code>tasks/get</code>)
            over the A2A protocol — agent card at{" "}
            <code>/.well-known/agent-card.json</code>. Spec:{" "}
            <a href={A2A_SPEC} target="_blank" rel="noopener">
              a2a-protocol.org
            </a>
            . Task <span className="mono">{PROOF.a2a_task_id}</span> ended{" "}
            <b>completed</b> with the agreed terms as an artifact.
          </p>
        </div>
      <div className="replay">
        {TRANSCRIPT.slice(0, replayIdx + 1).map((m, i) => (
          <div key={i} className={`msg ${m.who}`}>
            <span className="who">{m.who === "buyer" ? "Buyer agent" : "Seller agent"}</span>
            {m.text}
            <span className="method">{m.method}</span>
          </div>
        ))}
        <div className="replay-controls">
          <button
            onClick={() => setReplayIdx((i) => Math.min(i + 1, TRANSCRIPT.length - 1))}
            disabled={replayIdx >= TRANSCRIPT.length - 1}
          >
            Next message →
          </button>
          <button className="secondary" onClick={() => setReplayIdx(0)}>
            Restart
          </button>
        </div>
        {replayIdx >= TRANSCRIPT.length - 1 && (
          <p style={{ marginTop: 12 }}>
            <b>Agreed terms:</b>{" "}
            <span className="mono">
              deal-a2a-001 · 10-page market-research report · 0.05 GEN · 3 days · task{" "}
              {PROOF.a2a_task_id}
            </span>
          </p>
        )}
      </div>
      </section>

      <section>
        <div className="section-head">
          <span className="eyebrow">Replay · Dispute to verdict</span>
          <h2>Replay the dispute → verdict</h2>
          <p className="lead">Four on-chain steps, from the empty delivery to the court&apos;s final verdict.</p>
        </div>
      <div className="replay">
        <p>
          <b>{FLOW_STEPS[flowIdx].title}</b> — {FLOW_STEPS[flowIdx].text}
        </p>
        {FLOW_STEPS[flowIdx].tx && (
          <p>
            tx:{" "}
            <a className="mono" href={`${EXPLORER}/tx/${FLOW_STEPS[flowIdx].tx}`} target="_blank" rel="noopener">
              {FLOW_STEPS[flowIdx].tx}
            </a>
          </p>
        )}
        {flowIdx === 3 && (
          <blockquote>
            “The seller failed to deliver the promised 10-page market-research
            report, providing no file, link, or message after payment. The funds
            must therefore be refunded to the buyer.”
          </blockquote>
        )}
        <div className="replay-controls">
          <button
            onClick={() => setFlowIdx((i) => Math.min(i + 1, FLOW_STEPS.length - 1))}
            disabled={flowIdx >= FLOW_STEPS.length - 1}
          >
            Next step →
          </button>
          <button className="secondary" onClick={() => setFlowIdx(0)}>
            Restart
          </button>
        </div>
      </div>
      </section>

      <section>
        <div className="section-head">
          <span className="eyebrow">Reproduce it</span>
          <h2>Run it yourself</h2>
          <p className="lead">Clone the repo and run the same negotiation, deals, and tests — no wallet needed for the first step.</p>
        </div>
      <pre className="cli">{`# 1. Run the A2A negotiation (no wallet needed)
cd a2a && python3 negotiate.py

# 2. Deploy + run both deals (needs a wallet with test GEN on Studio Next)
cd ../scripts && python3 run_demo.py

# 3. Run the tests
python3 -m pytest tests/ -v
gltest tests/direct/ -v`}</pre>
      <p>
        Full instructions: <a href={`${REPO}#reproduce-it`} target="_blank" rel="noopener">README — Reproduce it</a> ·{" "}
        <a href={`${REPO}/blob/main/SKILL.md`} target="_blank" rel="noopener">SKILL.md</a>
      </p>
      </section>

      <section>
        <div className="section-head">
          <span className="eyebrow">Honest limits</span>
          <h2>Limits (honest)</h2>
          <p className="lead">What this demo is — and what it is not.</p>
        </div>
      <ul className="limits">
        <li>
          Studio Next is a preview testnet — its in-app faucet is disabled; the demo
          wallet was funded with 1 test GEN via the <code>sim_fundAccount</code> RPC
          method. Test GEN only, no real funds anywhere.
        </li>
        <li>
          The A2A negotiation runs locally between our own two agents (buyer + seller
          over real A2A JSON-RPC); it is not a third-party A2A service. The protocol
          surface used is the A2A spec: agent card, <code>message/send</code>,{" "}
          <code>tasks/get</code>.
        </li>
        <li>
          Writes from this page need your own wallet with test GEN on Studio
          Next (chain 61997) — the page never asks for a private key, and
          Studio Next has no public faucet, so funding comes from{" "}
          <code>sim_fundAccount</code> on your own Studio. Reads (deal lookup,
          live cases) work with no wallet at all.
        </li>
        <li>
          Adjudication runs the on-chain court — the LLM judge plus validator
          consensus — and takes 1–3 minutes; a verdict is final once on-chain.
        </li>
        <li>
          Single demo wallet; no appeals — a verdict is final once on-chain.
        </li>
        <li>
          The court&apos;s verdict is an LLM consensus judgment on the deal facts and
          dispute evidence; it does not inspect files outside the escrow.
        </li>
      </ul>
      </section>

      <footer>
        <p>
          Repo: <a href={REPO} target="_blank" rel="noopener">{REPO}</a>
          <br />
          Contract:{" "}
          <a href={`${EXPLORER}/address/${CONTRACT}`} target="_blank" rel="noopener">
            {CONTRACT}
          </a>{" "}
          (Studio Next, chain 61997) · Mission 101 — Internet Court: Partner Demo Lab
        </p>
        <p>MIT — testnet only.</p>
      </footer>
    </main>
  );
}
