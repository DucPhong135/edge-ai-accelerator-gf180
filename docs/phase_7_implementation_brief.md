# Phase 7 implementation brief — Option A integration

Implement option A: four spatial accumulator contexts, six 12-byte activation banks, one 72-byte dense weight buffer, and the existing four signed MACs. Integrate resident weight reuse, two-column activation reuse and concurrent activation prefetch. Stop after the Phase 7 handoff; Phase 8 owns full candidate qualification and comparison, and Phase 9 owns release selection and packaging.

Authority: [revision 7 contract](project_contract.md), [approved option A protocol and timing](phase_7_option_a_plan.md), [implementation plan](implementation_plan.md), and [baseline handoff](verification_report.md). The two option A protocol decisions are closed. Implementation, functional verification and integrated physical verification remain pending. This brief does not authorize a change to approved behavior.

## Preparation and baseline preservation

Read `AGENTS.md` and the documents above. Inspect Git status, the baseline controller, MACs, operand buffers, wrapper, host driver, independent golden model and Makefile before editing. Record actual tool versions and source hashes. Preserve unrelated working-tree changes.

The preparation revision is `9b7c4c5441c83268b3e53596b471a4e92a3e2ab5`; the working tree contains uncommitted implementation and study files. HEAD alone does not identify the qualified design. Verify the preserved `.toolchain/baseline-qualified-r14.tar.gz` archive against SHA256 `75084b321f7c9e0408ce38716e81de49730b4807fb7594d736bc2cd6acb0ebc7` before candidate changes. Preserve `runs/phase6-qualified-r14/` and its matching evidence.

Keep the default baseline RTL, gate-level path and official provider configuration reproducible. Candidate sources, tests, build directories and physical configuration must be selected explicitly. Do not overwrite baseline netlists or layout outputs.

## Hardware and shared interface

Use four directly selectable INT32 sums per PE, one existing adder per PE and one signed INT16 product register per PE. Operands remain signed INT8. Capture the compute context on acceptance and hold it through the final accumulation. Do not add MACs, context save/restore transfers or a completed-result snapshot.

Six activation banks contain one column each, with 12 bytes per column covering three rows and four channels. Four distinct banks supply the active patch; the other two receive the next columns. The controller owns counts, logical-to-physical mapping, refill eligibility and pipeline validity. The storage modules own payload only. A single weight buffer supplies two bytes per issue and retains its tile until reset, clear or explicit replacement.

The candidate top is `tt_um_edge_ai_accelerator_a`, with the baseline Tiny Tapeout ports: 8-bit `ui_in`, `uo_out`, `uio_in`, `uio_out`, `uio_oe`, and one-bit `ena`, `clk`, `rst_n`. Preserve these pin meanings:

| Signal | Meaning |
|---|---|
| `ui_in[7:0]` | Command data or one operand byte |
| `uio_in[2:0]`, `uio_in[3]` | Opcode and command valid |
| `uio_out[4]`, `[5]`, `[6]` | Ready, busy and result valid |
| `uo_out[7:0]` | Registered result byte |
| `uio_oe` | `8'h70`, matching the baseline unused-pin policy |

A command handshakes on a rising edge with `ena && valid && ready`. Present opcode and data before evaluating ready: candidate ready depends on the opcode while busy. Deselection suppresses command acceptance without pausing already accepted computation. Synchronous active-low reset aborts compute and incomplete refill, invalidates operand state and clears every context and pipeline-valid bit.

Before the two implementation agents start, give both this same pin specification, command table, packing rules, lane order and edge schedule. Record any internal module port list shared by independently authored harnesses before either agent relies on it. Internal naming and wiring may be resolved mechanically without changing the external interface.

## Command and operand rules

| Opcode | Candidate behavior |
|---|---|
| `000 CLEAR` | In idle, clear all sixteen sums, invalidate both operand stores, discard refill ownership and rewind addressing. |
| `001 LOAD_ACT` | Write one byte using the pre-edge count into a full-patch load or eligible refill. Never overwrite an active bank during computation. |
| `010 LOAD_WEIGHT` | Idle dense write, including zero bytes, until the 72-byte tile is full. Reject excess writes without wrapping. |
| `011 COMPUTE` | Data `[2:0]` selects context 0–3; bit 3 requests horizontal reuse for the next computation; `[7:4]` must be zero. Start only with a complete active patch and weight tile. |
| `100 READ_RESULT` | Data `[2:0]` selects context 0–3; `[6:3]` selects byte 0–15; bit 7 must be zero. Permit repeated and out-of-order reads. |
| `110 REPLACE_WEIGHT` | Idle acceptance immediately invalidates the old tile and restarts weight loading at zero. Preserve every sum and all activation state, including an incomplete refill. |
| `101`, `111` | Reserved no-ops. |

