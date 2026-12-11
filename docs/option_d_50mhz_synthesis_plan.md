# Option D — 50 MHz synthesis plan

Use Option A’s verified datapath modules as the basis for an isolated Option D study at a **20 ns clock period**. Stop after synthesis and pre-route static timing analysis (STA). The project target is 50 MHz; preserve the existing baseline and Option A builds. [Project contract](project_contract.md#sliding-window-activation-reuse-and-prefetch-r27)

## Design under test

| Block | Hardware exercised |
|---|---|
| Activation storage | Six 12-byte column banks, with two activation reads per issue and one byte-wide write input. |
| Weight storage | Two 72-byte dense weight buffers. The active buffer supplies a 16-bit pair. The inactive buffer can accept a byte write. A bank selector chooses which pair reaches the MACs. |
| Compute and results | Four signed INT8 multipliers and their INT16 product registers. Eight selectable spatial contexts hold four INT32 sums each. The study includes context selection, feedback, and registered byte readout. |

The payload totals **352 bytes** before control state. The archived connected Option D evaluation used 40 ns and reported +6.60 ns aggregate setup slack. Retain that build as historical evidence. The new study uses a different datapath source, so a difference from that result cannot be attributed to clock period or mapping alone. [Archived Option D RTL](../runs/candidate-timing/D/candidate.v) · [Prior timing study](candidate_timing_report.md)

## Reuse from Option A

| Source | Adaptation for the study |
|---|---|
| [`activation_buffer_a.v`](../src/option_a/activation_buffer_a.v) | Reuse it unchanged. A and D already share the six-bank, two-read activation organization. The study supplies legal bank and offset selections. |
| [`mac_pe_a.v`](../src/option_a/mac_pe_a.v) and [`mac_array_a.v`](../src/option_a/mac_array_a.v) | In study-local copies, parameterize the number of contexts and derive the ID width. Set the count to eight and the compute and read IDs to three bits. Use the count for the sum array and clear loop, and pass it to each of the four PEs. Keep the signed product register, one accumulator adder per PE, context-indexed feedback and existing lane order. The study driver must hold the compute context through the final accumulation edge. |
| [`weight_buffer.v`](../src/baseline/weight_buffer.v) | Name the Option D study snapshot `dense_weight_buffer.v` and list that file once in the synthesis source list. Instantiate its `weight_buffer` module twice, with the existing inactive-bank write gating, 16-bit active-pair selection and single external byte input. [Existing dual-buffer helper](../scripts/option_d_synthesis.py) |
| [`controller_a.v`](../src/option_a/controller_a.v) and [`project_a.v`](../src/option_a/project_a.v) | Use these as references for lane, result-byte and stage boundaries. Build a separate study top with external control inputs. The A controller hard-codes four-context fields and a single weight count, with immediate resident-weight invalidation on replacement. Integrated D needs independent fill counts and safe bank handoff, which are protocol work beyond the datapath parameter change. |

The study supplies bank selection, addresses, and issue and accumulate strobes as inputs. For example, with weight bank 0 active, an issued MAC can read bank 0 while one incoming byte writes bank 1. The study includes the data muxes and write gating. The full controller would need to track both fill counts, determine which request owns the external transfer, and decide when bank 1 can become active without invalidating a pending use of bank 0. Inactive-weight command acceptance and safe handoff remain open under R27. The 50 MHz screen can proceed with the existing study inputs. It yields no evidence of command acceptance, bank-switch timing, or correct refill scheduling.

## Run sequence

1. **Freeze the study inputs.** Snapshot the reused Option A and baseline modules, the study-local context adaptation, and the new study top and configuration in a fresh run directory under `runs/option-d-50mhz/`. Record source hashes, exact commands, resolved configuration and tools. Verify both weight buffers, all six activation banks, all eight contexts, and the four MAC lanes are represented in synthesis. Run the flow linter and record warnings or blockers.
2. **Run the first mapping at 50 MHz.** Use the pinned LibreLane 3.0.17 image, Yosys 0.62, SKY130 HD PDK `8afc8346a57fe1ab7934ba5a6056ea8b43078e71`, and the same `8x2` DEF and timing conventions as the Option A evaluation. Set `CLOCK_PERIOD=20` in the isolated study config. Start with `SYNTH_STRATEGY="AREA 0"` and ABC buffering and sizing enabled, since that setting improved Option A’s high-fanout address path with less area than the buffered delay mapping. Confirm the resolved synthesis settings and stop at `OpenROAD.STAPrePNR`. Keep the archived 40 ns run available for comparison. [Option A mapping evidence](verification_report.md#targeted-option-a-mapping-at-50-mhz)
3. **Read the timing paths.** Record worst setup and hold slack, total negative slack, violating endpoints, slew and capacitance violations for all three nominal-interconnect corners. Run explicit register-to-register checks and inspect representative paths through accumulator feedback, activation selection to product capture, and active-weight selection to product capture. Label input-to-register paths separately, since selectors driven by the study’s external inputs omit actual controller launch paths. Report any missing or unconstrained path rather than treating a blank summary as a pass.
4. **Try one additional mapping only if it answers a measured question.** A 20 ns unbuffered AREA 0 control isolates the cost or benefit of ABC buffering. If the first mapping shows a logic-depth problem with reasonable area, a buffered delay mapping can test whether a different gate mapping improves it. Choose the next run from the measured bottleneck. Keep the study RTL and timing constraints identical between mappings.

## Deliverable and stop point

Report mapped cell count, total and sequential area, timing and electrical metrics, the limiting path, and the exact configuration and report paths. Compare directly with the archived D study where applicable. Use integrated Option A as context and identify its extra controller coverage when comparing results. Positive setup and hold slack support further evaluation only with explicit path coverage. Record remaining electrical violations and area cost before recommending a physical trial. No floorplanning, placement, routing, provider checks, or D protocol integration are part of this plan. The next decision requiring user input would be the D controller’s inactive-weight loading and bank-handoff rules if integrated D is pursued.
