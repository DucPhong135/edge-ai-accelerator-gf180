# Edge AI Convolution Accelerator — Three-Day Tape-out Readiness Contract

**Revision:** 7 — 2026-12-08
**Status:** Baseline implementation and preliminary evaluation of weight reuse, sliding-window activation reuse, and operand prefetch are approved. Candidate RTL integration requires approved command semantics, feasibility evidence, and architecture selection.
**Authority:** Revision 7 supersedes revisions 1–6. R22 defines the weight-reuse-only comparisons. R27 extends the evaluation to concurrent prefetch. The single-context dense fallback retains its original protocol.

**Approved clock amendment, December 11, 2026.** The GF180 place-and-route and physical acceptance target is 40 ns (25 MHz), superseding the 20 ns (50 MHz) amendment of December 10. The preserved dense baseline remains the fallback. GF180 physical qualification at 40 ns is pending for the dense baseline and Option A.

**Verification sequencing decision, December 11, 2026.** The user approved deferring slow-process setup closure while completing the remaining flow and assessing GitHub readiness. Continue to report the slow-corner failures. This checkpoint authorizes verification progress, with final operating qualification and release selection still open.

**GitHub build selection, December 11, 2026.** The user approved configuring GitHub Actions to build and test Option A. The provider manifest selects `tt_um_edge_ai_accelerator_a` and its six RTL inputs. The RTL and gate jobs select the matching Option A suites. The single-context baseline remains a preserved fallback. Remote workflow verification and fabrication release authorization remain pending.

**Approved foundry and footprint amendment, December 10, 2026:** The submission target is GF180 (`gf180mcuD`) using the official Tiny Tapeout GF Verilog template and a `4x4` footprint (16 tiles). The EUR 1,500 budget and functional acceptance criteria still apply. Prior SKY130 results are historical evidence. GF180 physical qualification is pending.

## 1. Project goal and hard constraints

Deliver a small, programmable digital convolution coprocessor suitable for Tiny Tapeout. Prioritize a verified, physically implementable single-context dense baseline. Evaluate local weight reuse across spatial groups, sliding-window activation reuse and concurrent operand prefetch. The current release uses dense weight loading.

| Item | Requirement | Status |
|---|---|---|
| Time | Three days from the scope revision (planning target around December 10, 2026, local time) | Closed; exact hour not specified |
| Budget | Maximum EUR 1,500 total project budget | Closed |
| Team | Individual | Closed |
| Fabrication route | Tiny Tapeout | Closed |
| Primary deliverable | Verified, fabrication-ready accelerator and submission package | Closed |
| Workload | Selected standard 3x3 convolution operations representative of ResNet-8 | Closed |
| System | Programmable MCU-hosted coprocessor; RP2350 intended host | Closed; board compatibility pending |
| Research novelty/publication | Not required | Out of scope |
| End-to-end speedup / compute-bound execution | Not an acceptance requirement | Deferred |

The prior 15–20 hours/week estimate belonged to the three-month plan. Actual hours available during the three-day sprint are unknown; do not assume 72 working hours. The deadline covers design readiness, not receipt of fabricated silicon. Actual submission depends on a suitable open shuttle and provider acceptance; it is not guaranteed within three days.

## 2. Baseline scope and shared constraints

| Component | Approved reduced baseline |
|---|---|
| Convolution | Direct standard 3x3, stride 1 |
| Spatial parallelism | Two horizontally adjacent output positions |
| Output-channel parallelism | Two output channels |
| MAC array | Fixed 2x2 initial implementation (four PEs) |
| Operand format | Signed INT8 activations and weights |
| Product and accumulator | Signed INT16 product; signed INT32 accumulation |
| Pipeline | Two stages: multiply/register, then accumulate |
| Accumulator contexts | One per PE; preserve across input-channel chunks |
| Input-channel chunk | Four channels per chunk |
| Activation patch | 3x4x4, 48 bytes |
| Weight tile | 3x3x4x2, 72 bytes |
| Output | Four raw INT32 accumulated results, 16 bytes total |
| Addressing | ASIC-side direct window addressing; no MCU-side explicit im2col |
| Local memory | Small standard-cell/register-based buffers |
| Communication | Synchronous 8-bit parallel command/data interface with fixed pin directions, five baseline commands and the approved candidate weight-replacement command |
| Host processing | Bias correction, bias addition, single-rounding requantization, saturation, optional ReLU |
| Buffering | No double buffering |
| Differentiator | Lossless zero-weight-pair run-length loading; dense fallback |
| Result storage | Direct accumulator readout; no separate completed-result snapshot |