Out-of-range contexts, nonzero reserved fields and incomplete idle computes have no architectural effect. Invalid reads produce no result-valid response. Preserve the baseline idle handshake/no-op convention; full idle loads must not corrupt payload or wrap counts. Busy-time rejection instead uses ready low as specified below.

Readout lane order is `acc00`, `acc01`, `acc10`, `acc11`, four little-endian bytes per lane. A read accepted at E makes its byte and result-valid visible after E, during E to E+1. Consecutive valid reads may hold result-valid high. Select directly from the addressed context; there is no sequential read pointer in A.

Preserve the existing full-patch stream order `A[ky][x][ci]`, dimensions 3×4×4, and weight order `W[ky][kx][ci][o]`, dimensions 3×3×4×2. For the new 24-byte refill, use the same HWC convention restricted to the two new columns: `next_columns[ky][new_x][ci]`, dimensions 3×2×4, with channel innermost and left new column before right. This is the packing convention for the implementation and host tests; do not infer byte order from physical bank numbers.

At every issue, logical operands must be `A[ky][kx][ci]`, `A[ky][kx+1][ci]`, `W[ky][kx][ci][0]`, and `W[ky][kx][ci][1]`. Iterate `ky`, then `kx`, then `ci` innermost. Broadcast activations across output-channel lanes and weights across spatial lanes. There are always 36 issues and 144 MAC operations per chunk, including host-padded tails.

## Edge timing and ownership

| Edge | Required action |
|---|---|
| E0 | Accept valid compute; capture context and reuse hint. No product issue. |
| E1–E36 | Register products for iterations 0–35. |
| E2–E37 | Accumulate the preceding valid products into the captured context. |
| E37 | Commit the last products and finish the current computation. |
| E38 | Earliest following compute acceptance, if its patch and weights are ready. |

Keep busy high throughout compute and drain. With bit 3 set and refill space available, ready may be high for `LOAD_ACT` during this interval. All other busy-time opcodes see ready low, including `CLEAR`, result read and weight replacement. Reset still takes priority. At most one external byte transfers per edge; two activation reads and one weight-pair read may occur concurrently with that write.

Refill bytes go only to the two free banks. After 24 accepted bytes, further busy-time loads see ready low. Track accepted bytes, not cycles of valid. Do not rotate on early refill completion while products still depend on the active patch.

Rotate the mapping by two exactly once when both final accumulation and refill completion have occurred. Retain the two overlapping columns in place. A final write on E37 must count toward completion on that edge; checking only the old count would add an unintended cycle.

| Final refill arrival | Rotation | Earliest next compute |
|---|---|---|
| Before E37 | E37 | E38 |
| On E37 | E37 | E38 |
| Five bytes remain after E37, arriving E38–E42 | E42 | E43 |

If refill is late, busy still falls after E37. Continue accepting the missing activation bytes in idle; a premature compute is an idle no-op. Preserve the pending patch across unrelated legal idle operations according to their command rules. Do not reinterpret a pending refill as a new 48-byte load.

With bit 3 clear, invalidate the active patch after the final commit and require a fresh 48 bytes. The host uses this path at row, context-batch and input-channel chunk boundaries. Ordinary completion always retains weights and every context sum. Clear/reset invalidates counts and ownership; clearing payload registers is unnecessary when stale bytes cannot become valid.

## Pass 1 — Implementation and independent review

Use separate source and test authors with disjoint writable files. The primary agent integrates and owns documentation and physical configuration.

| Owner | Writable files and responsibility |
|---|---|
| RTL agent | New `src/option_a/project_a.v`, `controller_a.v`, `activation_buffer_a.v`, `mac_pe_a.v`, `mac_array_a.v`. Reuse the existing weight-buffer module without modifying it. Implement a weight-reuse-only bring-up mode using the same candidate hardware and bit 3 clear before testing prefetch. |
| Test agent | New `test/tb_option_a.v`, `test/host_driver_a.py`, `test/test_option_a.py`; opt-in `phase7-option-a` target in `test/Makefile`. Keep baseline test sources and the independent golden model unchanged. |
| Primary agent | Candidate-only physical configuration under `runs/phase7-option-a/`, integration, execution, evidence and handoff documentation. Preserve provider defaults. |

The candidate target must use `sim_build/option_a/` and `sim_build/option_a/results.xml`. Keep existing default, gate-level and Phase 1/2/3/5 targets working. Do not use a global source-list change to select A.

Derive expected sums from tagged logical tensors and Python signed arithmetic, independently of RTL bank/address equations. A tensor coordinate reference must determine expected operands; observed RTL addresses or bank mapping must never generate the expected result. Physical bank observations may be used separately to assert exclusive ownership.

Required directed coverage:

