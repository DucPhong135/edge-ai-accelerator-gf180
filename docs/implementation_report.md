# Implementation report

## 50 MHz configuration

This configuration uses a 20 ns clock period and a standard GF180 `1x1`
tile. The metadata is 50,000,000 Hz. There are no RTL or pinout changes
from the preserved 10 MHz reference at commit `fab731d`. The provider
template sets input and output delays to 20% of the clock period, so the
STA delay budget is 4 ns at each interface boundary. Loads and clock
uncertainty retain the template defaults.

The period-only experiment failed slow-corner setup with −5.641 ns worst
slack. LibreLane's `DELAY 0` synthesis strategy and post-global-routing
timing repair reduced the worst failure to −0.703 ns. The user approved
making only slow-corner setup non-blocking for GitHub Actions. STA still
reports all nine corners. Typical and fast setup, all hold checks, and
electrical and physical checks retain their acceptance criteria.
50 MHz all-corner setup closure remains open.

| Post-route check | Local result |
| --- | --- |
| Worst typical setup slack | +7.437 ns at max RC |
| Nominal typical setup slack | +7.603 ns |
| Worst fast setup slack | +10.364 ns at max RC |
| Slow setup slack, min / nom / max RC | −0.184 / −0.389 / −0.703 ns |
| Slow setup TNS, min / nom / max RC | −0.586 / −1.442 / −2.659 ns |
| Worst hold slack | +0.541 ns, with zero hold TNS at all corners |
| Slew, capacitance and fanout | Zero violations at all nine corners |
| Routing DRC, Magic DRC, Netgen LVS and antenna | Zero reported violations or mismatches |
| Non-filler physical standard cells | 769 cells, 10,962.80 µm², 21.10% core utilization |
| Remaining area before fill | 41,004.17 µm² (78.90% of the core) |

The worst slow setup path starts at weight bit `uio_in[0]` and ends at an
accumulator register. Data arrives at 21.008 ns for a required time of
20.306 ns. Local trial evidence is at `runs/50mhz-timing/final/metrics.json`
and `runs/50mhz-timing/57-openroad-stapostpnr/`. The flow retains the
official provider precheck and gate-level jobs. See the GDS workflow
run associated with the commit for those job results and artifacts.
Use the commands below with this revision's tracked 20 ns configuration
to reproduce the 50 MHz build.

## Preserved 10 MHz reference and shared design inputs

- Tiny Tapeout GF Verilog template commit
  `e0d770f2c5683019858465324f6a4c36e94504db`.
- Top `tt_um_ducphong135_ternary_dot`, with `src/project.v` as its sole RTL
  source. Project metadata selects one standard GF180 tile and 10 MHz.
  The LibreLane source configuration independently sets `CLOCK_PORT=clk`
  and `CLOCK_PERIOD=100` ns.
- Provider workflow `TinyTapeout/tt-gds-action@ttgf26c`, with GF180
  `gf180mcuD` and LibreLane 3.0.14. The GDS job and local configuration generator use
  Tiny Tapeout support tools commit `53ac72e47ea11d042505263ca35e0a7683d12a86`.
- LibreLane 3.0.14 selects Ciel GF180 PDK revision
  `54435919abffb937387ec956209f9cf5fd2dfbee`.
- The ternary project uses a separate branch and a template-based checkout.
  The branch runs build, precheck and gate tests. It omits the optional
  GitHub Pages viewer deployment because the remote also hosts the
  convolution project.

## Functional verification

Python 3.11.14, Cocotb 2.1.0 and Icarus Verilog 13.0 (devel), driven by the Cocotb Python
runner in the LibreLane 3.0.14 Linux image. All 8 tests passed. The results are
in `runs/cocotb/rtl/results.xml` in the local checkout. The Makefile and
GitHub test workflow run the same test module.

| Contract tests | Evidence |
| --- | --- |
| V01, V13 | Reset from nonzero, synchronous reset, reset priority, and readout with no rising edge |
| V02, V03 | 768 legal one-term cases and 256 reserved-code cases |
| V04, V08 | Signed limits, zeros, both result bytes and both constant-zero output buses |
| V05, V11 | Three independent vectors, consecutive accepting edges and intermediate low-byte comparisons |
| V06, V07 | Valid and enable holds, enabled clear priority, and restart |
| V09, V12 | Exact signed results at 255 terms and wrap in both directions |
| V10 | 10,000 modeled edges, comparing both output bytes. Seeds 42, 180, 2026 and 20261211, 2,500 edges per seed |

Run the executable reference with `python test/ternary_reference.py`.
The four-term example returns 145 (`0x0091`).

## Local GF180 synthesis