The single-context dense design is the first implementation and mandatory fallback. R22 and R27 define the permitted storage and dataflow experiments. The scope excludes systolic forwarding, additional MACs, 1x1 or stride-2 convolution, depthwise convolution, mixed precision, full-model execution, on-chip requantization, output processors, and SRAM macros. FPGA demonstration, optimized RP2350 firmware, model-wide benchmarking, and post-silicon characterization remain deferred.

The earlier full-input-channel-reduction decision was explicitly approved, then superseded by the user's approval of the reduced scope. Likewise the earlier 2x4 array and on-chip output processor are superseded. The MCU controls outer tile scheduling through the approved explicit load/compute/read commands. No fixed outer loop ordering is required by the reduced ASIC.

## 3. Functional and numerical contract

For each chunk, compute four partial dot products corresponding to two positions `p=0,1` and two output channels `o=0,1`:

```text
for ky in 0..2:
  for kx in 0..2:
    for ci in 0..3:
      for p in 0..1 (parallel):
        for o in 0..1 (parallel):
          acc[p,o] += A[ky,p+kx,ci] * W[ky,kx,ci,o]
```

This describes the mathematical mapping; the approved physical byte layout and addresses are specified below. Each PE receives one signed activation and weight per issued iteration. Two activation values and two weight values are delivered per iteration; broadcast each activation across the two output-channel lanes and each weight across the two spatial lanes. There are 36 reduction iterations per chunk, 144 MACs total per full four-output chunk. The target is one new iteration per cycle if the register buffers can sustain it. Pipeline fill/drain and control overhead are additional; actual initiation interval and clock frequency require verification.

For a 64-channel input, 16 chunks contribute to the same four outputs: 576 products per PE and 2,304 MACs per output group. Do not clear accumulators between chunks. No bias or requantization is performed on ASIC. The MCU adds bias and any activation-zero-point correction only once after the complete raw reduction, not once per chunk.

### Host-side quantization

Retain the previously approved TFLite-compatible host numerical policy: signed INT8 activation (configurable zero-point), symmetric signed INT8 weights (TFLite weight range -127..127), per-output-channel scales, INT32 accumulation and bias. The multiplier itself can accept the full signed 8-bit encoding; model validation enforces the TFLite weight range when applicable.

For valid inputs, the host uses wide arithmetic to calculate `b_corrected[o] = b[o] - z_a * sum(W[o])`, then adds the corrected bias to the raw result. For single-rounding reference semantics with nonnegative multiplier `m` and shift `s` in [-31,30], compute `r=31-s`, then `q=(x*m + 2**(r-1)) >> r` using arithmetic right shift and sufficiently wide signed intermediate arithmetic. Add output zero-point and clamp to [-128,127], or [output_zero_point,127] when ReLU is enabled. Pin the exact reference build before claiming bit-exact TFLite compatibility. MCU validates arithmetic bounds; no dedicated ASIC runtime arithmetic overflow detection. The silicon acceptance test is bit-exact **raw accumulation**, not full-model inference.

### Approved operand layout, addressing and boundaries (decision R14)

Activation buffer: 48 bytes, HWC order `A[ky][x][ci]`, dimensions 3x4x4. Weight buffer: 72 bytes, `W[ky][kx][ci][o]`, dimensions 3x3x4x2, with output channel innermost. Zero-based addresses for `ky,kx=0..2`, `ci=0..3`:

```text
A0 = 16*ky + 4*kx + ci
A1 = A0 + 4
W0 = 24*ky + 8*kx + 2*ci
W1 = W0 + 1
```

Iteration order is `ky` outermost, then `kx`, then `ci` innermost. The weight pair may be addressed by a sequential counter rather than arithmetic. Example address trace:

| Iteration | (ky,kx,ci) | A0,A1 | W0,W1 |
|---:|---|---|---|
| 0 | (0,0,0) | 0,4 | 0,1 |
| 1 | (0,0,1) | 1,5 | 2,3 |
| 2 | (0,0,2) | 2,6 | 4,5 |
| 3 | (0,0,3) | 3,7 | 6,7 |
| 4 | (0,1,0) | 4,8 | 8,9 |
| 35 | (2,2,3) | 43,47 | 70,71 |

Broadcast A0/A1 across output-channel lanes and W0/W1 across spatial lanes. PE `(p,o)` accumulates `A_p * W_o`. Two simultaneous activation-byte reads and one two-byte weight-pair read are required per issued iteration. Actual memory inference, mux timing and area remain unverified.

The MCU supplies fixed-size patches and handles **all** boundaries:

