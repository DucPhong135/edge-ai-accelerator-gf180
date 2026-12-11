# Ternary Dot-Product Accelerator

A one-tile Tiny Tapeout GF180 project with one signed 16-bit accumulator.
Present one signed INT8 activation and one ternary weight per eligible rising
edge. The weight selects addition, subtraction or hold. The result wraps modulo
65536. The physical clock constraint is 20 ns (50 MHz). Post-route setup passes
the typical and fast corners. Slow-corner setup failures are reported and
are non-blocking for CI by owner decision. The preserved 10 MHz build
closed setup and hold at every tested corner.

See [operation and pinout](docs/info.md) and the
[implementation report](docs/implementation_report.md).

## Run the regression

Install Icarus Verilog and make, then run from the project root:

```sh
python -m pip install -r test/requirements.txt
cd test
make
python -m cocotb_tools.check_results results.xml
```

Run the software demonstration with `python test/ternary_reference.py`. It
prints low byte `0x91`, high byte `0x00`, and signed result 145.

The GitHub push workflows run the RTL tests and official Tiny Tapeout GF180
hardening. Successful GDS generation starts the provider precheck and the
functional gate-level regression. The GDS workflow uploads reports and
generated submission-format artifacts.
