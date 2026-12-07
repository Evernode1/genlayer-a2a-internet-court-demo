# Tests

Three suites, one entry point:

```bash
# from the repo root, with the venv active:
python3 -m venv .venv
.venv/bin/pip install -r tests/requirements.txt

npm test            # everything: contract + A2A + snapshot + frontend smoke
```

| Suite | Runner | What it proves | Count |
|---|---|---|---|
| `tests/direct/` | `gltest` (GenLayer direct VM) | `A2ACourtEscrow` behaviour in-process: create/confirm/dispute/adjudicate, all revert paths, both verdict directions, unknown-deal views. The court's LLM is mocked (`vm.mock_llm`) so verdicts are deterministic. | 18 |
| `tests/a2a/` | `pytest` | Real A2A JSON-RPC between the two agents on localhost: agent-card discovery, the 0.08 → 0.05 GEN negotiation, and the below-floor hold at 0.05 GEN. | 3 |
| `tests/test_proof_snapshot.py` | `pytest` | The values the frontend embeds match the verified on-chain proof, and `site/src/data/proof.json` is identical to `ONCHAIN_PROOF.json`. | 4 |
| `tests/frontend/smoke.mjs` | `node` | The built static site (`site/out/index.html`) contains the contract address, both deal ids + final states, the verdict text, the A2A task id, the demo video and the partner links. Run after `npm run build` in `site/`. | 12 checks |

Total: **25 pytest/gltest tests + 12 frontend smoke checks.**

## Notes

- `gltest` needs `gltest.config.yaml` (repo root). It pins `sdk_version="v0.2.16"`
  in the direct tests: genvm v0.3.0-rc* releases ship no
  `genvm-universal.tar.xz` asset, so gltest cannot use "latest"; v0.2.16 is
  the newest 0.2.x release with the universal tarball, and it contains the
  py-genlayer runner pinned by the contract's `Depends` header. The runner
  is downloaded once and cached under `~/.cache/genlayer` (or the
  `genlayer-test` cache dir).
- Direct-mode tests run the contract in-process with mocked LLM verdicts.
  Nothing touches the live Studio Next contract, and no wallet or test GEN
  is needed. The live contract is covered separately by the read-back in
  `ONCHAIN_PROOF.md` and the frontend's live reads.
- The A2A tests bind `127.0.0.1:18081` (scratch port) and terminate the
  seller afterwards.
