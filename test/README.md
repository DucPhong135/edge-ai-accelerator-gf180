# Simulation

Use Icarus Verilog and Python 3.11. Install `requirements.txt`, run `make`
from this directory, then check `python -m cocotb_tools.check_results results.xml`.

For functional gate-level simulation, copy the official flow's powered netlist
to `gate_level_netlist.v`, set `PDK_ROOT` to the directory containing
`gf180mcuD`, then run `make GATES=yes` and check the results XML. The same
port-level tests run against both designs. The gate run uses the template's
standard-cell models with functional settings and has no SDF back-annotation.
