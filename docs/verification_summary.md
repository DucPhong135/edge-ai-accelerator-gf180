# Verification summary

Generated 2026-12-08T01:38:49+07:00. This is a snapshot of the available files.

## Cocotb functional tests

These simulations check the accelerator’s behavior. Each row counts test functions in its XML file.

| Suite | Purpose | Passed | Failed | Skipped | Report |
|---|---|---:|---:|---:|---|
| Dense convolution | End-to-end convolution through the pins | 5 | 0 | 0 | [XML](D:/Edge_AI_accelerator/test/sim_build/dense/results.xml) |
| Wrapper RTL | Commands, result readout and wrapper behavior | 2 | 0 | 0 | [XML](D:/Edge_AI_accelerator/test/results.xml) |
| MAC array | Signed multiply and accumulation | 4 | 0 | 0 | [XML](D:/Edge_AI_accelerator/test/sim_build/mac/results.xml) |
| Operand buffers | Operand loading and address sequence | 2 | 0 | 0 | [XML](D:/Edge_AI_accelerator/test/sim_build/operands/results.xml) |
| Controller | Control, pipeline and readout timing | 3 | 0 | 0 | [XML](D:/Edge_AI_accelerator/test/sim_build/controller/results.xml) |
| Gate-level pins | Pin tests against a mapped netlist | 2 | 0 | 0 | [XML](D:/Edge_AI_accelerator/test/sim_build/gl/results.xml) |

The dense suite includes randomized cases inside a test function. The XML count therefore does not equal the number of convolution cases. See the detailed verification report for the seed, case count and coverage.

## Physical implementation

Run directory: `D:\Edge_AI_accelerator\runs\phase6-dense-r1`

Clock constraint: 40 ns. Positive timing slack means the reported path meets that constraint.

| Measure | Result | Meaning |
|---|---:|---|
| Synthesized cell count | 6,088.000 cells | Mapped cells before physical design |
| Synthesized cell area | 76,884.989 µm² | Area before placement and routing |
| Post-route standard-cell area | 102,767.000 µm² | Standard cells after routing |
| Core utilization | 33.982 % | Share of core area occupied by standard cells |
| Worst setup slack | 15.403 ns | Margin before a signal arrives too late |
| Worst hold slack | 0.114 ns | Margin before a signal changes too early |
| Detailed-routing violations | 0.000 violations | Router checks at the reported stage |
| Magic DRC errors | 0.000 errors | Layout design-rule check |
| LVS errors | 0.000 errors | Layout-to-netlist connectivity comparison |
| Maximum slew violations | 2,114.000 violations | Electrical transition limits, requiring review even when the flow completes |
| Maximum capacitance violations | 9.000 violations | Electrical load limits, requiring review even when the flow completes |

Timing values above come from the post-route report. Missing metrics mean the relevant report is unavailable, incomplete, or uses a different format.

### Remaining physical checks

Check the final flow log and provider precheck before treating the design as physically verified. LVS, provider checks and final artifact generation require their own completed reports.

- [Physical flow log](D:/Edge_AI_accelerator/runs/phase6-dense-r1/flow.log)
- [Post-route timing details](D:/Edge_AI_accelerator/runs/phase6-dense-r1/55-openroad-stapostpnr/state_out.json)
- [Detailed verification report](D:/Edge_AI_accelerator/docs/verification_report.md)

## Refresh this report

From the project directory, run:

```powershell
python scripts/verification_summary.py
```

Use `--run` and `--output` to select another LibreLane run and output file. Cocotb paths refer to the current workspace results, which can be overwritten by later test runs.