Verilator 5.044 reported zero RTL lint errors and warnings. Yosys 0.62
(7326bb7d6641500ecb285c291a54a662cb1e76cf) reported zero check problems.
The mapped netlist contains 202 GF180 7-track standard cells, including
16 sequential cells and 16 tie cells, with a total reported cell area of
4,331.1296 µm². The report is
`runs/wokwi/06-yosys-synthesis/reports/stat.rpt`. The generated GF180
`1x1` floorplan uses a 346.64 × 160.72 µm die and a 51,966.97 µm² core.
The resolved clock period is 100 ns.

## Local implementation and signoff

The initial route recorded up to 63 transition violations, despite setup and
hold closure. Post-global-routing design repair at the slow max-RC corner
with a 20% slew margin eliminated the violations. The tracked configuration
also enables mandatory setup, slew and capacitance checks at all reported
corners. The clock, I/O constraints, die size, pins and RTL are identical
to the initial implementation.

The repaired legal layout has 671 non-filler standard cells including tap,
endcap and tie cells, with 8,238.59 µm² of cell area. Those cells occupy
15.85% of the 51,966.97 µm² core (339.92 × 152.88 µm). An additional 925
filler cells bring the all-instance count to 1,596. Global routing reported
zero overflow and 4.11% overall resource use after the repair pass.
Detailed routing, Magic DRC, Netgen LVS and final antenna checks reported
zero violations. Setup and hold TNS are zero at every corner. Final slew,
capacitance and fanout counts are zero at every corner.

| Extraction / PVT corner | Setup worst slack (ns) | Hold worst slack (ns) |
| --- | ---: | ---: |
| nom_tt_025C_3v30 | 52.878 | 1.058 |
| nom_ss_125C_3v00 | 45.961 | 2.383 |
| nom_ff_n40C_3v60 | 55.832 | 0.489 |
| min_tt_025C_3v30 | 52.925 | 1.052 |
| min_ss_125C_3v00 | 46.050 | 2.371 |
| min_ff_n40C_3v60 | 55.861 | 0.485 |
| max_tt_025C_3v30 | 52.820 | 1.066 |
| max_ss_125C_3v00 | 45.854 | 2.399 |
| max_ff_n40C_3v60 | 55.797 | 0.494 |

The worst setup path is the byte-select input `uio_in[4]` to `uo_out[4]`.
The data arrival is 33.896 ns (20 ns external input delay and 13.896 ns
internal path delay). Required time is 79.750 ns after the 20 ns external
output delay and 0.250 ns uncertainty are deducted from the 100 ns period.
The worst hold path is internal accumulator flip-flop feedback.
The only unannotated drivers are the three unused input pins.

The same eight functional Cocotb tests passed on the repaired powered
netlist, including the 10,000 seeded cases. Local gate-level XML is at
`runs/cocotb/gl-slew-repair/results.xml`. The local repair evidence is at
`runs/slew-repair/final/metrics.json` and
`runs/slew-repair/56-openroad-stapostpnr/`. The final directory includes
GDS, DEF, LEF, powered and unpowered Verilog, SDC and parasitic views.

KLayout DRC and stream-out XOR are off in the inherited TT template
configuration. The GF180 precheck is a separate provider job. The local
Magic DRC and Netgen LVS checks ran on the repaired design.

## Reproducing the build

The GitHub workflow runs the pinned official GF180 action. With the Tiny
Tapeout support tools checked out at `tt/`, their Python requirements
installed, and the compatible LibreLane and Ciel environment available, the
equivalent commands are:

```sh
python tt/tt_tool.py --pdk gf180mcuD --create-user-config
mkdir -p runs/wokwi
python -m librelane --pdk gf180mcuD --pdk-root "$PDK_ROOT" \
  --run-tag wokwi --force-run-dir runs/wokwi src/config_merged.json
```

Review `runs/wokwi/resolved.json` for the applied configuration and
`runs/wokwi/final/` for final design views. The remote action uploads
`GDS_logs` and `tt_submission` artifacts. GDS, precheck and gate-level
tests report independent job outcomes. Gate-level simulation uses functional
cell models and has no timing annotation.

| Closure criterion | Status |
| --- | --- |
| C1 Scope and interface | Closed under the contract defaults for the separate ternary project |
| C2 RTL and metadata | Implemented |
| C3 Functional verification | Closed. RTL regression, mapped synthesis and lint passed |
| C4 One-tile fit | Closed locally. Legal one-tile placement and route |
| C5 Timing and signoff | Local timing, electrical, DRC, LVS and antenna passed. See the GDS workflow for provider precheck status |
| C6 Gate-level and documentation | Closed locally. All eight functional gate-level tests passed. Documentation and reference delivered |
| C7 Silicon | Deferred |
