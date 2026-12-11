# Phase 7 option A integration plan

Execution brief: [Phase 7 implementation brief](phase_7_implementation_brief.md). It specifies the isolated candidate files, shared interface, directed checks, two-pass review and handoff boundary.

Option A is approved as the first integration candidate. It uses four spatial accumulator contexts, six 12-byte activation banks and one 72-byte dense weight buffer. The six activation banks hold four active columns and two columns for prefetch. Each of the four PEs keeps four 32-bit sums and shares its existing adder across those sums. The study used directly selectable accumulator banks and the existing registered-product boundary. That organization is the starting point for integration at 25 MHz in the 8×2 footprint. [Contract](project_contract.md#sliding-window-activation-reuse-and-prefetch-r27) · [A/B/D evaluation](phase_7_abd_evaluation.md)

## Approved protocol decisions

| Decision | Behavior to specify | Status |
|---|---|---|
| 1. Busy-time activation acceptance | When a horizontal refill is eligible, `LOAD_ACT` can handshake during `COMPUTE` and `DRAIN` until the two free banks hold 24 bytes. Other commands see `ready=0` during those states. | Closed by user approval on December 8, 2026. RTL verification pending. |
| 2. Refill framing and window advance | `COMPUTE` data bit 3 selects a 24-byte horizontal refill with automatic rotation after drain and refill completion. A clear bit requires a fresh 48-byte patch after drain. | Closed by user approval on December 8, 2026. RTL verification pending. |

Option A has a single weight buffer. Its weight replacement follows the approved R24 behavior, including immediate invalidation on accepted `110` and a complete 72-byte reload before a compute can use the replacement. The inactive-weight handoff decision belongs to C/D. Candidate `COMPUTE` and `READ_RESULT` use the approved R25 fields, with context IDs 0–3 valid for A. Dense loads include zero values, and `101` and `111` are reserved. [Contract decisions](project_contract.md#8-decision-ledger-and-continuation)

### Approved busy-time acceptance

Keep `busy` high through the existing compute and drain interval. While a horizontal refill is eligible and has space, assert `ready` for a presented `LOAD_ACT` opcode. Count each byte only on a rising `valid && ready` edge. During that interval, all other opcodes see `ready=0`. When the 24th byte lands, backpressure further busy-time loads. The host presents opcode and data before sampling `ready` and advances its byte count only after acceptance. Reset aborts compute and refill. Deselection suppresses command acceptance while accepted compute drains, matching the baseline wrapper policy.

If an eligible refill has accepted 23 bytes, the next accepted `LOAD_ACT` writes byte 24 into a free bank while the MACs continue. A further `LOAD_ACT` presented during the same busy interval sees `ready=0`. The host can observe `busy=1` and `ready=1` together and samples `ready` for the opcode it presents.

### Approved refill framing and rotation

Use bit 3 of A's `COMPUTE` data byte to declare whether the host will reuse the current patch after this computation. Bits `[2:0]` still carry the context ID. Bits `[7:4]` remain reserved for `COMPUTE`. The flag applies to the computation that follows the current one. The host sets it only for a two-column advance in the same row, batch and input-channel chunk.

With bit 3 set, accept up to 24 refill bytes into the two free banks. If the MAC finishes first, keep accepting the remaining refill bytes while the MAC is idle. A premature `COMPUTE` has no effect. Rotate the banks on the edge that satisfies both conditions, including when the last write and final commit happen together. The next compute can use the rotated patch on the following edge. With bit 3 clear, mark the activation patch empty after drain and require a full 48-byte load for the next computation. Use this path at row, batch and input-channel chunk boundaries. The baseline and weight-reuse-only `COMPUTE` formats retain their existing reserved-bit rules.

| Refill case | Rotation edge | Earliest next `COMPUTE` edge |
|---|---|---|
| Byte 24 arrived before E37 | E37, when the last product commits | E38 |
| Byte 24 and the last product both commit at E37 | E37 | E38 |
| Only 19 bytes have arrived after E37 and the remaining five arrive on consecutive edges | E42, when byte 24 is written | E43 |

These edge counts assume the weight buffer is full and the host presents a valid context. The MAC commits its last product on E37 in every case. A late refill delays the next command without extending the current computation.

## File-level implementation

1. **Isolate A from the qualified fallback.** Use a candidate-specific top/build selection with an opt-in Cocotb target and separate artifacts. Keep the archived Phase 6 source, tests and physical outputs reproducible. Record source identities and the resolved Tiny Tapeout configuration for the candidate.
2. **Bring up the four-context dense reference.** In the candidate MAC and array, select the target sum for feedback, retain all sums across chunks and clear all contexts together. In the candidate controller, validate and capture context at E0 and preserve its association through the final commit. Support resident weight reuse, candidate `REPLACE_WEIGHT` and addressed result-byte reads. Use the weight-reuse-only reference to test these behaviors before overlapping activation writes.
3. **Add the six-bank activation store and ownership logic.** In the candidate activation buffer, provide two reads at the same row/channel offset, with the controller selecting their physical banks. Implement one byte write per accepted load, protect active banks and track completion of both free banks. Implement the approved refill and full-patch transitions in the candidate controller, including row, batch and chunk boundaries. Rotate only after drain and complete refill. Keep operand addressing and pin timing checks at their normal top-level entry points.
4. **Verify behavior in Phase 7.** Extend the host driver and add candidate tests against independent tensor indexing. Check all 36 operand pairs and lane results, isolated contexts and a nonzero final commit, overlapping reads and writes, partial and late refill, full-refill backpressure, row/batch/chunk replacement, repeated rotation, weight reuse and reload, reserved opcodes, addressed readout, reset and deselection. Check `valid`, `ready` and `busy` at the accepting edge. Run the existing dense suites and capture separate XML evidence. Review the candidate RTL, test independence and build selection before physical implementation.
5. **Build early and qualify in Phase 8.** Run the first A physical build once the directed integration checks pass. Measure edge counts and compare them with the Phase 7 schedule using the approved protocol. Complete the full directed and at least 1,000 seeded convolution cases, then check nine-corner setup and hold, feedback-path coverage, electrical rules, routing, DRC, LVS, gate-level simulation and Tiny Tapeout precheck. Update the area and latency comparison from the integrated evidence. Phase 9 owns release selection and packaging.

Both option A protocol decisions are closed. Implementation and verification are pending. The baseline compute reference is E0 acceptance, E1–E36 issue and E2–E37 accumulation. A must prove that schedule under the approved prefetch rules. Any proposed change to the approved compute timing requires a separate decision supported by evidence.
