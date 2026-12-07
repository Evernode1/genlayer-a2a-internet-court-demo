"""Sign + broadcast a GenLayer tx with the local demo wallet.

Reads a TX JSON file ({"to","data","value"}) — the ---TX--- block produced by
build_deploy.mjs / build_call.mjs — signs it with the private key from the
local demo keyfile and broadcasts it to Studio Next.

GenLayer gotchas (proven, do not "fix"):
  * eth_estimateGas accepts ONLY 1 param — use
    w3.manager.request_blocking("eth_estimateGas", [txobj]).
  * Gas price is 0 on this testnet.
  * Send a LEGACY tx with NO "type" field.
  * Tx goes to the consensus contract 0xb7278A61aa25c888815aFC32Ad3cC52fF24fE575,
    not directly to the intelligent contract.
  * Chain id 61997 (Studio Next).

Usage:
  DEMO_KEYFILE=~/.internet-court-demo/demo_wallet.json python3 sign_broadcast.py <txfile> [outfile]

The keyfile is JSON {"address": "0x...", "private_key": "0x..."}, chmod 600.
It is NEVER committed, NEVER printed, NEVER put in any repo file.
"""
import json
import os
import sys

from web3 import Web3

RPC = "https://studio-next.genlayer.com/api"
CHAIN_ID = 61997

TXFILE = sys.argv[1] if len(sys.argv) > 1 else "/tmp/genlayer_tx.json"
OUTFILE = sys.argv[2] if len(sys.argv) > 2 else "/tmp/genlayer_broadcast_result.json"
KEYFILE = os.environ.get("DEMO_KEYFILE", os.path.expanduser("~/.internet-court-demo/demo_wallet.json"))


def main():
    with open(KEYFILE) as f:
        key = json.load(f)
    private_key = key["private_key"]
    w3 = Web3(Web3.HTTPProvider(RPC))
    acct = w3.eth.account.from_key(private_key)
    sender = acct.address
    print("sender:", sender)

    txj = json.load(open(TXFILE))
    nonce = w3.eth.get_transaction_count(sender, "latest")
    print("nonce:", nonce)
    txobj = {"to": txj["to"], "from": sender, "data": txj["data"], "value": int(txj["value"])}
    est = w3.manager.request_blocking("eth_estimateGas", [txobj])
    est = int(est, 16) if isinstance(est, str) else int(est)
    print("gas estimate:", est)
    gas = int(est * 1.2)
    print("gas limit (x1.2):", gas)
    tx = {
        "to": txj["to"],
        "data": txj["data"],
        "value": int(txj["value"]),
        "gas": gas,
        "gasPrice": 0,
        "nonce": nonce,
        "chainId": CHAIN_ID,
    }
    signed = acct.sign_transaction(tx)
    txhash = w3.eth.send_raw_transaction(signed.raw_transaction)
    print("TX HASH:", txhash.hex())
    json.dump({"txHash": txhash.hex(), "nonce": nonce, "gas": gas}, open(OUTFILE, "w"), indent=2)
    print("wrote", OUTFILE)


if __name__ == "__main__":
    main()
