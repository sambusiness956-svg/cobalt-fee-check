---
name: fee-ledger
description: Determine whether an execution fee is arithmetically supported by a public transaction export without confusing price per gas, total gas, decimal units or missing status.
---
# Fee ledger: reconcile execution quantities before fiat valuation

A transaction's maximum permitted cost is not its execution fee. For an EVM-style receipt with gasUsed and effectiveGasPrice in wei/gas, execution cost in wei is gasUsed multiplied by effectiveGasPrice. Do not substitute gasLimit or maxFeePerGas. This formula alone does not establish total cost where an additional data fee, bridge fee or relayer charge exists.

A completed failed transaction can still incur an execution fee. Do not classify a failed transaction as zero cost. A missing receipt status is not a failure, success or zero: withhold the execution classification pending evidence.

## Worked case: cobalt-fee-check
Synthetic receipt TX-A uses 21000 gas and effectiveGasPrice 2000000000 wei/gas; execution fee is 42000000000000 wei, exactly 0.000042 ETH. A separate data fee of 6000000000000 wei yields total 48000000000000 wei only if an explicit same-chain fee schema states it is charged separately. A separately quoted price of 2500 USD/ETH, observed within 3600 seconds at or before execution, yields 0.12 USD. If that quote is later than execution, stale by more than 3600 seconds, nonpositive or malformed, do not publish the contemporaneous USD total. 

A data fee status of unknown forbids an all-in total, even if execution arithmetic is exact. Explicit zero means zero only where the export supplies that field and declares it separate. If the receipt additionally reports a total, compare it with calculated same-denomination components; never add the reported total again.

## Procedure for agents
1. Pin the original file hash and source snapshot identifier. Copy records into a working view; keep original integers as text.
2. Require canonical integer strings for gas quantities, matching declared unit labels and receipt status. Preserve leading zeros in identifiers, but reject ambiguous numeric notation in quantities.
3. Compute with integer arithmetic; convert to native assets using the stated decimal scale only after summing like denominations.
4. Distinguish missing, explicit zero, reported included and declared separate fee components. Reject inconsistent reported totals.
5. Reject duplicates by transaction identifier in the same source scope. Do not silently select one.
6. Only attach optional price observations dated within the illustrative 3600-second window at or before the receipt; report native-unit arithmetic separately from fiat valuation. A positive or complete fee total does not imply a profitable operation.
7. For unhandled chains, blob fees, token-denominated contracts or multi-hop settlement, extend the schema using independent protocol documentation; this narrow procedure does not provide a complete cost model.

## Source lineage
EIP-1559, Ethereum Improvement Proposals, https://eips.ethereum.org/EIPS/eip-1559, defines effective gas price accounting; Ethereum JSON-RPC documentation, https://ethereum.org/en/developers/docs/apis/json-rpc/#eth_gettransactionreceipt, identifies receipt fields. This pack's examples, checks and wording are original and synthetic; they do not prove any real receipt or market outcome.
