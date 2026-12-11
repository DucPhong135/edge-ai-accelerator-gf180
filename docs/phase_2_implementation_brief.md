# Phase 2 implementation brief — Operand buffers and address sequence

Build the dense operand storage and verify the four bytes presented on every convolution iteration. This is Phase 2 of the [implementation plan](implementation_plan.md), governed by [contract revision 4, sections 3, 4 and 9](project_contract.md) and [AGENTS.md](../AGENTS.md).

**Entry evidence.** The Phase 1 handoff records four passing MAC tests and one passing template smoke test. The working-tree hashes of the two MAC modules, test and Makefile matched the recorded results when this brief was drafted. The existing `mac_array` samples `act0`, `act1`, `weight0` and `weight1` on a rising edge with `issue=1`. See the [Phase 1 handoff](verification_report.md#phase-1-handoff--december-7-2026).

## Deliverables

| File | Responsibility |
|---|---|
| `src/activation_buffer.v` | 48 byte-wide registers, one clocked byte write and two simultaneous combinational byte reads. |
| `src/weight_buffer.v` | 72 byte-wide registers, one clocked byte write and one combinational read of a two-byte pair. The even byte supplies `weight0` and the odd byte supplies `weight1`. |
| `src/controller.v` | The operand portion of the controller. Own the two load counts, qualify writes, and generate activation addresses and the weight-pair index. Keep this logic directly testable before the command state machine is added. |
| `test/tb_operands.v`, `test/test_operands.py`, `test/Makefile` | Standalone Cocotb harness for the controller operand logic and both buffers. Add `phase2-operands` with separate build and XML paths. |
| `docs/verification_report.md` | Record Phase 2 interface, source revision, commands, tool versions, review findings and observed results. |

Scope ends at the operands for the existing MAC interface. Phase 3 adds command decoding, the state machine, pipeline-valid control and result readout. Phase 4 adds the Tiny Tapeout wrapper and provider source registration. Compression and physical sign-off follow their existing gates.

## Proposed internal interface and ownership

Share the exact internal port names and widths with both implementation agents before they start. The following is the proposed handoff. Names and internal module partitioning are implementation choices.

| Boundary | Signals and behavior |
|---|---|
| Phase 2 controller inputs | `clk`, synchronous `clear_operands`, decoded single-byte requests `load_act` and `load_weight`, and `advance_issue`. In Phase 2, the harness drives these directly. Phase 3 drives them from the accepted command or scheduled issue. Requests are exclusive and kept separate from issue edges by the future command state machine. |
| Controller to operand writes | `act_write_en`, `weight_write_en`, 6-bit activation and 7-bit weight write byte addresses. A shared 8-bit `write_data` reaches both memories. Only the enabled buffer samples it. |
| Controller to operand reads | Two 6-bit activation byte addresses and one 6-bit weight-pair index. The weight buffer selects byte addresses `{pair_index, 1'b0}` and `{pair_index, 1'b1}`. The controller also provides `last_iteration` for the future transition to DRAIN. |
| Controller load status | `act_count` is 6 bits and can represent 48. `weight_count` is 7 bits and can represent 72. Phase 3 uses the full counts to qualify COMPUTE. |
| Operands to MAC | Four combinational bytes, with the same lane order as `mac_array`. Preserve all eight bits through the buffers. Interpret those bits as signed INT8 at the MAC boundary. |

An accepted decoded load writes at the **pre-edge** count and increments it at that rising edge. A request at capacity leaves both the count and payload intact. `clear_operands` takes priority over writes and address advance. It resets both counts and the read sequence to zero. It needs no payload reset. The future controller drives this clear for reset, accepted CLEAR, and E37 completion. It admits COMPUTE only when both buffers are full, so the old payload has no valid role after a clear. The phase harness checks write qualification and data routing directly. It leaves reads before loading and simultaneous read/write behavior outside the functional checks.

## Read sequence and cycle boundary

The contract orders the reduction by kernel row `ky`, kernel column `kx`, then input channel `ci`. The current iteration presents these addresses before the rising edge.

```text
act_addr0 = 16*ky + 4*kx + ci
act_addr1 = act_addr0 + 4
weight_pair_index = 12*ky + 4*kx + ci
```

A compact implementation can keep a six-bit pair index and a six-bit left activation address. Start both at zero. On each `advance_issue`, increment the pair index and add one to the left address. For the transitions after indices **11 and 23**, add five to the left address to reach the next activation row. At index **35**, assert `last_iteration` and hold the last legal addresses until clear. This keeps every read address in range and leaves termination of MAC issue to Phase 3. The right activation address is the current left address plus four. Use the same current index for both weight bytes.

| Iteration | `(ky, kx, ci)` | Activation addresses | Weight byte addresses |
|---:|---|---|---|
| 0 | `(0,0,0)` | 0, 4 | 0, 1 |
| 1 | `(0,0,1)` | 1, 5 | 2, 3 |
| 11 | `(0,2,3)` | 11, 15 | 22, 23 |
| 12 | `(1,0,0)` | 16, 20 | 24, 25 |
| 23 | `(1,2,3)` | 27, 31 | 46, 47 |
| 24 | `(2,0,0)` | 32, 36 | 48, 49 |
| 35 | `(2,2,3)` | 43, 47 | 70, 71 |

On a future issue edge, the MAC captures products from the operands that were stable **before** that edge. The address state advances **after** the edge to select the next iteration. The write-count reset at E37 happens after the final issue at E36. E37 still commits the final registered products via the Phase 3 controls. Keep reads combinational so the buffers add no read stage. The eventual path from address registers through the read multiplexers and multipliers to the product registers still needs SKY130 timing evidence.

## Verification and handoff

Build the standalone harness from the same operand RTL that Phase 3 will use. Expose counts, write enables, addresses, `last_iteration` and the four data outputs. Use independent Python nested loops over tagged activation and weight tensors for expected data and address order. In particular, the oracle should index the multidimensional patch by `kx` and `kx + 1`, without following the RTL address increment recurrence.

1. **Load and bounds.** Clear at startup and load distinct byte patterns, including high-bit values. Interleave some activation and weight loads and insert idle edges. Check that the selected count advances by one and the other count holds. Reach both full sentinels and attempt one extra write to each full buffer using different data. Check disabled write enables and unchanged counts, then verify the entire tile during the read sweep. Check that clear wins over a pending load and resets counts and read position.
2. **All 36 iterations.** Load each source tensor in the approved order, then check both activation bytes, both weight bytes, the corresponding addresses and the final-iteration flag on every iteration. Sample combinational outputs before each advance edge and check the next addresses after the edge settles. Include a held edge with `advance_issue=0`, both kernel-row transitions, and stability at the final index until clear.
3. **Reuse.** Clear the operand state after the sweep, load a second tile with different values, and repeat the read sweep. Check that the second tile starts at byte zero and returns its own data from the first through last iteration. The controller and MAC integration tests will verify that chunk rollover retains the sums.

Follow the [two-pass contract workflow](project_contract.md#two-pass-implementation-and-independent-review). Give the source agent the three RTL files and give a separate test agent the harness, Cocotb suite and Makefile target. After integrating and running the phase checks, use a third, read-only agent to review the complete diff, especially count bounds, the 11→12 and 23→24 jumps, stop behavior, and pre-edge sample timing. Fix findings before the separate comments-only pass. In that pass, explain write-count ownership, row transitions, and edge-sensitive logic or test sampling. Verify the comments diff and rerun all checks.

Run from the repository root in WSL once the Phase 2 target exists.

```bash
set -e
export PATH="$PWD/.toolchain/bin:$PWD/.toolchain/venv/bin:$PATH"
cd test
make -B phase2-operands
python -m cocotb_tools.check_results sim_build/operands/results.xml
make -B phase1-mac
python -m cocotb_tools.check_results sim_build/mac/results.xml
make -B
python -m cocotb_tools.check_results results.xml
```

Close the phase when the operand suite checks all 36 iterations and the capacity and reuse cases, the Phase 1 and template regressions pass, and the independent review is resolved. Record the actual interface supplied to Phase 3 and the evidence paths. Command acceptance, E0–E38 timing and physical timing remain later verification tasks.
