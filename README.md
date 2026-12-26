# Cobalt Fee Check: auditable receipt arithmetic
**Cobalt Fee Check — Knolo challenge #294, Lane 3.** Released under the Apache License, Version 2.0 (see [LICENSE](LICENSE)). The human entrant authorized publication; an OpenAI AI coding agent produced and tested the original code on their behalf. Worked examples are synthetic unless explicitly identified as official documentation examples.

## Problem
Many data pipelines treat a transaction's gas limit, maximum gas price, or incomplete receipt as its actual fee. Others erase the cost of failed transactions or silently convert using prices observed later. Cobalt Fee Check teaches an agent to withhold unsupported totals rather than present an attractive but incorrect number.

The pack uses a narrow EVM-style receipt schema, integer fee arithmetic and decimal fiat conversion, explicit unit labels, explicit additional-fee treatment, duplicate isolation, status checks, and an illustrative 3600-second maximum quote age. It does not retrieve real wallets, parse arbitrary chain formats, or estimate investment returns. A real application must independently authenticate the source record, chain and fee schema. A Knolo receipt establishes integrity of retrieved evidence, not validity of a financial claim.

## Before and after
| Input | Unsafe shortcut | Verified method |
| --- | --- | --- |
| 21000 gas × 2,000,000,000 wei/gas | Substitute max gas price or fee cap | 42,000,000,000,000 wei exact execution fee |
| Separate 6,000,000,000,000 wei fee | Ignore or add reported total twice | 48,000,000,000,000 wei (0.000048 ETH) |
| Contemporaneous $2500/ETH | Round wei early | $0.12, exact arithmetic |
| Failed transaction with 21,000 gas used | Record zero | 42,000,000,000,000 wei charged under fixture schema |
| Additional fee unknown | Substitute zero | Execution subtotal only; all-in withheld |
| Price later/stale/zero/malformed | Publish converted amount | Native total stays complete; USD withheld |
| Repeated transaction ID | Count twice | Quarantine both conflicting records |

## Reproduce
Prerequisites: Python 3.11+, Node 20+, Linux with libseccomp.so.2. Dependency installation requires public npm once; replay itself is offline. No API account or API key. Use a disposable working directory:
```sh
npm ci --ignore-scripts --no-audit --no-fund
cd pack
python -m unittest -v
python reconcile.py fixture.json
cd ..
python replay.py
```
The replay process uses an empty HOME, sanitized environment and enforced Linux seccomp deny rules for socket, connect, sendto, and sendmsg. A concrete network-block test must print EPERM. The script refuses to overwrite replay-output. Run from a fresh copy or rename that directory.
It creates a publisher image using @knolo/box, exports only skills with no findings, verifies the image, mounts it into an independent receiver, searches the mounted image through real MCP stdio, exports four portable receipts, verifies/cites them with @knolo/cli, and tests both tampered image and valid receipt swapped between questions. The binding script is an application-level check, **not** a substitute for official receipt verification, and requires expected pack/query/top object determined independently from the known case. No memory/transcripts and no --allow-private.

## Verified artifacts
The image is exactly reproduced across two separate builds at SHA-256:
`d26177d779fdf2dce5e487cc407c970a56ef256dc11a5a389f8cd8c3700ba270`.
State root: `sha256-e500ae175d0417f55510991a1cacac683ddcb0d9b47c6fb8ca6e9e62207b63b1`.

CLI 6.2.13, Box 0.1.4, MCP 0.2.6, Core 6.2.7. Exact transitive dependency lockfile included.
Four query receipts and citations correspond to worked arithmetic, gas cap vs used/failed status, verification procedure, and source lineage. One nonsensical query returned zero hits. The tampered image was refused; a cryptographically valid receipt for a different question was rejected by the separate binding step. Forty regression tests passed (19 core, 12 adapter, 9 decision-rule bindings), including large integer precision and malformed quote/record types. An independently written Fraction oracle matched all 20,000 generated valid cases.

Verify shipped receipts locally without new retrieval:
```sh
for topic in fee failure procedure source; do
  ./node_modules/.bin/knolo receipt verify evidence/"$topic".receipt.json --pack evidence/skills.v5
  ./node_modules/.bin/knolo receipt cite evidence/"$topic".receipt.json --pack evidence/skills.v5
  python binding.py evidence/"$topic".receipt.json evidence/"$topic".cite.json evidence/"$topic".expected.json
done
```

## Source provenance
- Knolo challenge: https://github.com/HiveForensics-AI/knolo-core/issues/294
- Knolo upstream reviewed at commit 386962ea771253944ed2f33ac99b098270770d76, Apache-2.0: https://github.com/HiveForensics-AI/knolo-core/tree/386962ea771253944ed2f33ac99b098270770d76
- EIP-1559: https://eips.ethereum.org/EIPS/eip-1559
- Ethereum JSON-RPC transaction receipt documentation: https://ethereum.org/en/developers/docs/apis/json-rpc/#eth_gettransactionreceipt