- Spatial padding: input activation zero-point (real zero), including any extra patch elements needed for an unpaired output position.
- Input-channel tail: set unused weights to zero; supply a complete fixed-size activation patch (unused activation bytes may be set to the input zero-point).
- Output-channel tail: unused filter weights are zero; discard its outputs.
- Odd number of spatial positions: compute a complete pair and discard the unused lane; do not pair positions across different output rows.

No variable tensor dimensions, dynamic boundary checking, or padding logic on ASIC. Exactly 36 iterations per chunk, even for tails. Host-side bias correction uses the true filter weights (zero-filled tails do not contribute).

## 4. Memory, control and interface

The memory, command, and timing rules below apply to the single-context dense baseline. Candidate requirements and approval gates are specified separately in this section.

| Storage | Payload bytes |
|---|---:|
| Activation patch | 48 |
| Weight chunk | 72 |
| Four active INT32 accumulators | 16 |
| Four INT16 pipeline product registers | 8 |
| Separate completed-result snapshot | 0 |
| Total dense datapath payload | 144 |

The operand payload is 120 bytes. Counts exclude valid bits, counters, muxes, address logic, I/O registers and controller. Direct readout from stable accumulators is approved, with an optional 8-bit interface output register. The baseline has one accumulation context. The baseline and weight-reuse-only comparisons use one buffer per operand and separate loading from computation.

### Approved synchronous interface (R12)

Use the Tiny Tapeout digital wrapper and a single clock domain. MCU/host must satisfy synchronous input/output timing; do not assume an asynchronous GPIO interface or an independently clocked host can meet this without suitable coordination. Slow clock stepping is an intended later debug technique, not a verified board capability.

| Pin | Direction at ASIC | Function |
|---|---|---|
| `ui_in[7:0]` | In | Input data byte |
| `uo_out[7:0]` | Out | Output data byte |
| `uio[2:0]` | In | Opcode |
| `uio[3]` | In | Command valid |
| `uio[4]` | Out | Command ready |
| `uio[5]` | Out | Busy |
| `uio[6]` | Out | Result valid |
| `uio[7]` | Reserved | Safe unused direction/value to specify in wrapper |
| `clk` | In | External clock |
| `rst_n` | In | Active-low reset |

Fixed GPIO directions, no bidirectional data-bus turnaround. Set `uio_oe` consistently with the final reserved-pin policy. Confirm the template wrapper's `ena` handling, reserved pin policy, physical pin restrictions and board compatibility. No SPI/UART, extra clock domain, or complex bus.

### Approved command protocol (R13)

| Opcode | Command | Operation |
|---|---|---|
| `000` | `CLEAR` | Clear accumulators and buffer pointers |
| `001` | `LOAD_ACT` | Write one activation byte at auto-incremented address |
| `010` | `LOAD_WEIGHT` | Write one weight byte at auto-incremented address |
| `011` | `COMPUTE` | Execute one complete four-channel chunk |
| `100` | `READ_RESULT` | Return one result byte |
| `101`–`111` | Reserved | No operation |

Commands accepted on rising edge when `valid && ready`. Computation blocks all other commands until finished. Compute requires both buffers fully loaded. Reset operand write pointers after each completed compute; retain raw accumulators until `CLEAR` or reset. Results are little-endian (four bytes per accumulator); `result_valid` asserted during the cycle following an accepted read. Invalid commands cause no state change; no complex error-reporting mechanism. The host follows the documented sequence. See the approved controller rules below. The few unspecified wrapper details are implementation choices only if they do not change the approved observable protocol; document and test them. If a material interface ambiguity remains, ask before implementing the affected behavior.

```text
CLEAR
repeat for all channel chunks of the same output group:
    LOAD_ACT x48
    LOAD_WEIGHT x72
    COMPUTE
    wait until complete
READ_RESULT x16
host: correct bias, requantize, saturate, optional ReLU
```

For 16 input channels, repeat four times; for 64, repeat 16 times. The host knows when the full reduction is complete. No finalize command. Ideal example: 48+72 loading cycles, one compute command, 37 compute cycles (36 issue cycles plus pipeline drain) gives 158 cycles/chunk and 36/158 = 22.8% MAC issue utilization. This excludes readout, clear, extra control/handshake and host gaps. The 37-period compute latency is now approved; actual behavior remains pending RTL verification. Communication-bound operation is acceptable for this release.

### Approved direct readout and controller timing (R16–R17)

