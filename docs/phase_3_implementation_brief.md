# Phase 3 implementation brief — Dense controller and result readout

Complete the single-context dense command controller and verify the path from command acceptance through operand issue, MAC accumulation, and byte readout. The Phase 1 MAC and Phase 2 operand path have passed standalone RTL checks. Phase 3 connects them in a simulation harness. The Tiny Tapeout wrapper, pin-level verification, provider configuration, and first physical build belong to Phase 4. Weight-stationary evaluation follows its own approval path. [Implementation plan](implementation_plan.md) · [Contract revision 6, sections 4 and 9](project_contract.md) · [Phase 2 handoff](verification_report.md#phase-2-handoff--december-7-2026)

## Deliverables

| File | Responsibility |
|---|---|
| `src/controller.v` | Implement command acceptance, the `IDLE`, `COMPUTE`, and `DRAIN` states, shared MAC pipeline control, and direct result readout. Preserve the Phase 2 operand logic as a separately testable `operand_control` module in the same file. |
| `test/tb_controller.v`, `test/test_controller.py` | Connect the controller to the existing operand buffers and MAC array in a standalone harness. Drive the command interface and observe the strobes and results on the relevant edges. |
| `test/tb_operands.v`, `test/Makefile` | Retarget the operand harness to `operand_control` while preserving its coverage. Add the opt-in `phase3-controller` target with `TOPLEVEL=tb_controller`, `COCOTB_TEST_MODULES=test_controller`, `SIM_BUILD=sim_build/controller`, and a separate XML result. Preserve the Phase 1, Phase 2, default RTL, and gate-level paths. |
| `docs/verification_report.md` | Record the Phase 3 interface, revision and working-tree status, commands, tool versions, observed test results, and review findings with their disposition. |

## Proposed internal interface

Use the following port names and widths for the RTL and test harness. Signals without a bit range are one bit wide. The harness supplies the command byte directly to both buffers as `write_data[7:0]`. The controller's qualified write enables determine which buffer captures it.

| Boundary | Signals |
|---|---|
| Command and reset inputs | `clk`, synchronous active-high `reset`, `cmd_valid`, and `cmd_opcode[2:0]`. |
| Command and result outputs | `cmd_ready`, `busy`, `result_valid`, and `result_data[7:0]`. |
| Controller to buffers | `act_write_en`, `weight_write_en`, `act_write_addr[5:0]`, `weight_write_addr[6:0]`, `act_addr0[5:0]`, `act_addr1[5:0]`, and `weight_pair_index[5:0]`. |
| Controller to MAC | `issue`, `accumulate`, and `clear_acc`. Drive the existing operand sequencer's `advance_issue` from the same `issue` strobe. |
| MAC to controller | Signed `acc00[31:0]`, `acc01[31:0]`, `acc10[31:0]`, and `acc11[31:0]`. |

Keep the Phase 2 port list on `operand_control`, including `act_count[5:0]`, `weight_count[6:0]`, and `last_iteration`. The controller uses those counts to qualify compute and uses `last_iteration` to identify the final issue edge. The Phase 3 reset is an internal interface choice. Phase 4 determines how the Tiny Tapeout `rst_n` and `ena` map to the integrated design. [Phase 2 port list](verification_report.md#phase-2-handoff--december-7-2026)

## Command acceptance and clear priority

With reset inactive, assert `cmd_ready` in `IDLE` and `busy` in `COMPUTE` and `DRAIN`. For the proposed internal interface, drive both low while reset is asserted and return to `IDLE` on the rising edge. Qualify the decoded requests with `cmd_valid && cmd_ready` before the rising edge so only a handshaken request can take effect.

| Opcode | Accepted command behavior |
|---|---|
| `000` `CLEAR` | Clear accumulators, operand counts and address state, the result read count, and pending product validity. |
| `001` `LOAD_ACT` | Request one activation byte write. The existing write logic blocks it at count 48. |
| `010` `LOAD_WEIGHT` | Request one weight byte write. The existing write logic blocks it at count 72. |
| `011` `COMPUTE` | Enter `COMPUTE` only when activation count is 48 and weight count is 72. |
| `100` `READ_RESULT` | Return one byte and advance the read count if the count is below 16. |
| `101`, `110`, `111` | Dense no-ops. |

Idle requests can handshake even when their operation is a no-op. A command present on a busy edge has no command side effects. Reset takes priority in every state, including DRAIN. Assert `clear_acc` on reset or accepted `CLEAR`. Assert `clear_operands` on those events and on normal DRAIN completion. Normal completion retains all four sums, so the next chunk contributes to the same output group. [Approved command protocol](project_contract.md#approved-command-protocol-r13)

## Issue and accumulation timing

Keep one shared product-valid register. An issue edge captures four products and sets validity for the next edge. `accumulate` consumes that pre-edge validity. Reset and accepted `CLEAR` flush it, and the final drain leaves it low. The buffers present the current operands before issue. The sequencer advances the addresses after the issue edge.

| Rising edge | Issue and accumulate | State and ownership after the edge |
|---|---|---|
| E0 | Accept `COMPUTE`. Both MAC strobes are low. | `COMPUTE`, busy. |
| E1 | Issue iteration 0. No accumulation. | Iteration 1 operands selected and the first product pending. |
| E2–E35 | Issue iterations 1–34 and accumulate iterations 0–33. | The next addresses and current registered products are available. |
| E36 | Issue iteration 35 and accumulate iteration 34. | `DRAIN`, busy. Final products pending. |
| E37 | Accumulate iteration 35 with `issue=0`. | `IDLE`, ready. Operand counts, address state, and read count reset. Sums include the final product. |
| E38 | First edge eligible to accept the next command. | Operation depends on the command. |

Ready rises after E37. The pre-edge DRAIN state still blocks a command at E37. As a directed example, use distinct nonzero products at iterations 0 and 35. At E36 only the first contribution should be in the accumulator. At E37 both should be present. [Approved controller timing](project_contract.md#approved-direct-readout-and-controller-timing-r16r17)

## Result byte and read count

Select bytes directly from the four live accumulators. Counts `0–3`, `4–7`, `8–11`, and `12–15` select `acc00`, `acc01`, `acc10`, and `acc11`, respectively. Within a lane, return the least-significant byte first. Capture the selected byte and assert `result_valid` on the accepted read edge so both are visible during the following cycle. Consecutive successful reads may keep `result_valid` high. A single 8-bit result register is sufficient. The proposed default is to hold its previous byte outside valid cycles and initialize it to zero on reset.

Use a 5-bit count. After returning byte index 15, store 16 to mark that all bytes were read. A 17th read leaves the count at 16 and `result_valid` is low in the cycle after that edge. Reset, accepted `CLEAR`, and normal compute completion return the count to zero. [Approved direct readout](project_contract.md#approved-direct-readout-and-controller-timing-r16r17)

## Verification and handoff

1. **Acceptance and limits.** Exercise `cmd_valid=0`, incomplete compute, extra writes at each capacity, dense no-op opcodes, and commands presented while busy. Present a command on E37 and verify that it has an effect only if presented again at E38 with ready high.
2. **Exact edge timing.** Drive commands and data before the rising edge. Check `cmd_ready`, `busy`, and MAC strobes before each edge, then check state effects and accumulators after sequential updates settle. Count 36 issue and 36 accumulate edges in their specified ranges. Include a nonzero final contribution to expose a missing or duplicated drain.
3. **Readout and chunk rollover.** Derive expected sums from independent multidimensional tensor indexing and serialize them with Python little-endian conversion. Use distinguishable lanes and byte patterns with signed values. Check all 16 reads, consecutive result-valid cycles, a gap, and the rejected 17th read. Run two different chunks without `CLEAR` and confirm the sums combine and normal completion restarts the read count. Clear and check that a new output group starts from zero.
4. **Reset.** Reset at startup, during `COMPUTE`, and on a DRAIN edge with a nonzero product pending. Check that the aborted product cannot contribute to the next group and that a fresh load, compute, and read succeeds.

Use the contract's two-pass workflow. Assign the RTL files and harness files to separate agents who share this interface. After integration and simulation, have a third agent review the full diff in read-only mode. Resolve findings, rerun affected checks, and return behavioral fixes for review. In a separate comments-only pass, explain command acceptance at E37/E38, old versus new pipeline validity, the two kinds of clear, byte selection before the read edge, and test sampling. Verify that only comments changed, then rerun the simulations and check all four XML files. [Two-pass workflow](project_contract.md#two-pass-implementation-and-independent-review)

Run from the repository root in the existing WSL environment.

```bash
set -eo pipefail
export PATH="$PWD/.toolchain/bin:$PWD/.toolchain/venv/bin:$PATH"
cd test
make -B phase3-controller
python -m cocotb_tools.check_results sim_build/controller/results.xml
make -B phase2-operands
python -m cocotb_tools.check_results sim_build/operands/results.xml
make -B phase1-mac
python -m cocotb_tools.check_results sim_build/mac/results.xml
make -B
python -m cocotb_tools.check_results results.xml
```

Close Phase 3 after the controller review, directed harness checks, and earlier regressions pass. Report implementation and verification separately. Hand off the actual controller ports and reset behavior to Phase 4, where the command sequence will be checked through the Tiny Tapeout pins. [Phase 4 plan](implementation_plan.md#work-phases-and-exit-evidence)