Original code and synthetic receipts are included; no copied competitor implementations.

## Optional reviewer demo
Open `demo.html` locally for eight synthetic cases. The separate BigInt arithmetic test passed eight out of eight, but browser rendering was not tested. No network or third-party assets. The Python and actual MCP receipt workflow above are the normative reproducible evidence.

Independent oracle reproduction: `python evidence/independent-oracle.py` (rewrites its own QA_ORACLE.json only).

## Supplemental official documentation example
`evidence/DOCUMENTED_EXAMPLE.json` extracts only factual gas fields from the official Ethereum JSON-RPC documentation's example (not a chain-verified transaction). It establishes an execution subtotal of 1,125,677,563,639,200 wei and withholds an all-in total and USD valuation. The source and independently computed Fraction are included, not a purported verified real transaction.
To reproduce from the evidence folder: `cd evidence && python documented_example.py`. The interactive arithmetic self-test is `node evidence/demo_selftest.js`; it does not render the HTML.

## Offline receipt adapter
The Python adapter accepts a saved raw Ethereum JSON-RPC transaction receipt, an envelope with a `result`, or a list of either. It never queries a node. Explicit caller-supplied mainnet chain ID 1 is required; that declaration does not authenticate the source or verify chain membership. Only transaction types 0, 1 and 2, strict lowercase hexadecimal JSON-RPC quantities (no leading zeroes, 256-bit maximum), canonical 32-byte transaction hashes, and status 0 or 1 are supported. Pending/error envelopes, absent fields, malformed amounts, invalid status, unsupported blob or newer transaction types, chain conflicts and duplicate hashes are rejected. Duplicate records are quarantined even if one of them is malformed. The adapter does not infer a full fee or fiat value; it reports the execution subtotal with additional-fee classification unknown, and attaches the input SHA-256. A deployment needs separately authenticated chain-specific fee and quote evidence.

```sh
python pack/eth_rpc_adapter.py pack/rpc_fixture.json --chain-id 1
```

The example fixture deliberately uses a fabricated transaction hash combined with the factual gas fields in the official documentation example. It is not a real transaction and must never be treated as on-chain proof. Its result exactly matches the documented subtotal while withholding total and USD. Twelve adapter tests augment the nineteen core tests; `evidence/python-tests-v4-core.txt` records all 31 core and adapter results. The separate nine rule-binding tests are in `evidence/rule-binding-tests.txt`.

A second independent decision audit validates 8,000/8,000 synthetic cases across 16 predeclared categories, including abstentions. In this deliberately balanced synthetic set, an illustrative unsafe always-number approach would imply a complete answer in 7,000 cases where completeness is not justified. This is not a real-world error rate, measured competitor performance, or prediction of effectiveness. Source and detailed results are included. Reproduce in the evidence directory:
```sh
cd evidence
python adversarial_decision_audit.py
```

## v4: strict ingestion and frozen, applicable rule evidence
The core CLI now rejects duplicate object keys (including nested quote keys), nonstandard JSON constants and non-array snapshots before returning any financial amounts. A duplicate-key CLI regression explicitly verifies nonzero exit and empty stdout. These ingestion guards are code-level hardening, not additional claims about Knolo.

The offline replay no longer generates an expected object from the returned hit. It reads four **unchanged archived v3** expected-reference files before building or searching. The fresh image must match their shared byte digest, each query must match the frozen text, its top object must equal the frozen object ID, and the fresh stateRoot and portable receipt must match that reference. A valid same-image receipt checked against a wrong frozen object now fails, separately from wrong-question and damaged-image controls. The original source skill and published evidence bytes have not changed. `evidence/FROZEN_V3_REFERENCES.sha256` records the fixed reference digests; `evidence/release-v4-retest.log` records actual offline replay.

`rule_decisions.py` maps reconciliation decisions to explicit applicable knowledge statements, their frozen top-object IDs, pack pins and citation bundle digests; those citations independently bind to the archived receipts. Full, native-only, subtotal-only and hold decisions are distinguished. A malformed record not corresponding to a documented rule remains an explicitly unmapped code guard, rather than receiving unrelated evidence. The binding is source provenance only: no receipt establishes authenticity of the underlying transaction or correctness of the decision on its own. Run official receipt verification first to establish integrity, then examine the separately tested decision mapping.
```sh
python -m unittest -v test_rule_decisions.py
python rule_decisions.py evidence/fixture-result.json
```
Nine decision-rule tests pass. The independent 20,000-case arithmetic oracle and the 8,000-case decision oracle were repeated on the updated core, with all cases matching. Their prior v3 results are preserved alongside the v4 reruns. This is the v4 release; only the ingestion/test/replay and explicit rule-mapping layers changed, not the knowledge image pin.
