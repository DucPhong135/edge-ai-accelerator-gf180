# Active baseline RTL

This folder contains the six active baseline RTL source files, moved here on December 8, 2026. Their contents are unchanged by relocation. The working tree is based on HEAD `9b7c4c5441c83268b3e53596b471a4e92a3e2ab5`; HEAD alone does not identify the uncommitted implementation.

| File | Purpose |
|---|---|
| `project.v` | Tiny Tapeout top and module connections |
| `controller.v` | Command control, operand counts/addresses, pipeline validity and result-byte selection |
| `activation_buffer.v` | 48-byte activation store with two reads |
| `weight_buffer.v` | 72-byte weight store with a pair read |
| `mac_pe.v` | Signed multiply/product register and INT32 accumulator |
| `mac_array.v` | Four PEs with operand broadcast |

The simulator and provider source lists select these files directly. There are no duplicate baseline modules in the parent `src/` folder. `SHA256SUMS.txt` records the unchanged RTL hashes. Baseline test sources are in `test/baseline/`. Option A RTL is in `src/option_a/` and shares this folder's `weight_buffer.v`.

Build configuration remains under `src/`; its source entries point into `baseline/`. The qualified baseline archive and historical physical evidence remain unchanged. Relocation updates paths only, with no RTL logic or test-expectation changes. See `docs/verification_report.md` for regression evidence.
