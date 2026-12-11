# Phase 4 implementation brief — Tiny Tapeout integration and first physical build

Connect the verified single-context dense accelerator to the Tiny Tapeout SKY wrapper. Verify a complete convolution through the external pins, then launch the first SKY130 build for the approved 8×2 footprint at 25 MHz. The full randomized regression and physical sign-off are later gates. Weight reuse, compression, and prefetch follow their separate candidate plans. [Implementation plan](implementation_plan.md#work-phases-and-exit-evidence) · [Contract revision 6](project_contract.md) · [Phase 3 handoff](verification_report.md#phase-3-handoff--december-7-2026)

## Deliverables

| File | Responsibility |
|---|---|
| `src/project.v` | Instantiate the controller, activation buffer, weight buffer, and four-lane MAC array. Keep the standard Tiny Tapeout port signature. Use `tt_um_edge_ai_accelerator` as the proposed local top name and record the actual name for later release attribution. |
| `info.yaml`, `src/config.json` | Align the design name, all six Verilog sources, and pin descriptions. Preserve the 8×2 allocation and 25 MHz / 40 ns constraint on `clk`. Regenerate the local provider configuration from the metadata. |
| `test/tb.v`, `test/Makefile` | Point the standard RTL and gate-level test paths at the integrated top. Preserve the template's gate-level netlist and power-pin path and keep the three existing phase-specific regression targets. |
| `test/host_driver.py`, `test/test.py` | Drive the synchronous pin protocol and check an asymmetric known-answer convolution. Keep the pin-level test usable with the synthesized netlist by relying on public signals. |
| `docs/verification_report.md` | Record the wrapper defaults, source revision and hashes, commands, tool versions, XML results, review findings, and first physical result or exact blocker. |

## Wrapper wiring and proposed defaults

| Tiny Tapeout signal | Dense accelerator connection |
|---|---|
| `ui_in[7:0]` | Shared `write_data[7:0]` to both operand buffers. The controller qualifies which buffer writes. |
| `uio_in[2:0]`, `uio_in[3]` | Controller opcode and command valid. Gate command valid with `ena`. |
| `uio_out[4]`, `uio_out[5]`, `uio_out[6]` | Ready, busy, and result valid. Gate exported ready with `ena`. Busy reflects controller progress and result valid reflects a previously accepted read. |
| `uo_out[7:0]` | Registered `result_data`. Reset initializes the byte to zero. Between valid reads it holds its last value. |
| `uio_oe[7:0]` | Constant `8'h70`. Drive `uio_out[7]` and `uio_out[3:0]` low and ignore the reserved `uio_in[7]`. |
| `clk`, `rst_n` | Shared rising-edge clock and active-low external reset. Connect `!rst_n` to the controller's active-high synchronous reset. |

Use `ena` to prevent new command acceptance while deselected. Keep the clock and reset connections direct. If `ena` falls during compute, the already accepted chunk drains normally and the sums remain available after selection resumes. Check these proposed defaults against the actual template before finalizing them. Document any material conflict for approval. [Approved pin interface](project_contract.md#approved-synchronous-interface-r12)

Connect the controller's write enables and addresses to the buffers. Feed both activation bytes and both weight bytes into the MAC with their signed 8-bit interpretation. Route `issue`, `accumulate`, and `clear_acc` to the MAC array. Return the four signed accumulator outputs in the existing `acc00`, `acc01`, `acc10`, `acc11` order to the controller. [Verified core interface](verification_report.md#phase-3-handoff--december-7-2026)

## Pin-level checks

Drive opcode, valid, and data before each rising edge. Observe ready before the edge that can accept the command. After the edge settles, sample result valid and the output byte. Bound any wait in simulation so an unexpected busy state fails with useful diagnostics.

1. **Reset and pin directions.** Check reset with `ena` high and low. Verify constant `uio_oe=0x70`, no new command acceptance when deselected, and no effect from changing the reserved input. Drop `ena` during one compute, then reselect and check the result to confirm the in-flight chunk drained.
2. **Known-answer convolution.** Send CLEAR, 48 activation loads and 72 weight loads. Use an asymmetric vector with nonzero first and final issues. Verify the complete 16-byte result stream, including negative values. Check that a 17th read returns no valid response.
3. **Compute and response timing.** On E0 accept COMPUTE. Check busy and no command acceptance through the pre-edge state at E37. Ready returns after E37 and a held command first takes effect at E38. Check that an accepted read presents its byte and result-valid signal together in the cycle after the accepting edge. Exercise consecutive reads.

One small known-answer vector starts with zero-filled tensors in the approved layout. Set only the entries below. This places nonzero weights at iterations 0 and 35, so the expected result depends on the final drain.

| Iteration | Activation entries | Weight entries for output channels 0 and 1 |
|---|---|---|
| 0 | `A[0][0][0]=3`, `A[0][1][0]=-5` | `W[0][0][0]=[7,-11]` |
| 35 | `A[2][2][3]=-128`, `A[2][3][3]=127` | `W[2][2][3]=[-128,127]` |

Expected sums in lane order are `16405, -16289, -16291, 16184`. Expected little-endian bytes in hex are `15 40 00 00 | 5f c0 ff ff | 5d c0 ff ff | 38 3f 00 00`.

Run from the repository root in the existing WSL simulation environment.

```bash
set -eo pipefail
export PATH="$PWD/.toolchain/bin:$PWD/.toolchain/venv/bin:$PATH"
cd test
make -B
python -m cocotb_tools.check_results results.xml
for phase in phase1-mac phase2-operands phase3-controller; do
    make -B "$phase"
done
python -m cocotb_tools.check_results sim_build/mac/results.xml
python -m cocotb_tools.check_results sim_build/operands/results.xml
python -m cocotb_tools.check_results sim_build/controller/results.xml
```

## First physical build

Regenerate the provider configuration and confirm the top and source list include `project.v`, `controller.v`, `activation_buffer.v`, `weight_buffer.v`, `mac_pe.v`, and `mac_array.v`. Check `sky130A`, the 8×2 DEF, `DIE_AREA = 0 0 1378.16 225.76`, and the 40 ns clock on `clk`. Run the pinned support tools with the workspace-local flow environment active.

```bash
python tt/tt_tool.py --pdk sky130A --create-user-config
python tt/tt_tool.py --pdk sky130A --harden
```

The prior local hardening check failed with `No compatible container engine found`. Proceed with wrapper integration, simulation, and configuration generation while a working runner is resolved. Launch on the local flow or the repository's authorized GDS workflow once available. Record the resolved action and PDK revisions, tool versions, command and logs, plus the first available mapped area, placement utilization and timing. If blocked, record the failing step and missing dependency. Run the gate-level pin smoke when the netlist is available. Final routed timing, DRC, LVS, and provider checks remain part of physical closure. [Existing runner evidence](verification_report.md#physical-flow-and-release-gates) · [GDS workflow](../.github/workflows/gds.yaml)

## Review and exit checklist

Use the contract's two-pass workflow. Share the pin map and defaults before implementation. Assign wrapper RTL and pin-level tests to separate agents with disjoint files. Have an independent reviewer check the complete diff, including fixed pin direction, reset and `ena`, signed lanes, command edges, and source-list consistency. Resolve review findings before the comments-only pass and rerun the tests afterward.

Report wrapper implementation and pin-level RTL verification separately from physical build status. Capture the source snapshot, passing XMLs, reviewed pin defaults, and the first physical result or exact blocker. Hand the verified pin driver to Phase 5. [Two-pass workflow](project_contract.md#two-pass-implementation-and-independent-review)
