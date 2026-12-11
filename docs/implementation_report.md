# Implementation report

## Design and inputs

- Tiny Tapeout GF Verilog template commit
  `e0d770f2c5683019858465324f6a4c36e94504db`.
- Top `tt_um_ducphong135_ternary_dot`, with `src/project.v` as its sole RTL
  source. Project metadata selects one standard GF180 tile and 10 MHz.
  The LibreLane source configuration independently sets `CLOCK_PORT=clk`
  and `CLOCK_PERIOD=100` ns.
- Provider workflow `TinyTapeout/tt-gds-action@ttgf26c`, with GF180
  `gf180mcuD` and LibreLane 3.0.14. The local configuration generator uses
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

## Physical build and evidence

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
| C4 One-tile fit | Pending physical reports |
| C5 Timing and signoff | Pending physical reports and provider precheck |
| C6 Gate-level and documentation | Documentation and reference delivered. Hardened-netlist regression pending |
| C7 Silicon | Deferred |