Use three states: `IDLE`, `COMPUTE`, `DRAIN`. `ready=1`, `busy=0` in IDLE (when reset is inactive and the project is enabled per wrapper policy); `ready=0`, `busy=1` during COMPUTE and DRAIN. All commands are processed only in IDLE. A command presented in IDLE can be handshaken but invalid commands are no-ops, not errors with a response. Full-buffer writes, incomplete COMPUTE, reserved commands and out-of-range reads must not modify architectural state. Do not stall indefinitely on malformed commands. This interpretation of ready/no-op follows the approved state and invalid-command rules; document it as such.

At accepted COMPUTE edge E0, enter COMPUTE; no MAC issue on E0. At E1..E36 latch four signed INT16 products for iterations 0..35. At E2..E37 accumulate the preceding valid products, sign extended to INT32. At E37 (DRAIN), commit the final products, clear operand write counts/validity and result read pointer, and return to IDLE. The first possible next command acceptance is E38. Use valid gating to prevent stale or double accumulation. CLEAR or reset clears ACCs, pointers and pipeline validity; reset during computation aborts the operation. Reset returns a known idle state. No command can modify ACCs while busy; only valid multiply/accumulate stages advance them. No automatic clear between chunks.

`READ_RESULT` serializes ACC[0][0], ACC[0][1], ACC[1][0], ACC[1][1], least-significant byte first within each. A successful read at edge E makes the selected byte and `result_valid=1` visible in the following cycle (E to E+1); consecutive valid reads may keep `result_valid` asserted. Use a read count capable of representing 16, not a wrapping four-bit counter. The read pointer resets on CLEAR, reset and successful compute completion. Reject reads at count 16. Host must read all desired bytes before modifying accumulators. Output outside result-valid cycles is unspecified to host; use a deterministic safe value or hold last byte and document the choice. Exact wrapper `ena`, reset implementation style and unused pin policy must be checked against the actual template; do not create another clock domain.

### Dense weight loading (R28)

The current release uses one `LOAD_WEIGHT` command per byte, including zero values. Opcode `101` is reserved and has no side effects. This scope applies to the baseline and all candidates under evaluation.

### Weight-stationary candidate (R22)

The dense baseline spends 120 of its ideal 158 cycles per chunk loading operands (75.9%). The candidate keeps the fixed four-PE output-stationary MAC array and reuses a weight chunk from the local weight buffer across several spatial groups. Each context holds the four unfinished INT32 sums for one group of two adjacent positions and two output channels.

For an output-channel pair, initialize a batch of spatial contexts and load a four-input-channel weight chunk once. For each group, load its 48-byte activation patch, issue 36 iterations into its context, and retain its sums. Replace the weight chunk and repeat across the batch for each input-channel chunk. Read each context after the full reduction. Ordinary compute completion preserves the resident weights and their load count. The activation load pointer and operand read sequence restart for the next group.

| Approved candidate command decision | Behavior |
|---|---|
| `CLEAR` | One operation zeros the four sums in every spatial context. The implementation and cycle cost remain pending. |
| `COMPUTE` | Take the destination context ID from the command data byte. Capture it on acceptance and retain the association through the final accumulation in DRAIN. |
| `READ_RESULT` | Take both context ID and byte index from the command data byte. Read the selected byte in the existing lane and little-endian order. A host can repeat a read or address bytes out of order without a sequential read count. |
| `110` `REPLACE_WEIGHT` | Make the resident weight tile unavailable on the accepted command edge, before any replacement byte arrives. Compute remains blocked on that tile until all 72 replacement bytes have arrived. |

Dense byte load uses `010`. Opcodes `101` and `111` are reserved and cause no state change. The single-context protocol retains its sequential result read and treats `110` as a no-op.

| Synthesis-time configuration | Spatial contexts | Accumulator payload | Dense payload | Ideal weight transfer reduction at full reuse |
|---|---:|---:|---:|---:|
| Single-context baseline | 1 | 16 B | 144 B | 0% |
| Weight-reuse-only, four contexts | 4 | 64 B | 192 B | 75% |
| Weight-reuse-only, eight contexts | 8 | 128 B | 256 B | 87.5% |

The analytical total is `128 + 16 × contexts` bytes, including 120 operand bytes and 8 product bytes. Context management registers, any extra accumulator staging, muxes, decode, and interconnect require implementation evidence. Weight traffic estimates assume every resident context uses each tile once. Partial batches reduce the benefit.

Evaluate directly selectable accumulator banks first. One implementation uses a registered context index, an accumulator bank per PE, feedback selection, and write enables for the selected entry. Keep the context identity stable until its last pending product commits, or track it with the pipeline if the approved schedule requires it. An active accumulator with separate context storage can move bank selection off the MAC feedback path at the cost of explicit save/restore transfers and potentially extra state or ports. Count initialization, selection, save/restore, drain, and any readout stalls. The 37-cycle compute schedule remains the baseline reference. Candidate timing and any changes require evidence and approval.

