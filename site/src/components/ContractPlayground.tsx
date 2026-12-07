"use client";

import { useEffect, useRef, useState } from "react";
import { createClient } from "genlayer-js";
import { studioDevnet } from "genlayer-js/chains";
import proofData from "../data/proof.json";

const PROOF: any = proofData;
const CONTRACT: string =
  process.env.NEXT_PUBLIC_CONTRACT_ADDRESS || PROOF.contract;
const RPC: string =
  process.env.NEXT_PUBLIC_STUDIO_RPC_URL || PROOF.rpc;
const EXPLORER: string =
  process.env.NEXT_PUBLIC_EXPLORER_URL || PROOF.explorer;
const CHAIN_ID = 61997;
const CHAIN_ID_HEX = "0xF22D"; // 61997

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

type TxInfo = {
  action: string;
  hash: string;
  note?: string;
};

function short(hash: string) {
  return hash.length > 16 ? hash.slice(0, 10) + "…" + hash.slice(-6) : hash;
}

function sleep(ms: number) {
  return new Promise((r) => setTimeout(r, ms));
}

/** Exact decimal-string GEN -> wei (no floats): "0.05" -> 50000000000000000n. */
function parseGenToWei(amount: string): bigint | null {
  const s = amount.trim();
  if (!/^\d+(\.\d{1,18})?$/.test(s)) return null;
  const [whole, frac = ""] = s.split(".");
  return (
    BigInt(whole) * BigInt(10) ** BigInt(18) +
      BigInt((frac + "0".repeat(18)).slice(0, 18) || "0")
  );
}

function formatGen(wei: bigint): string {
  const whole = wei / (BigInt(10) ** BigInt(18));
  const frac = wei % (BigInt(10) ** BigInt(18));
  const fracStr = frac.toString().padStart(18, "0").slice(0, 4).replace(/0+$/, "");
  return fracStr ? `${whole}.${fracStr}` : `${whole}`;
}

function isAddress(v: string): boolean {
  return /^0x[0-9a-fA-F]{40}$/.test(v.trim());
}

/** Pull the human-readable part out of a GenLayer / wallet error. */
function explainError(err: any): string {
  const raw = String(err?.shortMessage || err?.message || err || "Unknown error");
  const expected = raw.match(/\[EXPECTED\][^\]]*]?[^\n"]*/);
  if (expected) return expected[0].replace(/\]$/, "").trim();
  if (/user rejected/i.test(raw) || /user denied/i.test(raw)) {
    return "You rejected the transaction in your wallet. Nothing was sent.";
  }
  if (/insufficient/i.test(raw)) {
    return "Insufficient test GEN: your wallet balance is too low for this amount plus fees. Get test GEN first (see the funding note below).";
  }
  if (/chain|network|61997/i.test(raw)) {
    return "Wrong network: switch your wallet to GenLayer Studio Next (chain 61997) and try again.";
  }
  return raw.length > 400 ? raw.slice(0, 400) + "…" : raw;
}

function readClient(): any {
  const chain: any = {
    ...studioDevnet,
    id: CHAIN_ID,
    rpcUrls: { default: { http: [RPC] } },
  };
  return createClient({ chain, endpoint: RPC });
}

async function fetchDeal(dealId: string): Promise<Deal | null> {
  const client = readClient();
  const raw = await client.readContract({
    address: CONTRACT,
    functionName: "get_deal",
    args: [dealId],
  });
  if (!raw) return null;
  return JSON.parse(raw as string) as Deal;
}

