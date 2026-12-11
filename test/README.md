# Accelerator tests

The Cocotb sources are grouped by design:

Active baseline RTL is in [`../src/baseline/`](../src/baseline/). Option A RTL is in `../src/option_a/` and shares the baseline weight buffer. The Makefile selects these paths explicitly.

- [`baseline/`](baseline/) contains the qualified dense design's smoke, MAC, operand, controller and dense-convolution tests, its host driver and Verilog harnesses.
- [`option_a/`](option_a/) contains the Option A tests, host driver and harness.
- [`golden_model.py`](golden_model.py) remains shared and unchanged. The Makefile, requirements, generated netlist and simulation artifacts stay in this directory.

## Setting up

Run from `test/` using the pinned WSL toolchain. The [Makefile](Makefile) selects the Verilog top, Python test module, and build directory for each suite.

## How to run

Run all six RTL suites with one command.

```sh
make test-all
```

| Command | Coverage |
| --- | --- |
| `make` or `make smoke` | Baseline pin-level smoke tests |
| `make mac` | Standalone MAC array |
| `make operands` | Operand buffers and addressing |
| `make controller` | Controller and datapath timing |
| `make dense` | Baseline convolution regression, including 1,000 seeded cases |
| `make option-a` | Option A integration, including activation prefetch |

Phase-numbered commands from the verification reports still work as aliases. The smoke suite writes `results.xml`. Each other suite writes `results.xml` within its own `sim_build/` subdirectory.

The GitHub workflows build Option A. The RTL job selects `SUITE=option-a`. The GDS job uses the Option A top and sources in `info.yaml`, and its gate job uses the pin-only Option A suite. CI sets `COCOTB_RESULTS_FILE=results.xml` for artifact collection.

For Option A gate-level simulation, copy `tt_um_edge_ai_accelerator_a.v` from the build's `tt_submission` artifact to `test/gate_level_netlist.v`. Set `PDK_ROOT` to the directory containing `gf180mcuD` at the revision recorded in the artifact's `pdk.json`. From `test/`, run:

```sh
SUITE=option-a COCOTB_RESULTS_FILE=results.xml GATES=yes make -B
python -m cocotb_tools.check_results results.xml
```

The pin-only test checks signed results, retained weights, context isolation, concurrent refill, E37 completion, addressed bytes and reset without referencing internal RTL signals. Running `make -B sim SUITE=option-a GATES=yes` without a results-file override writes `sim_build/option_a_gl/results.xml`. Plain `make` and `make smoke` still select the baseline suite and require a baseline netlist for gate simulation.

If you wish to save the baseline waveform in VCD format instead of FST format, edit `baseline/tb.v` to use `$dumpfile("tb.vcd");` and then run:

```sh
make -B FST=
```

This will generate `tb.vcd` instead of `tb.fst`.

## How to view the waveform file

Using GTKWave

```sh
gtkwave tb.fst baseline/tb.gtkw
```

Using Surfer

```sh
surfer tb.fst
```