For the weight-reuse-only protocol, both compute and result read carry the context ID in bits [2:0]. Compute requires [7:3] zero. Result read uses [6:3] as the byte index and requires bit 7 zero. Nonzero reserved bits or an out-of-range context ID cause an idle no-op. Reset or CLEAR empties both operands, rewinds addresses, and clears all sums. Replacement preserves activations and sums. Ordinary completion retains resident weights and empties activations. R27 reopens operand lifetime and busy acceptance only for the overlapping variants.

### Sliding-window activation reuse and prefetch (R27)

Evaluate activation reuse and concurrent loading together. Preserve the four MACs, two-stage pipeline, numerical policy, 3×3 stride-1 workload, 8-bit external interface, 40 ns GF180 timing target, 16-tile maximum, three-day deadline, and EUR 1,500 ceiling. The original and R22 designs remain comparison points.

| Build | Spatial contexts | Activation storage | Weight storage |
|---|---:|---|---|
| Original dense fallback | 1 | 48 B | 72 B |
| Weight reuse only | 4 and 8, separate builds | 48 B | 72 B |
| A / B | 4 / 8 respectively | 6 × 12 B | 72 B |
| C / D | 4 / 8 respectively | 6 × 12 B | 2 × 72 B |

Each activation bank holds one column across three rows and four input channels. Four banks form the active four-column patch. At a horizontal advance of two output positions, retain the two overlapping columns and prefetch 24 bytes into the two free banks. Rotate the logical mapping by two only after compute and prefetch are complete. Protect all active banks from writes and retain the payload in place. Support a full 48-byte patch replacement at row, context-batch and input-channel chunk boundaries.

For C/D only, the inactive weight buffer may receive the next chunk while the active one feeds the MACs. Track each weight buffer's load position independently. A weight replacement directed at an inactive buffer must preserve the active chunk through its last use. Count at most one external activation or weight transfer per edge across both destinations. Preserve pin assignments wherever possible.

**Approval boundary.** The user selected A for first integration and approved its busy-time acceptance, refill framing and window advance. The option A plan records the approved pin and edge behavior. Inactive weight loading and safe handoff remain open for C/D. Reset must discard incomplete work and recover coherent ownership. Integrate only an approved feasible design after preserving the verified baseline. [Option A plan](phase_7_option_a_plan.md)

## 5. Fabrication and budget gate (critical)

