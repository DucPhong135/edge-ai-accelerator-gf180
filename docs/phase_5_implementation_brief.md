# Phase 5 implementation brief — Dense functional regression

Verify the integrated single-context dense accelerator through the Tiny Tapeout pins. Compare raw signed INT32 results against an independent Python convolution reference for directed cases and at least 1,000 seeded randomized cases. Use the Phase 4 pin driver and keep the known-answer smoke test available through the default and gate-level paths. Phase 5 RTL verification can proceed while the physical runner is blocked. Phase 6 owns physical sign-off and preservation of the dense fallback. [Implementation plan](implementation_plan.md#work-phases-and-exit-evidence) · [Revision 6 acceptance criteria](project_contract.md#7-release-acceptance-and-verification) · [Phase 4 handoff](verification_report.md#phase-4-handoff--december-7-2026)

## Deliverables

| File | Responsibility |
|---|---|
| `test/golden_model.py` | Pure Python reference for 3×3 stride-1 convolution. Index logical activation and weight tensors and sum signed products using Python integers. |
| `test/test_dense.py` | Drive the integrated pins for directed timing, protocol and arithmetic cases, plus the seeded convolution sweep. Keep tensor generation, host packing and expected-result calculation independently checkable. |
| `test/host_driver.py` | Reuse the existing low-clock drive, pre-edge ready check, and settled post-edge sample. Add reusable pin helpers only where the regression needs them. |
| `test/Makefile` | Add the proposed RTL-only `phase5-dense` target with `test_dense` and an isolated build directory and XML. Preserve the existing smoke, gate-level and Phase 1–3 paths. |
| `docs/verification_report.md` | Record source identity, commands, tool versions, case counts, seeds, result paths, review findings and any unresolved failures. |

If the regression exposes an RTL defect, preserve the original failing stimulus, diagnose it against Revision 6, and make the smallest baseline fix. Rerun the affected standalone suite and the integrated regression on the fixed snapshot. Material contract or architecture changes require approval.

## Reference arithmetic and host layout

Compute expected values from logical image coordinates, kernel coordinates, and real channel indices. For output lane `(p,o)` with spatial position `p` and output channel `o`, sum each signed activation sample times its signed weight over the 3×3 kernel and all real input channels. Use the activation zero point when the sampled coordinate falls outside the image. Keep the reference in raw accumulator units. Bias, zero-point correction, requantization, and ReLU are host post-processing.

The host stimulus packs each four-input-channel chunk into 48 activation bytes and 72 weight bytes. Check activation packing in `A[ky][x][ci]` order and weight packing in `W[ky][kx][ci][o]` order. Fill out-of-image activations with the activation zero point. Fill unused input channels and unused output filters with zero weights and send complete fixed-size tiles. At the end of an odd-width row, supply the extra patch column as needed and discard the unused spatial output without joining positions from different rows. Compare every real output against the logical tensor reference. Where a test provides a defined dummy lane, check its raw bytes separately. [Approved layout and boundary rules](project_contract.md#approved-operand-layout-addressing-and-boundaries-decision-r14)

Clear once for an output group, load and compute each chunk, then read the 16 result bytes consecutively. Compare the original byte stream and the four signed values in `acc00`, `acc01`, `acc10`, `acc11` order. Produce expected bytes with Python's signed little-endian conversion. Keep the Phase 4 hand-calculated vector as an independent check on lane order, byte order and the final contribution.

## Directed regression

| Coverage | Required checks |
|---|---|
| Signed arithmetic and addressing | Exercise −128 and 127, negative and zero operands, cancellation, and sums outside the signed 16-bit range. Use asymmetric impulses across all four outputs and distinguish kernel rows, columns and channels. Include nonzero contributions on the first and final iterations. |
| Chunk retention and reuse | Check one chunk, multiple chunks and 16 chunks for 64 input channels. Compare the 16-chunk result with one full-width convolution. Run successive output groups with distinct data and an intervening CLEAR. |
| Host boundaries | Check nonzero activation-zero-point padding, an incomplete four-channel input chunk, an odd output-channel tail and an odd spatial row end. Use visible values that distinguish correct padding and tails from dropped or duplicated inputs. |
| Load and command limits | Check 48- and 72-byte capacities, extra writes to each full buffer, incomplete COMPUTE including a one-byte-short operand, and idle no-ops for dense `101`, `110` and `111`. Confirm that deasserted command valid prevents writes and reads. |
| Compute and drain | Verify E0 acceptance, E1–E36 issue and E2–E37 commit. Check busy and ready through the pins, reject commands through E37, and confirm the first next acceptance at E38. Use the Phase 3 RTL harness or RTL-only observation for internal strobes. Include a final nonzero product whose absence changes the pin result. |
| Reset and readout | Reset during issue and during DRAIN, then reload and verify a fresh group. Check consecutive read-valid cycles, gaps, little-endian order, and no response to read 17. Exercise read-position reset on CLEAR, reset and normal compute completion. |

Use `HostDriver.step` for checks that require specific pre-edge and post-edge states. `HostDriver.command` waits until ready, so use it only when retry-until-accepted is the intended behavior. Keep functional timing checks on the public pins usable with the synthesized netlist and record RTL-only checks separately. [Baseline cycle and readout rules](project_contract.md#approved-direct-readout-and-controller-timing-r16r17)

## Random sweep and failure replay

Use a fixed master seed and a reproducible mapping from case index to stimulus. Count one case when a complete output group has been compared against the oracle, including every valid lane. Report the count of completed comparisons separately from directed tests and internal chunks. Vary signed operand values, channel counts, chunk counts, padding and spatial starting positions. Keep the directed boundary cases explicit so coverage does not depend on sampling luck.

Proposed local controls are `DENSE_SEED`, `DENSE_CASES` and `DENSE_CASE_INDEX`. Make single-case replay regenerate the same tensors as the full sweep. On failure save the seed, case index, logical tensors or exact packed bytes, dimensions, zero point, first mismatching edge or byte, and expected and observed results under the Phase 5 build directory. Keep any waveform from the failing run and show the replay command in the failure output. A reduced count or replay is for diagnosis. Closure requires at least 1,000 completed cases in a full passing sweep.

## Run, review and handoff

Run the proposed Phase 5 target and all existing RTL regressions from the repository root in WSL. Keep the standard smoke target available for routine and gate-level checks. When a mapped netlist becomes available, use the provider's gate-level path for physical verification in Phase 6.

```bash
set -eo pipefail
export PATH="$PWD/.toolchain/bin:$PWD/.toolchain/venv/bin:$PATH"
cd test
make -B phase5-dense
python -m cocotb_tools.check_results sim_build/dense/results.xml
make -B
python -m cocotb_tools.check_results results.xml
make -B phase1-mac
python -m cocotb_tools.check_results sim_build/mac/results.xml
make -B phase2-operands
python -m cocotb_tools.check_results sim_build/operands/results.xml
make -B phase3-controller
python -m cocotb_tools.check_results sim_build/controller/results.xml
```

Use the contract's two-pass workflow. Give the reference-model and pin-regression authors disjoint files and agree on tensor shapes before they start. Independently review the expected arithmetic, pin timing, case count and replayability. Resolve findings, then make the comments-only pass and rerun the regressions.

Close Phase 5 when all directed checks and at least 1,000 seeded cases pass and the existing suites remain green. Record the exact source snapshot and evidence for Phase 6, including any remaining physical blocker. [Two-pass workflow](project_contract.md#two-pass-implementation-and-independent-review)
