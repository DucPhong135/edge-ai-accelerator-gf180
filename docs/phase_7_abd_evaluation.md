# Phase 7 evaluation of A, B and D

**Use A for the first integration after the Phase 7 hardware and protocol decisions are approved.** It has the largest estimated physical headroom and exercises the six-bank activation prefetch mechanism. B is the next performance comparison using that same mechanism. D has the lowest modeled latency at full host rate, with greater area and an additional weight-buffer ownership transition.

## Configurations and physical evidence

| Option | Accumulator contexts | Activation storage | Weight storage | Estimated routed core utilization | Measured preliminary setup slack |
|---|---:|---:|---:|---:|---:|
| A | 4 | 6 × 12 B | 72 B | 46.4–48.9% | +10.64 ns |
| B | 8 | 6 × 12 B | 72 B | 58.0–62.8% | +9.96 ns |
| D | 8 | 6 × 12 B | 2 × 72 B | 68.4–75.3% | +6.60 ns |

The area estimate adds the measured component synthesis delta to the qualified r14 baseline. The baseline occupies 102,209 µm² of a 302,420 µm² core. Its routed-to-synthesized cell-area ratio is about 1.329. The delta is scaled by that ratio and given a 0–20% integration allowance. The second weight buffer and its selection add 23,670 µm² at synthesis. The timing results are from the previously synthesized datapath studies at 40 ns. Those studies reported slew and capacitance violations and a register-to-register setup summary of N/A. Complete candidate timing, electrical and routed-fit evidence is pending. [Measured components](component_synthesis_report.md) · [Double-buffer delta](option_d_synthesis_report.md) · [Pre-route timing](candidate_timing_report.md) · [Qualified baseline](electrical_repair_report.md)

## Full-layer schedule estimates

The model uses three synthetic 3×3 stride-1 layer shapes with equal input and output channel counts. It accounts for host padding and processes two spatial positions and two output channels per group. Dense loading makes command counts independent of tensor values. The shapes are representative study inputs and have no associated trained model or board throughput measurement.

| Spatial shape / channels | Dense baseline cycles | A cycles | B cycles | D cycles |
|---|---:|---:|---:|---:|
| 32×32 / 16 | 2,658,304 | 1,183,744 | 935,936 | 825,344 |
| 16×16 / 32 | 2,623,488 | 1,150,976 | 903,168 | 774,144 |
| 8×8 / 64 | 2,606,080 | 1,134,592 | 985,088 | 846,848 |

At full host rate the model predicts a **2.25–2.30×** speedup over dense for A, **2.65–2.90×** for B and **3.08–3.39×** for D. Full-layer MAC utilization, measured in the model as issue edges divided by elapsed edges, is **49.8–52.0%** for A, **59.9–65.3%** for B and **69.6–76.2%** for D. The CSV also includes the four- and eight-context weight-reuse-only references.

For each layer, dense transfers 786,432 activation bytes and 1,179,648 weight bytes. A transfers 491,520 activation bytes and 294,912 weight bytes. B and D each transfer 147,456 weight bytes. Their activation traffic is 442,368 bytes for the 32×32 and 16×16 shapes, and 491,520 bytes for 8×8. On 8×8, each row holds only four two-position groups, so B's extra contexts save weight reloads and offer zero additional horizontal activation reuse. Result bytes are identical across options within each layer.

| Spatial shape | D cycle reduction versus B at one busy write opportunity per edge | At one opportunity every two busy edges |
|---|---:|---:|
| 32×32 | 11.8% | 2.9% |
| 16×16 | 14.3% | 3.5% |
| 8×8 | 14.0% | 7.0% |

The traffic totals are identical between B and D. D's improvement comes from hiding weight transfers. At one write opportunity per busy edge, a horizontal refill consumes 24 of the 37 post-acceptance edges and leaves 13 for weights. D can spread the 72-byte load across the eight-context batch. At one opportunity every two busy edges, each horizontal refill can transfer only 19 bytes during compute. The remaining five bytes delay the next compute. D also waits for weights before handoff, exposing 65,280–94,976 weight-load cycles per modeled layer. The smaller incremental gain in that case matters given D's area and verification cost.

## Edge assumptions and checks

- The model uses one `COMPUTE` command edge, followed by 37 busy edges. It issues products on E1–E36 and commits them on E2–E37. It sends one command per available host edge and counts an overlapped edge once.
- Normalize to one output-channel pair and multiply by the number of output-channel pairs. Charge one `CLEAR` per batch and 16 result reads per spatial group after the final chunk. Full 48-byte fills at row, batch and chunk boundaries occur while idle. The model charges one `REPLACE_WEIGHT` edge between chunks for A/B.
- The 24-byte horizontal refill uses the two free activation banks and has priority for shared write slots. Rotation occurs after both drain and refill finish. The model charges zero extra command edges for rotation. Any separate protocol command would add one cycle per rotation.
- D accepts writes to the inactive bank during busy slots left by activation refill, beginning after the first active weight tile is loaded. The first write starts a fresh inactive load in this model. A distinct handoff consumes one command edge after the previous chunk drains and the inactive buffer reaches 72 bytes. These assumptions are for evaluation. The R27 busy-time acceptance, refill framing, rotation and handoff rules still require approval.
- Generated 27 edge traces. A separate check confirmed consecutive edges, issue and commit ranges, active-bank write exclusion, activation column coordinates and aggregate counts. A 6×6, eight-input-channel stress case with partial batches and half-rate busy opportunities confirmed both refill and weight waits. These are schedule-model checks. Bit-exact convolution, reset during overlap, integrated RTL and physical sign-off remain candidate gates.

## Reproduction

From the repository root, run `python scripts/phase7_schedule.py --traces`. [Model](../scripts/phase7_schedule.py) · [Cycle and transfer CSV](../runs/phase7-schedule/summary.csv)

The output directory contains one compressed edge trace per case and a full-layer summary. Each trace carries command, write destination, active/free banks, fill counts, context, issue/commit edges and delays. The workspace is uncommitted at `9b7c4c5441c83268b3e53596b471a4e92a3e2ab5`. The qualification results for the archived baseline remain the release fallback evidence.