**Approved:** GF180 (`gf180mcuD`), the official Tiny Tapeout GF digital Verilog template, and a `4x4` footprint within the 16-tile ceiling. The [GF180 tile table](https://github.com/TinyTapeout/tt-support-tools/blob/main/tech/gf180mcuD/tile_sizes.yaml) defines a 1,440.32 × 736.96 µm die. Shuttle-specific allocation, availability, cost, and physical fit remain pending verification.

Use the [official GF Verilog template](https://github.com/TinyTapeout/ttgf-verilog-template) and pin its revision, PDK, tool versions and configuration. The exact GF shuttle, availability and submission date remain open.

| Cost component | Illustrative EUR |
|---|---:|
| 16 tiles at EUR 70 each | 1120 |
| Development kit | 300 |
| Shipping | 15 |
| Total | 1435 |
| Remaining contingency | 65 |

These are prior discussion estimates, not a current quote. Confirm shuttle-specific price, legal footprint, fees, taxes, required board and shipping before committing funds. Total actual cost must be at most EUR 1,500. If the quote exceeds the limit, reopen the area decision with user approval. Do not authorize purchases on the user's behalf.

Run an early physical build with actual register buffers and all four MACs. No SRAM macro integration. 25 MHz (40 ns) is the approved GF180 physical timing target. Do not relax the approved target or waive required checks without approval. Record actual timing corners and constraints. Timing, provider-required checks and board support remain pending verification at 40 ns.

## 6. Three-day execution plan

| Day | Work | Exit evidence |
|---|---|---|
| 1 | Verify selected flow; create official project template; implement dense MAC, buffers, controller and interface; smoke tests; start early physical build | Synthesizable integrated RTL, basic tests and initial area/timing evidence |
| 2 | Complete dense directed/random regression and baseline physical implementation; preserve baseline; select the candidate hardware and approve its protocol; integrate the selected dense-loading candidate | Reproducible dense baseline, candidate directed tests and initial timing/area evidence |
| 3 | Final candidate regression and physical checks; compare variants; select passing candidate or dense fallback; document and archive release | Reproducible, checked fabrication-ready release within confirmed cost/area limit |

Preliminary candidate analysis may proceed alongside baseline work as resources permit. Candidate integration follows preservation of the verified dense baseline and approval of the reopened decisions. Limit the study to the approved configurations and prioritize the early baseline physical build. Report schedule blockers promptly. Release claims require passing evidence.

## 7. Release acceptance and verification

| Criterion | Required evidence | Status |
|---|---|---|
| RTL functionality | Four raw signed INT32 results match independent Python golden convolution model; Cocotb directed tests plus at least 1,000 seeded randomized convolution cases | Not started |
| Pipeline timing | E0 acceptance, 36 consecutive issue edges E1–36, final accumulate E37, ready after E37, earliest next acceptance E38 | Not started |
| Innovation metrics | Measured accepted weight commands, chunk latency, synthesized area delta under comparable constraints, numerical equivalence; no minimum speedup | Not started |
| Candidate feasibility | Comparable GF180 area, timing, and `4x4` feasibility evidence for 1, 4, and 8 contexts. Validate promising builds with placement and routing where possible. | Pending evaluation |
| Sliding-window extension | Verify bank ownership, overlap, wrap, boundaries, delayed prefetch, reset recovery and inactive weight handling. Compare cycle-level layer schedules and consistent GF180 area, timing, and fit across the evaluation matrix. | Pending study and protocol approval |
| Candidate correctness | Context isolation and retention, initialization, replacement, partial batches, readout, and exact issue/commit timing. Repeat the full dense regression. | Pending approved protocol and implementation |
| Candidate performance | Same representative 3x3 ResNet-8 layers at 16, 32, and 64 input channels using dense loads. Measure activation, weight, and result transfers, command and context overhead, compute and total cycles, effective MAC utilization, latency improvement, and area delta. | Pending runnable variants and representative weights |
| Chunk accumulation | Multiple chunks, including 16 chunks for 64 channels, match full reference; no premature clear | Not started |
| Protocol and reset | Directed tests for load/execute/read, ordering, reset, repeated groups, busy handling, documented invalid-input policy | Not started |
| Arithmetic | Signed extrema, negative/zero weights and activations, cancellation, pipeline fill/drain; no unintended truncation | Not started |
| Addressing | Distinct values/impulses across kernel coordinates, spatial lanes, input channels and output channels; approved host padding/tail tests | Not started |
| Synthesis and P&R | Successful build for selected provider configuration, utilization fits legal tile footprint | Not started |
| Timing and layout | Provider-required STA, DRC, LVS and other checks pass; record logs and actual constraints | Not started |
| Budget | Current provider quote plus required board/shipping/fees <= EUR 1,500 | Pending verification |
| Documentation | Pinout, protocol, timing assumptions, supported operation, reproducible build/test commands, limitations | Not started |
| Release | Archive source, test vectors/results, reports, required GDS/submission artifacts and revision ID | Not started |
| Actual fabrication submission | Open suitable shuttle and provider acceptance | Not established; separate from readiness |

For preliminary feasibility use the same GF180 library and PDK revision, synthesis and timing constraints, floorplan assumptions, and comparable tops. Report total standard-cell area, sequential and combinational area, register count, accumulator storage area, context-selection logic area, critical path and achievable timing, estimated placement utilization, feasibility at `4x4`, and any changes to the 37-cycle schedule. Identify the basis of area attribution and utilization or timing estimates. The earlier 256-storage-bits-per-tile estimate is unverified. Final sign-off requires routed timing and provider checks.

Run the approved full regressions. Record random seeds, cases, failures, revision and tool commands. Use independent tensor indexing and signed arithmetic for the oracle. Select a candidate after architecture and protocol approval and passing functional and physical gates. Use the verified single-context dense design as the mandatory fallback. There is no minimum speedup requirement.

## 8. Decision ledger and continuation

| ID | Decision | Status |
|---|---|---|
| R01 | Tiny Tapeout; individual practical Edge AI project | Closed |
| R02 | Three-day deadline, EUR 1,500 maximum | Closed |
| R03 | Reduced four-MAC coprocessor scope, no full model/novelty/speedup gate | Closed |
| R04 | ResNet-8 representative 3x3 stride-1 operation | Closed |
| R05 | Hybrid fixed 2x2 initial array; two-stage INT8 MAC with INT32 accumulator | Closed; physical feasibility pending |
| R06 | Four-channel chunks, 48 B activation + 72 B weight, retain partial sums | Closed; buffer implementation pending |
| R07 | Raw INT32 result; bias/requantization/ReLU on host | Closed |
| R08 | Single buffering for baseline and weight-reuse-only builds, no custom SRAM | Closed. R27 authorizes specified buffering experiments. |
| R09 | FPGA demonstration, full-model integration and optimization deferred | Closed |
| R10 | GF180 `4x4` footprint, 16 tiles | Closed for footprint selection. Shuttle allocation, quote and physical fit pending verification. |
| R11 | GF180 and official Tiny Tapeout GF template | Closed for foundry and template. Exact shuttle, flow version and availability pending verification. |
| R12 | Synchronous byte-parallel interface and fixed pin directions | Closed; wrapper details/board timing pending |
| R13 | Five-command blocking protocol | Closed for the baseline. R25 defines weight-reuse fields. R27 reopens busy-time command acceptance for prefetch. |
| R14 | Fixed activation/weight layout, addressing and MCU boundary handling | Closed; RTL verification pending |
| R15 | Zero-weight-pair compression | Superseded for the current release by R28 |
| R16 | Direct accumulator readout | Closed for the baseline. Candidate context and byte selection are approved under R25. |
| R17 | Three-state controller, 37-period compute | Closed for the baseline. Candidate timing and operand lifetime are open under R24 and R26. |
| R18 | Functional and physical acceptance gates, 1,000 randomized tests, baseline-first, and a 40 ns GF180 timing target approved December 11 | **Closed** for the target. Physical qualification at 40 ns is **Pending verification**. |
| R19 | File-level RTL implementation plan and execution sequence | Closed; implementation authorized |
| R20 | Toolchain, actual quote, legal allocation and shuttle availability | Pending verification |
| R21 | Functional regression and physical sign-off | Not started |
| R22 | Local weight reuse with multiple spatial accumulation contexts. Evaluate 1, 4, and 8 contexts and preserve the original dense design. | Closed for study scope, approved and recorded December 7, 2026. Candidate selection pending evidence and approval. |
| R23 | Accumulator storage, context selection, and clearing | Closed for compute selection and batch-wide accumulator clear. Storage organization, context count, and implementation of clear remain pending. |
| R24 | Resident weight ownership, replacement and activation reset timing | Closed for weight retention on ordinary completion and immediate invalidation on accepted replacement. Weight-reuse-only operand state transitions are approved. Physical implementation is pending. R27 reopens active/prefetch ownership. |
| R25 | Context-specific result readout and command allocation | Closed for direct result-byte addressing and opcode `110` for replacement. Data-bit mapping and invalid-field behavior are approved for the weight-reuse-only protocol. |
| R26 | Pipeline context ownership, switching overhead, and candidate compute schedule | Closed for carrying the accepted compute context through the final accumulation. Candidate timing and switching cost remain pending evidence. |
| R27 | Sliding-window activation reuse with prefetch and optional second weight buffer | **Closed for evaluation scope and A's protocol.** A is first for integration. RTL and physical verification are pending. Inactive weight handoff for C/D and final candidate selection remain open. |
| R28 | Dense-only current release. Prioritize weight reuse, activation reuse and prefetch. | Closed by user decision on December 8, 2026. Opcode `101` is reserved. Evaluate and verify the selected candidate under the existing gates. |

Revision 7 records the R28 release scope decision and resets the decision counter. Subsequent option A decisions are recorded in the implementation plan. [Candidate decision log](implementation_plan.md#candidate-decision-log)

### 4 × 2 exploration checkpoint — December 10, 2026

The user approved two choices for the separate 4 × 2 implementation plan. Load both 72-byte weight banks densely, with zero-weight-pair compression deferred (O03). Organize the 96-byte activation store as six fixed-column register banks, each holding four row slots by four input channels (O05). The four logical rows remain 24 bytes each. The address check confirmed four ordered activation reads alongside a disjoint spare-row byte write. RTL and physical verification remain pending. This checkpoint records the fifth confirmed decision since the last reset, and the decision counter resets to 0/5. Candidate RTL requires approval of the full plan. [4 × 2 decision log](implementation_plan.md#4--2-candidate-decisions)

### 4 × 2 accumulator and host protocol checkpoint — December 10, 2026

Five subsequent choices are approved for the separate 4 × 2 implementation plan. Use four directly selectable INT32 sum registers per MAC (O06). Promote the successor weight bank together with its completed activation patch on the accepted next-chunk C0 launch after C3 drains (O07). Latch `last_chunk` on C0 to disable successor prefetch for the final chunk. Use command-qualified `ready` for operand loads and compute. Require one external `COMPUTE` command per context, four per chunk (O08). Context command fields, batch clear and readout remain open. The decision counter resets to 0/5. Candidate RTL awaits approval of the full plan, with functional and physical verification still pending. [4 × 2 decision log](implementation_plan.md#4--2-candidate-decisions)

## 9. Approved file-level implementation plan

Use the official GF Verilog template for the submission build and pin its revision. Names below are the approved proposed structure. Adapt filenames to the official template where functionality and interfaces are preserved, and record adaptations.

| File | Responsibility |
|---|---|
| `src/project.v` | Tiny Tapeout top-level wrapper, pin directions and integration |
| `src/controller.v` | Command decode, FSM, counts, direct-convolution addresses, pipeline valid and direct readout |
| `src/activation_buffer.v` | 48-byte register buffer, sequential write and two byte reads |
| `src/weight_buffer.v` | 72-byte register buffer, sequential byte write and pair read |
| `src/mac_pe.v` | Signed INT8 multiply, INT16 product register, signed INT32 accumulator |
| `src/mac_array.v` | Four PEs and operand broadcast |
| `test/golden_model.py` | Independent Python convolution and chunk accumulation reference |
| `test/host_driver.py` | Synchronous simulation protocol driver |
| `test/test.py` | Cocotb directed, seeded random, protocol/timing, and reset regression |
| `test/tb.v`, `test/Makefile` | Actual simulator wrapper and source registration per template |
| `info.yaml`, `src/config.json` | Provider metadata, GF180 `4x4` footprint, pinout, sources and timing config (use actual template paths) |
| `.github/workflows/` | Preserve official physical build and test workflows |
| `README.md`, `docs/info.md` | Usage, datasheet, pinout and limitations |
| `docs/project_contract.md` | Active contract (this file when copied/renamed) |
| `docs/implementation_plan.md` | Approved plan, phase gates and implementation status |
| `docs/verification_report.md` | Commands, results, evidence, remaining blockers |

Complete the single-context baseline controller, wrapper integration, regression, and physical checks. Start physical checks as soon as integrated dense RTL exists. Preserve the baseline revision and build artifacts before experimental RTL integration. Compare candidate configurations when comparable designs and tools are ready. Integrate candidate behavior after protocol and architecture approval, then qualify dense loading, run physical checks, and select the release from passing revisions.

### Two-pass implementation and independent review

1. **Implementation pass.** Assign source implementation and test implementation to two different agents with disjoint writable files. Give both the approved contract, the phase brief and the same interface specification. The test agent derives expected values and timing from those requirements and may inspect the source for interface wiring and diagnosis. Use names that convey the signal or variable's role, including pipeline stage, validity, units or lane where relevant. The primary agent integrates the changes and runs the applicable checks.
2. **Read-only review after implementation.** A third agent, independent of both authors, reviews the complete phase diff, including source, tests and build configuration. It reports findings with file and line references without editing files. Review against the contract for functional and timing correctness, reset and boundary behavior, and whether the tests would catch the likely faults. The primary agent resolves findings, reruns affected checks and returns any behavioral corrections for read-only review before closing this pass.
3. **Comment pass.** After the implementation review and fixes, make a separate comments-only pass over the source and tests. Annotate complex logic, timing-sensitive behavior and non-obvious invariants. Explain what is available before and after a clock edge where that distinction matters, and describe the purpose of any substantial block kept together. Add test comments where stimulus or sampling timing is essential to the assertion. Check the comment diff for accidental code changes, then rerun the phase checks. Record the independent review findings, their disposition and final results in the verification report.

## 10. Codex handoff

Use the accompanying repository-root `AGENTS.md` as operating rules. Read this revision as sole active technical contract. The file-level implementation plan is approved: proceed without seeking redundant approval for the listed work. Only ask for decisions that materially affect scope, behavior, architecture or acceptance criteria. Report evidence and blockers promptly. Do not access or alter the unrelated photonic accelerator/FYP project.

Use the [official Tiny Tapeout GF template](https://github.com/TinyTapeout/ttgf-verilog-template) for provider requirements. Workload and host references include [MLCommons Tiny](https://github.com/mlcommons/tiny), the [LiteRT quantization specification](https://ai.google.dev/edge/litert/models/quantization_spec), [TensorFlow](https://github.com/tensorflow/tensorflow), and [Raspberry Pi microcontroller documentation](https://www.raspberrypi.com/documentation/microcontrollers/).

**Current handoff state.** The dense RTL and historical SKY130 qualification are archived. The dense baseline and any selected candidate still require GF180 physical qualification. Phase 7 focuses on Option A with dense loading and an approved prefetch protocol. Fabrication availability, quote, board compatibility and provider acceptance remain separate gates. [Verification report](verification_report.md)