- Four distinct context results, context switching across chunks, retained sums, all-context clear, signed extrema, cancellation and accumulation beyond signed INT16 in both directions. Include a nonzero final product and change command data during busy to expose context capture errors.
- All four operand bytes at all 36 issues, both kernel-row transitions, every PE lane and physical bank wrap over repeated two-column rotations. Verify baseline arithmetic equivalence for bit-3-clear operation before overlapping writes.
- Concurrent issue and refill write, stalls/gaps in valid, early/E37/late refill completion, exact full-refill backpressure, one rotation only, rejected extra bytes, premature compute and next-edge acceptance.
- Full 48-byte replacement at row/batch/input-channel boundaries, different subsequent tiles, interleaved idle activation/weight loads, count limits and stale-payload rejection.
- Resident weights across contexts, replacement preserving partial/full activations and sums, immediate old-tile invalidation, incomplete replacement and reuse after all 72 bytes arrive.
- Every addressed result byte, repeated/out-of-order/consecutive reads, invalid contexts 4–7, each reserved command bit, reserved opcodes and all busy-time rejected commands.
- Reset during issue, drain and partial refill; deselection during overlap; recovery with fresh data. Verify no duplicate/late commits after reset and no writes when deselected.
- Multiple input-channel chunks including 16 chunks, partial context batches, and host padding/tails against the independent convolution oracle.

Save edge traces containing accepted opcode, external transfer destination, active/free banks, fill counts, context, issue, commit and rotation. Compare measured edge and transfer counts with the Phase 7 schedule study. Count overlapping work once in elapsed cycles; identify model assumptions separately from observed RTL behavior.

Run the candidate and all existing RTL suites under WSL `Ubuntu-22.04`. From the repository root in WSL:

```bash
set -eo pipefail
export PATH="$PWD/.toolchain/bin:$PWD/.toolchain/venv/bin:$PATH"
cd test
make -B phase7-option-a
python -m cocotb_tools.check_results sim_build/option_a/results.xml
make -B phase1-mac
python -m cocotb_tools.check_results sim_build/mac/results.xml
make -B phase2-operands
python -m cocotb_tools.check_results sim_build/operands/results.xml
make -B phase3-controller
python -m cocotb_tools.check_results sim_build/controller/results.xml
make -B phase5-dense
python -m cocotb_tools.check_results sim_build/dense/results.xml
make -B
python -m cocotb_tools.check_results results.xml
```

Check each XML, not only Make's exit status. Retain logs and actual test counts. The candidate target and paths above are deliverables, not claims that they already exist or pass.

After integration and tests, assign a third independent agent to read-only review of the complete Phase 7 diff: RTL, oracle independence, coverage, build selection and physical configuration. It must make no edits and report findings with file/line references. Resolve findings, rerun affected checks and return behavioral corrections for read-only review before closing this pass.

## Pass 2 — Comments and final verification

Make a separate comments-only pass over candidate RTL and tests. Explain context ownership through drain, why simultaneous issue and accumulation use different products, controller-owned counts, active/free bank protection, pre-edge counts versus accepted final writes, rotation eligibility, clear/reset priority and low-clock stimulus versus settled post-edge sampling. Add a short purpose comment to substantial blocks kept together.

Record the pre-comment source identity and verify the pass changed comments only. Rerun all six simulations and check all six XML files. Resolve any failure honestly; do not weaken assertions or change the oracle to match the implementation.

After directed integration verification and review, run an initial candidate physical build with the pinned official SKY flow, 8×2 footprint and 40 ns clock. Record the exact resolved source list, constraints, tool/PDK revisions, invocation, run ID and available synthesis/routing/timing/electrical results. Keep candidate artifacts separate. A failed or incomplete build remains an explicit open gate; preliminary component timing is not integrated timing evidence. Full nine-corner timing, feedback-path coverage, electrical checks, DRC/LVS, gate-level simulation, provider checks and the ≥1,000-case candidate regression belong to Phase 8 qualification.

## Handoff and stop condition

Update `docs/verification_report.md` with source revision plus dirty state and source hashes, implemented Phase 8 interface, changed files, exact commands/tool versions, seeds and actual counts, all XML/log/trace paths, review findings and dispositions, initial physical results, failures and next dependencies. Link the brief and handoff from `docs/implementation_plan.md`.

Report implementation and verification separately. Phase 7 implementation is complete when the isolated A build implements the approved protocol. Functional closure requires the directed checks, unchanged baseline regressions, independent review and comments-only verification. State the initial physical-build outcome separately and leave full candidate qualification pending until its evidence passes.

Stop after this handoff. Do not integrate B/C/D, compression, extra MACs, inactive weight prefetch, new command behavior or release selection. Do not start Phase 8 automatically. Budget, shuttle availability, provider acceptance and fabrication authorization remain separate release gates.