export default function ContractPlayground() {
  const [address, setAddress] = useState<string | null>(null);
  const [balance, setBalance] = useState<string | null>(null);
  const [walletBusy, setWalletBusy] = useState(false);
  const [walletError, setWalletError] = useState("");
  const [chainOk, setChainOk] = useState<boolean | null>(null);

  const [lookupId, setLookupId] = useState("deal-a2a-001");
  const [deal, setDeal] = useState<Deal | null>(null);
  const [dealId, setDealId] = useState<string | null>(null);
  const [lookupBusy, setLookupBusy] = useState(false);
  const [lookupError, setLookupError] = useState("");

  const [newDealId, setNewDealId] = useState("");
  const [newSeller, setNewSeller] = useState(PROOF.seller as string);
  const [newTaskId, setNewTaskId] = useState(PROOF.a2a_task_id as string);
  const [newItem, setNewItem] = useState("10-page market-research report (English, PDF)");
  const [newAmount, setNewAmount] = useState("0.01");
  const [createError, setCreateError] = useState("");

  const [disputeReason, setDisputeReason] = useState("");
  const [disputeError, setDisputeError] = useState("");

  const [txBusy, setTxBusy] = useState("");
  const [txError, setTxError] = useState("");
  const [lastTx, setLastTx] = useState<TxInfo | null>(null);
  const [pollNote, setPollNote] = useState("");
  const pollRef = useRef(0);

  useEffect(() => {
    return () => {
      pollRef.current += 1; // stop any polling loop on unmount
    };
  }, []);

  async function refreshBalance(addr: string, client?: any) {
    try {
      const c = client || readClient();
      const bal: bigint = await c.getBalance({ address: addr });
      setBalance(formatGen(bal));
    } catch {
      setBalance(null);
    }
  }

  function walletClient(addr: string): any {
    const eth = (window as any).ethereum;
    const chain: any = {
      ...studioDevnet,
      id: CHAIN_ID,
      rpcUrls: { default: { http: [RPC] } },
    };
    return createClient({
      chain,
      endpoint: RPC,
      provider: eth,
      account: addr as `0x${string}`,
    });
  }

  async function connectWallet() {
    setWalletError("");
    setWalletBusy(true);
    try {
      const eth = (window as any).ethereum;
      if (!eth) {
        setWalletError(
          "No wallet found in this browser. Install MetaMask (or another injected wallet), then reload this page and connect. This site never asks for your private key — signing happens inside your wallet."
        );
        return;
      }
      const accounts: string[] = await eth.request({ method: "eth_requestAccounts" });
      if (!accounts || accounts.length === 0) {
        setWalletError("No account was shared by your wallet. Approve the connection request in your wallet and try again.");
        return;
      }
      const addr = accounts[0];
      const currentChain = await eth.request({ method: "eth_chainId" });
      if (currentChain !== CHAIN_ID_HEX && currentChain !== `0x${CHAIN_ID.toString(16)}`) {
        try {
          await eth.request({
            method: "wallet_switchEthereumChain",
            params: [{ chainId: CHAIN_ID_HEX }],
          });
        } catch (switchErr: any) {
          if (switchErr?.code === 4902) {
            await eth.request({
              method: "wallet_addEthereumChain",
              params: [
                {
                  chainId: CHAIN_ID_HEX,
                  chainName: "GenLayer Studio Next",
                  nativeCurrency: { name: "GEN", symbol: "GEN", decimals: 18 },
                  rpcUrls: [RPC],
                  blockExplorerUrls: [EXPLORER],
                },
              ],
            });
          } else {
            throw switchErr;
          }
        }
      }
      setChainOk(true);
      setAddress(addr);
      await refreshBalance(addr);
      eth.on?.("accountsChanged", (accs: string[]) => {
        if (!accs || accs.length === 0) {
          setAddress(null);
          setBalance(null);
        } else {
          setAddress(accs[0]);
          refreshBalance(accs[0]);
        }
      });
      eth.on?.("chainChanged", () => window.location.reload());
    } catch (err: any) {
      setWalletError(explainError(err));
    } finally {
      setWalletBusy(false);
    }
  }

  function disconnectWallet() {
    setAddress(null);
    setBalance(null);
    setChainOk(null);
    setWalletError("");
  }

  async function doLookup(id: string) {
    const trimmed = id.trim();
    if (!trimmed) {
      setLookupError("Enter a deal id, for example deal-a2a-001.");
      return;
    }
    setLookupBusy(true);
    setLookupError("");
    try {
      const found = await fetchDeal(trimmed);
      if (!found) {
        setDeal(null);
        setDealId(trimmed);
        setLookupError(`No deal with id “${trimmed}” exists on this contract yet.`);
        return;
      }
      setDeal(found);
      setDealId(trimmed);
    } catch (err: any) {
      setLookupError(
        "Could not read the contract right now: " + explainError(err)
      );
    } finally {
      setLookupBusy(false);
    }
  }

  async function pollStatus(id: string, want: (s: string) => boolean, timeoutMs: number, note: string) {
    const myPoll = ++pollRef.current;
    const deadline = Date.now() + timeoutMs;
    setPollNote(note);
    while (Date.now() < deadline) {
      if (myPoll !== pollRef.current) return false;
      try {
        const d = await fetchDeal(id);
        if (d && want(d.status)) {
          setDeal(d);
          setDealId(id);
          setPollNote("");
          return true;
        }
      } catch {
        // keep polling through transient read errors
      }
      await sleep(5000);
    }
    setPollNote("");
    return false;
  }

  function txHashOf(res: any): string {
    if (typeof res === "string") return res;
    if (res?.hash) return String(res.hash);
    if (res?.transactionHash) return String(res.transactionHash);
    return String(res);
  }

  async function runWrite(
    action: string,
    fn: string,
    args: any[],
    value: bigint | undefined,
    after: () => Promise<void>
  ) {
    setTxError("");
    setLastTx(null);
    setTxBusy(action);
    try {
      if (!address) throw new Error("Connect your wallet first.");
      const client = walletClient(address);
      // Studio Next rejects writes with a zero fee value, so estimate the
      // fee for this exact call first and attach it (same as the e2e test).
      const fees = await client.estimateTransactionFeesForWrite({
        address: CONTRACT,
        functionName: fn,
        args,
        ...(value !== undefined ? { value } : {}),
      });
      const res = await client.writeContract({
        address: CONTRACT,
        functionName: fn,
        args,
        ...(value !== undefined ? { value } : {}),
        fees: {
          distribution: fees.distribution,
          messageAllocations: fees.messageAllocations,
          feeValue: fees.feeValue,
        },
      });
      const hash = txHashOf(res);
      setLastTx({ action, hash });
      await after();
      await refreshBalance(address, client);
    } catch (err: any) {
      setTxError(explainError(err));
    } finally {
      setTxBusy("");
    }
  }

  function validateNewDeal(): string | null {
    if (!/^[A-Za-z0-9_:-]{1,64}$/.test(newDealId.trim())) {
      return "Deal id must be 1–64 characters of letters, numbers, _ : or -.";
    }
    if (!isAddress(newSeller)) return "Seller must be a 0x address (40 hex characters).";
    if (!newTaskId.trim() || newTaskId.trim().length > 64) {
      return "A2A task id must be 1–64 characters.";
    }
    if (!newItem.trim() || newItem.trim().length > 1000) {
      return "Item must be 1–1000 characters.";
    }
    const wei = parseGenToWei(newAmount);
    if (wei === null || wei <= BigInt(0)) {
      return "Amount must be a decimal GEN value greater than 0 (up to 18 decimals).";
    }
    return null;
  }

  async function createDeal() {
    const problem = validateNewDeal();
    if (problem) {
      setCreateError(problem);
      return;
    }
    setCreateError("");
    const id = newDealId.trim();
    const wei = parseGenToWei(newAmount)!;
    await runWrite("create_deal", "create_deal", [id, newSeller.trim(), newTaskId.trim(), newItem.trim(), newAmount.trim()], wei, async () => {
      const appeared = await pollStatus(
        id,
        (s) => s === "created",
        120000,
        "Waiting for the deal to appear on-chain…"
      );
      if (!appeared) {
        setTxError(
          "The transaction was sent but the deal has not appeared yet. Wait a moment, then use “Look up a deal” with the same id."
        );
      }
    });
  }

  const isBuyer = !!address && !!deal?.buyer && address.toLowerCase() === deal.buyer.toLowerCase();
  const confirmGate = !deal
    ? "Look up a deal first."
    : deal.status !== "created"
      ? `This deal is “${deal.status}” — only a deal awaiting delivery can be confirmed.`
      : !address
        ? "Connect your wallet first — only the buyer can confirm delivery."
        : !isBuyer
          ? `Only the buyer (${deal.buyer}) can confirm delivery. You are connected as ${address}.`
          : "";
  const disputeGate = !deal
    ? "Look up a deal first."
    : deal.status !== "created"
      ? `This deal is “${deal.status}” — only a deal awaiting delivery can be disputed.`
      : !address
        ? "Connect your wallet first — only the buyer can dispute."
        : !isBuyer
          ? `Only the buyer (${deal.buyer}) can dispute this deal. You are connected as ${address}.`
          : "";
  const adjudicateGate = !deal
    ? "Look up a deal first."
    : deal.status !== "disputed"
      ? `This deal is “${deal.status}” — only a disputed deal can go to the court.`
      : !address
        ? "Connect your wallet first. Anyone may call adjudicate — the court, not you, decides the verdict."
        : "";

  async function confirmDelivery() {
    if (!dealId || !deal) return;
    await runWrite("confirm_delivery", "confirm_delivery", [dealId], undefined, async () => {
      const ok = await pollStatus(
        dealId,
        (s) => s === "delivered",
        120000,
        "Waiting for the delivery confirmation to land on-chain…"
      );
      if (!ok) setTxError("Sent, but the status has not changed yet — look the deal up again in a moment.");
    });
  }

  async function disputeDeal() {
    if (!dealId || !deal) return;
    const reason = disputeReason.trim();
    if (!reason || reason.length > 1000) {
      setDisputeError("Give a reason of 1–1000 characters — this is the evidence the court will read.");
      return;
    }
    setDisputeError("");
    await runWrite("dispute", "dispute", [dealId, reason], undefined, async () => {
      const ok = await pollStatus(
        dealId,
        (s) => s === "disputed",
        120000,
        "Waiting for the dispute to land on-chain…"
      );
      if (!ok) setTxError("Sent, but the status has not changed yet — look the deal up again in a moment.");
    });
  }

  async function adjudicateDeal() {
    if (!dealId || !deal) return;
    await runWrite("adjudicate", "adjudicate", [dealId], undefined, async () => {
      const ok = await pollStatus(
        dealId,
        (s) => s.startsWith("resolved"),
        300000,
        "The Internet Court is deciding — the on-chain LLM judge reads the deal and the dispute evidence, and the validators must agree. This usually takes 1–3 minutes; keep this tab open."
      );
      if (!ok) {
        setTxError(
          "The court is still deciding. The transaction was sent — look the deal up again in a minute or two to see the verdict."
        );
      }
    });
  }

  return (
    <section id="try-live">
      <div className="section-head">
        <span className="eyebrow">Interactive · Studio Next testnet</span>
        <h2>Try the contract live</h2>
        <p className="lead pg-intro">
          The escrow above is not just a demo — it is the live contract, and you can
          use every method from this page. Reads are free and need no wallet. Writes
          need your own wallet with test GEN on Studio Next (chain 61997). No private
          key is ever asked for or handled here — signing happens inside your wallet.
        </p>
      </div>

      <div className="card">
        <div className="label">1 · Connect wallet</div>
        {address ? (
          <div className="wallet-panel">
            <div className="wallet-row">
              <span className="k">Connected</span>
              <span className="v mono">{address}</span>
            </div>
            <div className="wallet-row">
              <span className="k">Balance</span>
              <span className="v balance">{balance === null ? "…" : `${balance} GEN`}</span>
            </div>
            <div className="wallet-row">
              <span className="k">Network</span>
              <span className="v">Studio Next (61997){chainOk ? " · test GEN" : ""}</span>
            </div>
            <div style={{ marginTop: 14 }}>
              <button className="secondary" onClick={disconnectWallet}>Disconnect</button>
            </div>
          </div>
        ) : (
          <>
            <p>
              Connect MetaMask (or another injected wallet) on Studio Next to create
              deals, confirm, dispute and call the court. Your wallet will ask you
              to switch to — or add — chain 61997.
            </p>
            <button onClick={connectWallet} disabled={walletBusy}>
              {walletBusy ? "Connecting…" : "Connect wallet"}
            </button>
            {walletError && <p className="error">{walletError}</p>}
            <p className="hint">
              No wallet yet? Install{" "}
              <a href="https://metamask.io/" target="_blank" rel="noopener">MetaMask</a>,
              create an account, then come back and connect. Test GEN: Studio Next
              has no public faucet — the demo wallet was funded with the{" "}
              <code>sim_fundAccount</code> RPC method. If you run your own Studio,
              fund your address the same way; otherwise you can still look up any
              deal and read the contract without a wallet.
            </p>
          </>
        )}
      </div>

      <div className="card">
        <div className="label">2 · Look up a deal</div>
        <p>Read any deal straight from the contract — buyer, seller, A2A task, item, amount, status, dispute reason, verdict and outcome.</p>
        <div className="form-row">
          <input
            value={lookupId}
            onChange={(e) => setLookupId(e.target.value)}
            placeholder="deal-a2a-001"
            aria-label="Deal id to look up"
          />
          <button onClick={() => doLookup(lookupId)} disabled={lookupBusy}>
            {lookupBusy ? "Reading…" : "Look up"}
          </button>
          <button className="secondary" onClick={() => doLookup("deal-a2a-001")}>deal-a2a-001</button>
          <button className="secondary" onClick={() => doLookup("deal-a2a-002")}>deal-a2a-002</button>
        </div>
        {lookupError && <p className="error">{lookupError}</p>}
        {deal && dealId && (
          <div className="deal-box">
            <div className="deal-head">
              <h3>{deal.item || dealId}</h3>
              <span className={`status ${deal.status}`}>{deal.status}</span>
            </div>
            <div className="meta-grid">
              <div className="meta">
                <div className="k">Deal id</div>
                <div className="v mono">{dealId}</div>
              </div>
              <div className="meta">
                <div className="k">Amount held in escrow</div>
                <div className="v"><b>{deal.amount} GEN</b></div>
              </div>
              <div className="meta">
                <div className="k">Outcome</div>
                <div className="v"><b>{deal.outcome || "—"}</b></div>
              </div>
              <div className="meta">
                <div className="k">Buyer</div>
                <div className="v mono">{deal.buyer || "—"}</div>
              </div>
              <div className="meta">
                <div className="k">Seller</div>
                <div className="v mono">{deal.seller || "—"}</div>
              </div>
              <div className="meta">
                <div className="k">A2A task</div>
                <div className="v mono">{deal.a2a_task_id || "—"}</div>
              </div>
            </div>
            {deal.dispute_reason && (
              <p><b>Dispute:</b> {deal.dispute_reason}</p>
            )}
            {deal.verdict && (
              <>
                <p><b>Court verdict:</b></p>
                <blockquote>{deal.verdict}</blockquote>
              </>
            )}
          </div>
        )}
      </div>

      <div className="card">
        <div className="label">3 · Create a deal (escrow a payment)</div>
        <p>
          You are the buyer. The GEN you send is locked in the escrow until delivery
          is confirmed or the court decides. The amount you type must match exactly
          the GEN your wallet sends — the contract checks this.
        </p>
        <div className="form-grid">
          <label>
            Deal id
            <input value={newDealId} onChange={(e) => setNewDealId(e.target.value)} placeholder="e.g. deal-try-001" />
          </label>
          <label>
            Seller address (0x…)
            <input value={newSeller} onChange={(e) => setNewSeller(e.target.value)} placeholder="0x…" />
          </label>
          <label>
            A2A task id
            <input value={newTaskId} onChange={(e) => setNewTaskId(e.target.value)} placeholder="A2A task id" />
          </label>
          <label>
            Amount (GEN)
            <input value={newAmount} onChange={(e) => setNewAmount(e.target.value)} placeholder="0.01" inputMode="decimal" />
          </label>
          <label className="wide">
            Item / service promised
            <input value={newItem} onChange={(e) => setNewItem(e.target.value)} placeholder="What the seller must deliver" />
          </label>
        </div>
        {createError && <p className="error">{createError}</p>}
        <button onClick={createDeal} disabled={txBusy !== "" || !address}>
          {txBusy === "create_deal" ? "Sending…" : "Create deal — escrow payment"}
        </button>
        {!address && <p className="hint">Connect your wallet first to create a deal.</p>}
      </div>

      <div className="card">
        <div className="label">4 · Confirm, dispute, or call the court</div>
        <p>
          These act on the deal you looked up above. The contract enforces who may
          call what: only the buyer can confirm delivery or dispute; anyone may
          call <code>adjudicate</code> once a deal is disputed — the on-chain court
          (LLM judge) then decides refund vs release, which takes some time.
        </p>
        <div className="action-row">
          <button onClick={confirmDelivery} disabled={txBusy !== "" || !!confirmGate}>
            {txBusy === "confirm_delivery" ? "Sending…" : "Confirm delivery"}
          </button>
          {confirmGate && <span className="hint">{confirmGate}</span>}
        </div>
        <div className="action-row">
          <input
            value={disputeReason}
            onChange={(e) => setDisputeReason(e.target.value)}
            placeholder="Dispute reason — the evidence the court will read (1–1000 chars)"
            aria-label="Dispute reason"
          />
          <button onClick={disputeDeal} disabled={txBusy !== "" || !!disputeGate}>
            {txBusy === "dispute" ? "Sending…" : "Dispute this deal"}
          </button>
        </div>
        {disputeError && <p className="error">{disputeError}</p>}
        {disputeGate && <p className="hint">{disputeGate}</p>}
        <div className="action-row">
          <button onClick={adjudicateDeal} disabled={txBusy !== "" || !!adjudicateGate}>
            {txBusy === "adjudicate" ? "Court deciding…" : "Adjudicate — ask the Internet Court"}
          </button>
          {adjudicateGate && <span className="hint">{adjudicateGate}</span>}
        </div>
        <p className="hint">
          Adjudication runs the Internet Court on-chain: the judge reads the agreed
          deal terms and your dispute evidence, and the validators must agree on the
          verdict. Expect 1–3 minutes before the deal shows{" "}
          <code>resolved_refund</code> or <code>resolved_release</code>. A verdict is
          final — there is no appeal.
        </p>
      </div>

      {(lastTx || txError || pollNote) && (
        <div className="card">
          <div className="label">Last transaction</div>
          {lastTx && (
            <p>
              <b>{lastTx.action}</b> sent — tx:{" "}
              <a className="mono" href={`${EXPLORER}/tx/${lastTx.hash}`} target="_blank" rel="noopener">
                {short(lastTx.hash)}
              </a>
            </p>
          )}
          {pollNote && <p className="poll-note">{pollNote}</p>}
          {txError && <p className="error">{txError}</p>}
          {!txError && lastTx && !pollNote && (
            <p className="ok">Done — the deal status above is refreshed from the contract.</p>
          )}
        </div>
      )}
    </section>
  );
}
