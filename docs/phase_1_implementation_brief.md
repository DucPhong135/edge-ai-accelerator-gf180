# Phase 1 implementation brief — Signed MAC and operand broadcast

Build the fixed four-PE MAC datapath for the dense accelerator. Close this phase when directed RTL simulation verifies signed arithmetic, lane mapping and the two-stage pipeline. This brief implements Phase 1 of the [implementation plan](implementation_plan.md) under [revision 4, sections 2–4 and 9](project_contract.md) and the repository [AGENTS.md](../AGENTS.md).

**Starting point.** The stock Tiny Tapeout example passed under WSL with Icarus Verilog 11.0 and cocotb 2.1.0. There is no accelerator RTL yet. The local physical runner is blocked, but Phase 1 uses RTL simulation and can be verified independently. Planning only at this checkpoint. See the [setup evidence](verification_report.md).

## Files and scope

| File | Work |
|---|---|
| `src/mac_pe.v` | Implement one signed 8×8 multiplier, one signed 16-bit product register and one signed 32-bit accumulator. |
| `src/mac_array.v` | Instantiate four identical PEs. Route two activations across the output-channel lanes and two weights across the spatial lanes. Expose four distinct 32-bit accumulators. |
| `test/test_mac.py` | Add directed cocotb tests against `mac_array` with an independent integer expectation for each lane. |
| `test/Makefile` | Add an opt-in `phase1-mac` target with its own simulation directory and XML result. Preserve the template's default RTL and gate-level targets. |
| `docs/verification_report.md` | Record commands, versions, results, evidence paths and remaining integration checks after the tests run. |

The existing Tiny Tapeout example remains the provider and default simulation top for this phase. Buffer storage and addressing, command decoding, wrapper pin behavior, result serialization, hardware integration and physical sign-off belong to later phases. Use synthesizable Verilog for both MAC modules. Keep signed widths explicit and use nonblocking assignments for clocked state.

## Implementation and review workflow

Follow the [contract's two-pass workflow](project_contract.md#two-pass-implementation-and-independent-review).

1. Give the source agent `src/mac_pe.v` and `src/mac_array.v`. Give an independent test agent `test/test_mac.py` and `test/Makefile`. Share the agreed module ports, lane order and edge expectations before either starts. The test agent uses the specified arithmetic and timing to derive expected results.
2. After the primary agent integrates the changes and runs the checks, have a separate read-only subagent review the whole diff. Ask it to check signed widths, lane wiring, pre-edge product use, clear priority, retention, test fault coverage and preservation of the template test targets. Resolve findings before the comment pass.
3. Add comments in a separate pass. Explain the simultaneous issue and accumulation edge, why the product bits can survive clear, and test stimulus and sampling around clock edges. If the main sequential block stays intact, add a short comment explaining its purpose and control priority. Review the comments-only diff, rerun both simulations and record the final evidence.

## Datapath and control boundary

- The approved mapping is `acc[p,o] += A[p] × W[o]`. The array takes `act0`, `act1`, `weight0` and `weight1`, each signed 8-bit. Suggested output names are `acc00`, `acc01`, `acc10` and `acc11`, with spatial position first and output channel second. Use four independent products and accumulators. The output names identify lanes for later serialization.
- Use one rising-edge clock. Suggested internal controls are `issue`, `accumulate` and `clear_acc`, shared by all PEs. `issue` captures the signed product. `accumulate` adds the **pre-edge** registered product, explicitly sign-extended to 32 bits. Both strobes can be high on the same edge. A low `issue` can coincide with a high `accumulate` to drain the pipeline. A low `accumulate` holds the accumulator. All four PEs can accept an iteration each cycle once filled.
- The eventual controller owns pipeline validity. It asserts `accumulate` only for an unflushed product issued at the previous edge. Its unit-test stand-in drives the two strobes and drops any pending valid on clear or reset. Use one validity decision for the array, with no per-PE valid state. The arithmetic blocks need only the shared controls, and no separate input-ready or per-PE enable protocol.
- Give synchronous `clear_acc` priority over both strobes. It zeros the four accumulators and suppresses product capture on that edge. The product bits may hold their prior contents because the controller flushes validity. Later integration must map reset and accepted CLEAR into the datapath clear and invalidate any pending product. Chunk completion leaves the accumulators intact. The wrapper's external reset implementation remains a later integration choice.
- Preserve full signed INT8 encodings, including −128 on either input. Keep the accepted 32-bit raw arithmetic and host range-validation policy. Saturation, overflow hardware, bias and requantization are outside this datapath.

### Cycle example

After a clear, issue `A = (−128, 127)`, `W = (−128, −1)` to obtain product vector `P0 = (16384, 128, −16256, −127)` in lane order `00, 01, 10, 11`. Use `A = (−2, 3)`, `W = (5, −7)` for `P1 = (−10, 14, 15, −21)`.

| Rising edge | `issue` | `accumulate` | Accumulator vector after the edge |
|---|---:|---:|---|
| E1 | 1, P0 operands | 0 | `(0, 0, 0, 0)` |
| E2 | 1, P1 operands | 1 | `(16384, 128, −16256, −127)` |
| E3 | 0 | 1 | `(16374, 142, −16241, −148)` |
| E4 | 0 | 0 | `(16374, 142, −16241, −148)` |

This illustrates the datapath timing. In the integrated controller, E0 accepts COMPUTE, E1–E36 capture products and E2–E37 accumulate them. The command-level timing is verified later through the Tiny Tapeout pins.

## Verification and handoff

1. Check the example above on all four outputs after each edge. Drive operands and strobes before the edge and sample after the sequential updates settle. Changing operands while a prior product is committed makes an accidental combinational bypass visible.
2. Exercise signed extrema in both operands, a zero operand, mixed signs, cancellation to zero and sums outside signed INT16 range in both directions. Three contributions of `−128 × −128` should yield `49152`, and three contributions of `−128 × 127` should yield `−48768` in the selected lane.
3. Insert an issue gap between valid products, resume after a drain, and verify each accepted product contributes exactly once. Continue with a second short burst without clear and check accumulated totals.
4. Clear at startup and with a nonzero product pending and accumulation requested. Check that the accumulator clear wins, the test driver discards the pending validity, and the next isolated product contributes exactly once. Phase 4–5 tests will verify the real reset and controller validity sequence.
5. Run the directed target and the original template smoke in the existing WSL environment. Give the new target `TOPLEVEL=mac_array`, `COCOTB_TEST_MODULES=test_mac`, `SIM_BUILD=sim_build/mac` and `COCOTB_RESULTS_FILE=sim_build/mac/results.xml`, with only the two MAC RTL source files. These are the intended commands once the target is implemented.

   ```bash
   export PATH="$PWD/.toolchain/bin:$PWD/.toolchain/venv/bin:$PATH"
   cd test
   make phase1-mac
   python -m cocotb_tools.check_results sim_build/mac/results.xml
   make -B
   python -m cocotb_tools.check_results results.xml
   ```

Close Phase 1 after both simulations pass and the review confirms widths, lane wiring, pre-edge accumulation, clear priority and accumulator retention. Report the source revision and working-tree status, test names and counts, commands, tool versions and result paths. Report the implemented interface names so the controller receives the intended strobes in Phase 3. Integrated validity, pin-level timing and SKY130 timing remain pending. The internal naming and clear wiring are routine implementation choices, and no material design decision is outstanding for Phase 1.
