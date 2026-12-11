# Verification report

### GitHub Actions configured for Option A

At the user's request, changed `info.yaml` to `tt_um_edge_ai_accelerator_a` with the five Option A modules and shared baseline weight buffer. The RTL workflow selects `SUITE=option-a`, and the GDS workflow's gate-level action selects the pin-only Option A suite. Both use `COCOTB_RESULTS_FILE=results.xml` for the official result collector. The Makefile now accepts that environment override. The GDS action explicitly selects LibreLane 3.0.14 with GF180 `4x4`, a 40 ns clock and both post-global-routing repair flags. Baseline RTL and explicit baseline test targets are retained.

Regenerated the root GF180 configuration and passed port and documentation checks. Checked source existence, source-list equality, top module, clock, repair flags and workflow test selections. Ran the GitHub-equivalent RTL test selection locally, with 7/7 tests passing, and the gate selection against the existing powered GF180 netlist, with 1/1 passing. Both wrote and validated `test/results.xml`. A local script initially selected a Python environment without Cocotb for the result checker. Corrected its PATH and completed XML validation and gate testing. [Reproduction script](../runs/option-a-ci-check/verify.sh) · [RTL results](../runs/option-a-ci-check/rtl.xml) · [Gate results](../runs/option-a-ci-check/gates.xml)

Remote execution remains pending a commit and push or manual workflow trigger on GitHub. The workflows use GitHub-hosted Ubuntu runners. Workspace HEAD is `9b7c4c5441c83268b3e53596b471a4e92a3e2ab5` with uncommitted changes and untracked implementation files. No push or remote workflow execution occurred. The prior GDS/precheck evidence applies to the same candidate RTL. Slow-corner setup and electrical closure remain open, and selecting Option A for CI does not close fabrication release qualification.

### Option A remaining flow and GitHub readiness checkpoint

The user approved deferring slow-process setup closure while completing the remaining checks. Continued the repaired 40 ns GF180 build from `OpenROAD.IRDropReport` through the end of the Classic flow using `bash runs/option-a-gf180.ey5aNx/run-remaining-flow.sh`. The flow exited 0 with its existing typical-corner setup filter and all-corner hold filter. Magic DRC reported zero errors, extraction reported zero illegal overlaps, and Netgen LVS reported zero device, net, property and pin differences. GDS and LEF generation completed. Slow-corner setup and electrical violations remain reported. [Command](../runs/option-a-gf180.ey5aNx/remaining-flow-command.txt) · [Flow log](../runs/option-a-gf180.ey5aNx/remaining-flow.log) · [Final GDS](../runs/option-a-gf180.ey5aNx/remaining-flow/final/gds/tt_um_edge_ai_accelerator_a.gds) · [Metrics](../runs/option-a-gf180.ey5aNx/remaining-flow/final/metrics.json)

**Provider precheck passed 13/13 checks.** Used the local support-tools precheck revision `53ac72e47ea11d042505263ca35e0a7683d12a86`, with the GF180 precheck PDK revision `e8daeda73ca8f5814dbc0b11d1d05802251a3750` selected by `tt-gds-action/precheck@ttgf26c`. The initial run failed while the deck's memory logger attempted to execute missing `pmap`. Retried the unmodified deck with `procps` added to the local Nix environment. Both KLayout GF180 DRC and antenna checks returned zero violations. The provider GDS hash matches the final flow GDS. [Reproduction script](../runs/option-a-gf180.ey5aNx/provider-run.sh) · [Local environment](../runs/option-a-gf180.ey5aNx/provider-env.nix) · [Precheck results](../runs/option-a-gf180.ey5aNx/provider/checker/reports/results.md) · [Retry log](../runs/option-a-gf180.ey5aNx/provider-retry.log)

**Functional regression passed.** Added a pin-only Option A test and powered-netlist harness support. Ran it against both RTL and the final GF180 powered netlist, one passing test each. This covers signed convolution, retained weights, context isolation, concurrent refill, E37 completion, addressed readout and reset. Gate simulation uses functional models and a slow clock, without SDF annotation. All six existing RTL suites passed again with 23 tests, including 1,000 baseline seeded comparisons at seed 60824 and the seven Option A tests at tensor seed 71208. The candidate's separate 1,000-case qualification remains pending. Replaced the datasheet placeholders and passed the Tiny Tapeout documentation validator. [Pin-test runner](../runs/option-a-gf180.ey5aNx/check-pins.sh) · [Gate XML](../runs/option-a-gf180.ey5aNx/pin-test-gates/results.xml) · [RTL regression log](../runs/option-a-gf180.ey5aNx/rtl-regression.log)

**GitHub configuration decision remains open.** The root `info.yaml` and default CI/gate-level command still select the dense baseline. Publishing Option A requires choosing its top and six-source manifest and configuring the RTL and gate jobs to select `SUITE=option-a`, with `COCOTB_RESULTS_FILE=results.xml` for the action's result collector. The actual attribution in `info.yaml` also needs confirmation. Workspace HEAD remains `9b7c4c5441c83268b3e53596b471a4e92a3e2ab5` with uncommitted changes and untracked source/test directories. Nothing was pushed or submitted. Slow-corner setup, electrical closure, full candidate qualification, release selection, quote, board compatibility and fabrication authorization remain open.

### Option A post-global-routing repair at 40 ns

Enabled `RUN_POST_GRT_DESIGN_REPAIR` and `RUN_POST_GRT_RESIZER_TIMING` in `src/config.json` at the user's request. Default configuration regeneration confirmed both flags propagate through Tiny Tapeout config generation. The GF180 GitHub action generates this config before hardening. Its current provider manifest selects the dense baseline. Option A selection for that workflow still requires updating its top and source manifest, and candidate qualification remains open.

The initial full rerun under `runs/option-a-gf180.TvADrB` was stopped during repeated post-CTS optimization. Comparison confirmed the same RTL and identical configuration except the two requested flags. Resumed the existing 40 ns global-route checkpoint under `runs/option-a-gf180.ey5aNx` using `bash runs/option-a-gf180.ey5aNx/run-grt-repair.sh`. Both post-global-route repair stages executed, followed by detailed routing, extraction and nine-corner STA. The continuation exited 0 using the previously pinned LibreLane 3.0.14 image and GF180 PDK. Workspace HEAD remained `9b7c4c5441c83268b3e53596b471a4e92a3e2ab5` with uncommitted changes. [Command](../runs/option-a-gf180.ey5aNx/grt-repair-command.txt) · [Input hashes](../runs/option-a-gf180.ey5aNx/grt-repair-inputs.sha256) · [Log](../runs/option-a-gf180.ey5aNx/grt-repair.log)

Worst setup slack improved from −13.2986 ns to −8.3115 ns at `max_ss_125C_3v00`. Worst-corner setup TNS improved from −2,617.51 ns to −893.21 ns. Worst hold slack was +0.4260 ns, with zero hold violations. Worst electrical counts changed from 1,606 to 560 slew violations and from 9 to 6 capacitance violations. Fanout violations remained 93. Router DRC and antenna violation counts were zero, with zero critical disconnected pins. Standard-cell utilization was 35.94%. Setup and electrical closure remain **Open**. The run stopped after STA, with GDS, sign-off DRC, LVS and provider checks pending. [STA summary](../runs/option-a-gf180.ey5aNx/grt-repair/17-openroad-stapostpnr/summary.rpt) · [Metrics](../runs/option-a-gf180.ey5aNx/grt-repair/final/metrics.json)

**Current GF180 target, December 11, 2026.** Place and route uses 40 ns (25 MHz). Option A completed routing and nine-corner extracted STA at 40 ns with −13.2986 ns worst setup slack. GF180 physical qualification is pending. [Contract](project_contract.md) · [40 ns routed result](#option-a-gf180-placement-routing-and-extracted-sta-at-40-ns)

## Project setup

- The workspace was empty before setup. The official [SKY Verilog template](https://github.com/TinyTapeout/ttsky-verilog-template/tree/9b7c4c5441c83268b3e53596b471a4e92a3e2ab5) was imported at Git revision `9b7c4c5441c83268b3e53596b471a4e92a3e2ab5`. The working tree contains local setup changes. The RTL, example testbench, test requirements and official workflow files match the template.
- The template targets `sky130A` in its GDS workflow. Its `ttsky27a` action ref resolved to [`c3bc88b5690120c76e1dbd802544452cd36fa40c`](https://github.com/TinyTapeout/tt-gds-action/tree/c3bc88b5690120c76e1dbd802544452cd36fa40c). That action defaults to LibreLane `3.0.17` for hardening and specifies `0536d02d875c8f67dd7cca3902ac457e62f20005` for the SKY130 provider precheck PDK. The hardening PDK revision must be captured from a real run.
- Local support tools are at [`53ac72e47ea11d042505263ca35e0a7683d12a86`](https://github.com/TinyTapeout/tt-support-tools/tree/53ac72e47ea11d042505263ca35e0a7683d12a86). Their SKY130 tile table defines `8x2` as `1378.16 × 225.76 µm` and supplies `tt_block_8x2_pg.def`. The project clock metadata is `25000000` Hz and the LibreLane clock constraint is `40` ns on `clk`.
- The setup builds the template example `tt_um_example` from `src/project.v`. The metadata author is a local project label. Release attribution, the accelerator module name and final pin descriptions remain open implementation or release tasks. The template drives all outputs and uses active-high `uio_oe`. The shuttle-specific wrapper behavior and accelerator pin directions still require implementation and testing.
- The attached documents were copied verbatim and their SHA-256 hashes compared. The sole active technical specification is `docs/project_contract.md`. `AGENTS.md` governs local execution and review.

## Provider configuration check

The provider's `--create-user-config` command completed with the local support tools and checked the example wrapper ports using YoWASP Yosys `0.55.0.0.post944`. The generated `src/config_merged.json` contains `tt_um_example`, `dir::project.v`, `DIE_AREA = 0 0 1378.16 225.76`, the pinned support tools' `8x2` DEF, and `clk` at `40` ns. LibreLane `3.0.17` starts in the workspace-local Python environment. See `.toolchain/setup-flow.log` for command output.

Run from the repository root in Ubuntu WSL on this workstation.

```bash
source .toolchain/flow/bin/activate
python -m librelane --version
python tt/tt_tool.py --pdk sky130A --create-user-config
```

## Simulation smoke test

The stock template test passed on December 7, 2026, under WSL 2 with Ubuntu 22.04.5 LTS, CPython 3.11.18, GNU Make 4.3, Icarus Verilog 11.0 (`11.0-1.1`), and cocotb 2.1.0. The executable for the Ubuntu Icarus package and its companion `vvp` are exposed through workspace-local launchers. The simulator ran one example adder test with zero failures, random seed `1796622321`, and 100,000 ns simulated time. The initial invocation exposed a missing local `vvp` launcher. A rerun with the launcher passed.

Run from the repository root in Ubuntu WSL on this workstation.

```bash
export PATH="$PWD/.toolchain/bin:$PWD/.toolchain/venv/bin:$PATH"
cd test
make -B
python -m cocotb_tools.check_results results.xml
```

Recorded setup evidence is in `.toolchain/template-smoke.log`. The Phase 1 rerun refreshed `test/results.xml` and `test/tb.fst`.

## Phase 1 handoff — December 7, 2026

### Implementation — Closed

`mac_array` exposes the rising-edge `clk`, the shared `issue`, `accumulate` and `clear_acc` controls, the signed INT8 inputs `act0`, `act1`, `weight0` and `weight1`, and the signed INT32 outputs `acc00`, `acc01`, `acc10` and `acc11`. Lane order is spatial position first and output channel second. Each `mac_pe` receives `act` and `weight` with the same shared controls and exposes `acc`.

Each PE registers its signed INT16 product on `issue`. On `accumulate` it adds the sign-extended pre-edge product, including when it captures a new product on the same edge. Synchronous `clear_acc` overrides both strobes, zeros the sum and holds the product bits. The driving logic owns pending validity and drops it on clear. The accumulator holds between bursts.

The opt-in `phase1-mac` target uses only `src/mac_pe.v` and `src/mac_array.v`. It selects `mac_array` and `test_mac` and writes results under `test/sim_build/mac`. The stock RTL run still compiles `src/project.v` and `test/tb.v` and runs `test.test_project`. The stock gate-level branch was checked by inspection.

### Verification — Closed for Phase 1 RTL

Tested the dirty `main` working tree at template HEAD `9b7c4c5441c83268b3e53596b471a4e92a3e2ab5`. `test/Makefile` is modified, the two MAC source files and `test/test_mac.py` are untracked, and the pre-existing setup changes are still present. The handoff report is also untracked. The Phase 1 source was not committed.

| Final tested file | SHA-256 |
|---|---|
| `src/mac_pe.v` | `4d46847ee1232017557b51bfc6cc4765b0361f86585fc8d8467edfc7d8c92d4b` |
| `src/mac_array.v` | `d94e38d543f81b8db50f58d6aa6f55a854fa484d02fa920f2ceaf5e9c6de9973` |
| `test/test_mac.py` | `e4967a60ff6a1a087b120a6035836383c360fdffdd1ed007ac6471dd54ec2cac` |
| `test/Makefile` | `294d38dc0c0685e914a14a0db3a35e595e19acec9a1c5b1a12b892688168f304` |

Ran on Ubuntu 22.04.5 LTS under WSL 2 (`5.15.167.4-microsoft-standard-WSL2`), GNU Make 4.3, Icarus Verilog and `vvp` from package `11.0-1.1`, and cocotb 2.1.0. The workspace Python CLI reported CPython 3.11.18. The simulator log reported 3.11.14 for the interpreter and showed `libpython3.11.so.1.0` loaded from the 3.11.18 installation. The logs also show a startup `vpi_iterate` warning and a Make timestamp-skew warning on the MAC reruns. The final forced rebuild invoked Icarus for both tops, then ran both simulations and both XML checks successfully.

Final commands from the repository root in WSL follow. Pass 1 and its review-fix rerun used `make phase1-mac` for the directed target.

```bash
export PATH="$PWD/.toolchain/bin:$PWD/.toolchain/venv/bin:$PATH"
cd test
make -B phase1-mac
python -m cocotb_tools.check_results sim_build/mac/results.xml
make -B
python -m cocotb_tools.check_results results.xml
```

| Check | Final result | Cocotb seed | Evidence |
|---|---|---:|---|
| Directed MAC | 4 passed, 0 failures, 0 errors, 0 skips, 260 ns | `1796625077` | [MAC XML](../test/sim_build/mac/results.xml) |
| Stock template smoke | 1 passed, 0 failures, 0 errors, 0 skips, 100,000 ns | `1796625088` | [Template XML](../test/results.xml) and `test/tb.fst` |

The MAC vectors are deterministic. `test_lane_mapping_and_back_to_back_issue` checks all four lanes at each edge against the brief's asymmetric E1–E4 trace. `test_signed_extrema_use_full_accumulator_width` checks −128 and 127 on both input types and sums of 49,152 and −48,768. `test_bubbles_drain_retention_and_cancellation` checks skipped issues, drain, retention between bursts, zero operands and cancellation. `test_clear_wins_with_a_pending_product` checks synchronous startup and mid-stream clear, suppression of both stage writes and resumption with a fresh product.

Pass 1 initially passed 4 MAC tests and 1 template smoke test. The independent reviewer found one coverage gap at `test/test_mac.py:119–125` before the fix. The next issue could overwrite the product register before the initial test observed an erroneous capture during clear. The fix checks all four product registers against the independently calculated pending products without requesting an invalid accumulation. The reviewer closed the finding on re-review after both simulations and XML checks passed again. There were no further findings in the RTL, test expectations or Makefile. See the [initial run](../.toolchain/phase1-pass1.log) and [review-fix run](../.toolchain/phase1-pass1-review-fix.log).

Pass 2 added 12 comment lines. A line-by-line comparison confirmed that removing those insertions reproduces every pre-comment line across the four tested files. Both simulations and XML checks passed again after the comment pass. See the [final run log](../.toolchain/phase1-pass2.log).

Controller validity and reset integration, operand addressing, wrapper pin and E0–E38 command timing, gate-level simulation and SKY130 physical verification are deferred. Phase 2 has not started.

## Phase 2 handoff — December 7, 2026

### Implementation — Closed

Phase 2 implements the dense operand portion of `controller`, a 48-byte activation buffer with two simultaneous combinational reads, and a 72-byte weight buffer organized as 36 pairs with byte-selective writes and one combinational pair read.

| Module or boundary | Interface for Phase 3 |
|---|---|
| `controller` inputs | Rising-edge `clk`, synchronous `clear_operands`, decoded `load_act` and `load_weight` requests, and `advance_issue`, each one bit. Drive exclusive load requests and schedule issue separately. |
| `controller` load outputs | One-bit `act_write_en` and `weight_write_en`. `act_write_addr[5:0]` and `weight_write_addr[6:0]` are the current `act_count[5:0]` and `weight_count[6:0]`. Use an address for writing only when its enable is high. Full counts are 48 and 72. |
| `controller` read outputs | `act_addr0[5:0]`, `act_addr1[5:0]`, `weight_pair_index[5:0]` and one-bit `last_iteration`. |
| `activation_buffer` | Inputs `clk`, `write_en`, `write_addr[5:0]`, `write_data[7:0]`, `read_addr0[5:0]` and `read_addr1[5:0]`. Outputs `act0[7:0]` and `act1[7:0]` feed the corresponding MAC operands. |
| `weight_buffer` | Inputs `clk`, `write_en`, `write_addr[6:0]`, `write_data[7:0]` and `pair_index[5:0]`. Outputs `weight0[7:0]` and `weight1[7:0]` are the even and odd bytes of the selected pair. Both buffers receive the shared `write_data`. |

A qualified load stores at the pre-edge count and increments that count on the same edge. Clear disables both writes and resets the counts and read position on the rising edge. The payload registers retain their bits. Phase 3 will qualify compute on both full counts so only newly loaded data is used after clear.

The MAC interface sees the current four operand bytes before issue. An issue edge advances the read addresses for the next iteration, with left activation jumps from 11 to 16 and from 27 to 32. The final position holds at activation addresses 43 and 47 and weight-pair index 35 until clear. The forthcoming controller will use `last_iteration` to enter DRAIN after the final issue and clear the operand state on E37.

### Verification — Closed for Phase 2 RTL

Tested the dirty `main` working tree at template HEAD `9b7c4c5441c83268b3e53596b471a4e92a3e2ab5`. The three Phase 2 RTL files, `test/tb_operands.v`, `test/test_operands.py` and this report are untracked. `test/Makefile` has the Phase 2 addition on top of the Phase 1 changes. The Phase 1 RTL and test hashes match their handoff. Removing the Phase 2 branch and target from the Makefile reproduces the Phase 1 Makefile hash. No commit was created.

| Final tested file | SHA-256 |
|---|---|
| `src/controller.v` | `76c1582352d4c998aabb6969f38d055ee508ef6a24aecb400dee2fb8bb361bf8` |
| `src/activation_buffer.v` | `0a924e4af33de7e1fe5029c8c38165cb0e341d03ab0f485de98937b68e3549cf` |
| `src/weight_buffer.v` | `058ef724194eed01d06579f0c6c8b473b4c8630902980eb82dc282a037f46e1a` |
| `test/tb_operands.v` | `f94689c1f239302c400ca440a3ad0b6e23d6c142a1b16feb655cd5eb0421b4d1` |
| `test/test_operands.py` | `025e1294273db002d4a087e3bb75865e563a90ca2b03701d369e229e44361c89` |
| `test/Makefile` | `8f8254457afe3498acc93a95df33f2f537bc3af0c13a9cde4e4b39daba3786f8` |

Ran on Ubuntu 22.04.5 LTS under WSL 2 (`5.15.167.4-microsoft-standard-WSL2`) with GNU Make 4.3, Icarus Verilog and `vvp` 11.0 (`11.0-1.1`), and cocotb 2.1.0. The Python CLI reported CPython 3.11.18. The simulator reported 3.11.14 for the interpreter and logged loading `libpython3.11.so.1.0` from the 3.11.18 installation. The final log includes startup `vpi_iterate` warnings and a Make timestamp-skew warning on the MAC target. The log confirms all three forced recompiles, and all three simulations and XML checks completed successfully.

Commands from the repository root in WSL for Pass 1, the review-fix rerun and Pass 2 follow.

```bash
set -eo pipefail
export PATH="$PWD/.toolchain/bin:$PWD/.toolchain/venv/bin:$PATH"
cd test
make -B phase2-operands
python -m cocotb_tools.check_results sim_build/operands/results.xml
make -B phase1-mac
python -m cocotb_tools.check_results sim_build/mac/results.xml
make -B
python -m cocotb_tools.check_results results.xml
```

| Check | Final result | Cocotb seed | Evidence |
|---|---|---:|---|
| Directed operands | 2 passed, 0 failures, 0 errors, 0 skips, 3,360 ns | `1796636146` | [Operand XML](../test/sim_build/operands/results.xml) |
| Directed MAC regression | 4 passed, 0 failures, 0 errors, 0 skips, 260 ns | `1796636162` | [MAC XML](../test/sim_build/mac/results.xml) |
| Stock template smoke | 1 passed, 0 failures, 0 errors, 0 skips, 100,000 ns | `1796636173` | [Template XML](../test/results.xml) and `test/tb.fst` |

The operand target compiles `controller.v`, `activation_buffer.v`, `weight_buffer.v` and `tb_operands.v`. The Phase 1 and default RTL source lists ran as before. The gate-level path was checked by inspection. The operand vectors are deterministic. `test_interleaved_load_bounds_and_two_complete_sweeps` checks load qualification, both capacity orders, and pre-edge and post-edge addresses and all four bytes for 36 iterations on each of two distinct tiles. It checks both row transitions, a stall at index 11, and an extra advance at index 35. `test_synchronous_clear_overrides_load_and_advance` checks each load request with both buffers below capacity, a nonzero read position, and a concurrent advance request during clear.

Independent review found one test coverage gap at `test/test_operands.py:93–105` and `:128–134` in the initial Pass 1. Both tiles filled activations first, leaving weight rejection with activation capacity remaining and a legal activation write with full weights untested. The revised second tile rejects the extra weight at counts `(47, 72)`, then accepts activation address 47 and verifies the complete second sweep. The first tile still rejects an extra activation while weight space remains. The reviewer closed the finding after the rerun and reported no RTL or build findings. Pass 2 added 26 comment lines. Removing those insertions reproduced every pre-comment line across the six files. See the [initial run](../.toolchain/phase2-pass1.log), [review-fix run](../.toolchain/phase2-pass1-review-fix.log), and [final run](../.toolchain/phase2-pass2.log).

At the Phase 2 checkpoint, the controller, wrapper, gate-level simulation and physical verification were still pending.

## Phase 3 handoff — December 7, 2026

### Implementation — Closed

`src/controller.v` implements the single-context dense controller and instantiates the Phase 2 operand logic as `operand_control`. The controller owns command acceptance, the chunk state machine, one product-valid bit, and the result cursor and response byte. The operand block owns the two load counts and address sequence. The weight and activation payloads stay in the existing memories.

| Boundary | Phase 4 integration interface |
|---|---|
| Command inputs | `clk`, active-high synchronous `reset`, `cmd_valid` and `cmd_opcode[2:0]`. Route the command data byte to `write_data[7:0]` on both buffers. |
| Status and read output | `cmd_ready`, `busy`, `result_valid` and `result_data[7:0]`. Reset gates ready and busy low and initializes the result byte to zero at the edge. The result byte holds between valid reads. |
| Buffer outputs | `act_write_en`, `weight_write_en`, `act_write_addr[5:0]`, `weight_write_addr[6:0]`, `act_addr0[5:0]`, `act_addr1[5:0]` and `weight_pair_index[5:0]`. |
| MAC interface | `issue`, `accumulate` and `clear_acc` drive the MAC array. Signed `acc00[31:0]`, `acc01[31:0]`, `acc10[31:0]` and `acc11[31:0]` feed the result-byte selector. |

The harness observes compute acceptance at E0, issue at E1–E36, and accumulation at E2–E37. The controller blocks commands at E37, commits the last product, resets operand and read state, and accepts the next eligible request at E38. Sums survive normal chunk completion. Reset and accepted CLEAR discard pending validity and clear the sums. The original result stream returns 16 bytes in lane order, little-endian, and produces no valid response for read 17.

### Verification — Closed for the standalone RTL

Tested the uncommitted working tree on `main` at template HEAD `9b7c4c5441c83268b3e53596b471a4e92a3e2ab5`. `test/Makefile` is modified. The controller, test harnesses, directed tests and project documents are untracked. Previous hash values match for the unchanged buffers, MACs and Phase 1/2 Python suites. Reversing the module rename recovers the Phase 2 operand RTL and harness hashes. Removing the Phase 3 target recovers the Phase 2 Makefile hash. The stock provider source list remains `project.v`, which still builds the Tiny Tapeout example.

| Final tested file | SHA-256 |
|---|---|
| `src/controller.v` | `c8ae2747b7db97658a7b1b36aa77fc25d2fc98d58cf0ac04a1558d7e9cb31af5` |
| `test/tb_controller.v` | `9450d2234fedee0fcbd46cb9bbebe5994db43983c9095d18eaa95abf1b244662` |
| `test/test_controller.py` | `663f8c1a162aec9b6ce81ea04db82d27a133b44d4c578182838de3221e26494d` |
| `test/tb_operands.v` | `780054164ac8b2123139e70514385beb25e7805e6ac6461cd240cb132b9c2939` |
| `test/Makefile` | `153937f345da19bb5bb1f62e075d2d4fcc82c157a7b3e1cb20d52bc5eda15349` |

Ran on WSL 2 Ubuntu 22.04.5 LTS (`5.15.167.4-microsoft-standard-WSL2`) with Icarus Verilog 11.0, GNU Make 4.3, cocotb 2.1.0, and Python CLI 3.11.18. Cocotb logged an embedded interpreter version of 3.11.14 and loaded the 3.11.18 installation's Python library. The run logs include a startup VPI warning and Make timestamp-skew warnings. The final forced run recompiled all four tops and all four XML checks passed.

```bash
set -eo pipefail
export PATH="$PWD/.toolchain/bin:$PWD/.toolchain/venv/bin:$PATH"
cd test
make -B phase3-controller
python -m cocotb_tools.check_results sim_build/controller/results.xml
make -B phase2-operands
python -m cocotb_tools.check_results sim_build/operands/results.xml
make -B phase1-mac
python -m cocotb_tools.check_results sim_build/mac/results.xml
make -B
python -m cocotb_tools.check_results results.xml
```

| Check | Final result | Cocotb seed | Evidence |
|---|---|---:|---|
| Directed controller | 3 passed, 12,060 ns | `1796642279` | [Controller XML](../test/sim_build/controller/results.xml) |
| Operand regression | 2 passed, 3,360 ns | `1796642295` | [Operand XML](../test/sim_build/operands/results.xml) |
| MAC regression | 4 passed, 260 ns | `1796642307` | [MAC XML](../test/sim_build/mac/results.xml) |
| Stock template smoke | 1 passed, 100,000 ns | `1796642317` | [Template XML](../test/results.xml) |

All four XML files reported zero failures, errors and skips. The three controller cases cover edge timing and command limits, two-chunk retention and readout, and reset during COMPUTE and DRAIN. The signed tensor oracle uses fixed seeds 18, 37, 104, 72, 206 and 236 and independently indexes the activation patch and weight tile.

The independent reviewer found one coverage gap. The initial tests rejected compute with an empty operand buffer, leaving the one-byte-short boundaries untested. The fixed suite checks `(48,71)` and `(47,72)`, rejects compute in both cases, loads the final byte at address 71 or 47, and verifies the result. The reviewer closed the finding after the affected regression passed. The second pass added 18 comments, verified by removing only those lines and comparing all five implementation and test files against the pre-comment snapshot. [Initial run](../.toolchain/phase3-pass1.log) · [Review-fix run](../.toolchain/phase3-pass1-review-fix.log) · [Final run](../.toolchain/phase3-pass2.log)

At the Phase 3 checkpoint, the wrapper, pin checks, and first physical build were still pending. The dense controller retains its baseline command rules. The activation-reuse and prefetch protocol is still open.

## Phase 4 handoff — December 7, 2026

### Wrapper implementation and pin verification — Closed

`tt_um_edge_ai_accelerator` in `src/project.v` connects the single-context controller, two operand buffers, and four MACs. It uses active-low `rst_n` directly as the inverse of the core's synchronous reset. `ena` gates new commands and exported ready. An accepted compute can drain while deselected, and a previously accepted read retains its valid and data signals through the response cycle. `uio_oe=0x70` keeps the status pins as outputs. The reserved input is ignored and its output value is tied low. RTL and provider lists agree on all six sources. This is the local top name. Release attribution and board compatibility remain pending.

The first pin test checks E37 busy rejection, the E38 read handshake, consecutive reads, all 16 known-answer bytes for sums `16405, -16289, -16291, 16184`, and the rejected 17th read. The second checks command suppression when deselected, drain while deselected, and synchronous reset of live read state. The independent reviewer found a gap in checking that result-valid remains asserted before the reset edge when `ena` is low. Added the pre-edge validity and byte assertion, reran both pin cases, and received review closure. The second pass added only 13 comment lines, verified against the pre-comment snapshot. [Initial RTL run](../.toolchain/phase4-pass1.log) · [Review-fix run](../.toolchain/phase4-pass1-review-fix.log) · [Final RTL run](../.toolchain/phase4-pass2.log)

The final forced run compiled all four RTL tops on WSL 2 Ubuntu 22.04.5 LTS with Python CLI 3.11.18, GNU Make 4.3, Icarus Verilog 11.0, and cocotb 2.1.0. All four XML files reported zero failures, errors and skips. The pin clock period was 10 µs for functional settling. The physical clock constraint is 40 ns.

```bash
set -eo pipefail
export PATH="$PWD/.toolchain/bin:$PWD/.toolchain/venv/bin:$PATH"
cd test
make -B
python -m cocotb_tools.check_results results.xml
make -B phase1-mac
python -m cocotb_tools.check_results sim_build/mac/results.xml
make -B phase2-operands
python -m cocotb_tools.check_results sim_build/operands/results.xml
make -B phase3-controller
python -m cocotb_tools.check_results sim_build/controller/results.xml
```

| Suite | Final result | Cocotb seed | Evidence |
|---|---:|---:|---|
| Wrapper pins | 2 passed | `1796655754` | [Wrapper XML](../test/results.xml) · [Waveform](../test/tb.fst) |
| MAC | 4 passed | `1796655771` | [MAC XML](../test/sim_build/mac/results.xml) |
| Operands | 2 passed | `1796655784` | [Operand XML](../test/sim_build/operands/results.xml) |
| Controller | 3 passed | `1796655799` | [Controller XML](../test/sim_build/controller/results.xml) |

Tested the uncommitted working tree on `main` at template HEAD `9b7c4c5441c83268b3e53596b471a4e92a3e2ab5`. The five core RTL files and Phase 1–3 test source hashes match their handoffs. Reverting the default source-list line in memory reproduces the Phase 3 Makefile hash.

| Phase 4 file | SHA-256 |
|---|---|
| `src/project.v` | `ec734c7f820d5d1e58076f7c145f3cb12fa159b5e2881ccabd97d02afcc75f0f` |
| `info.yaml` | `60299359479d46d51b6ce6e8b74308b93297323adaa1f58b7d4a63cb37ad5f0b` |
| `src/config.json` | `3d20ee3b19db58ecca781edef92f70e79a597e254a6f9fefa2e1f0b8a8ec8b1d` |
| `test/tb.v` | `a8e0897818c0b8780eaff5f5cca7d8774f46559c198c49a776516baaaf86334a` |
| `test/Makefile` | `ee06f25fc38369b287efdf2a857b9a0004abba3a7e78c6b51f797984404966d8` |
| `test/host_driver.py` | `b24d56bcf5e12a7e318dae8fae659a3c513029c0de95ca3640f3e6e740ec2146` |
| `test/test.py` | `3c140ea539fb0d3ba8b2f030c94086094655af3da72fc5e89d47bfb26330faa0` |
| `src/config_merged.json` | `35c3735c25738c0097d2d2a0ea50cba8bb65c5962a8863f0688848c52854a2bb` |

### First physical build — Blocked before synthesis

The workspace-local flow used LibreLane 3.0.17 and support tools revision `53ac72e47ea11d042505263ca35e0a7683d12a86`. Config generation passed. The merged SKY130 configuration has the integrated top and six sources, `DIE_AREA = 0 0 1378.16 225.76`, the SKY130A 8×2 DEF, and `clk` constrained to 40 ns. [Config generation log](../.toolchain/phase4-config.log)

```bash
export PATH="$PWD/.toolchain/flow/bin:$PATH"
python tt/tt_tool.py --pdk sky130A --create-user-config
python tt/tt_tool.py --pdk sky130A --harden
```

Hardening exited 1 with `No compatible container engine found` before synthesis. No mapped area, utilization, timing, or hardening PDK revision was produced. The gate-level path passed structural review. Its execution requires the synthesized netlist and PDK models. The Git remote points to the upstream template. An external build requires an authorized project runner. Phase 5 can use the pin driver for dense functional regression while the physical runner is resolved. [Hardening attempt](../.toolchain/phase4-hardening.log)

## Phase 5 handoff — December 7, 2026

### Implementation and verification

The opt-in `phase5-dense` target drives the unchanged single-context dense accelerator through the public pins. `test/golden_model.py` reduces signed logical tensors over the full kernel and real input channels. It has no dependency on host packing, chunk sequencing, or RTL addressing. The pin suite independently packs the operand bytes, compares the exact 16-byte result stream, and reconstructs the four signed INT32 lanes. A separate host check matched the oracle to the hand-calculated Phase 4 vector.

The final run completed 1,000 randomized output groups using master seed `60824`. The groups exercised 3,586 operand chunks and all four returned lanes per group, including defined dummy lanes. The stimulus covered 14 input-channel counts from 1 to 64, 583 input-channel tails, 373 output-channel tails, 293 spatial tails, and 251 distinct activation zero points. Fifty-five randomized groups required 16 chunks each. The four directed tests additionally exercised all 36 kernel row, column and channel impulse positions, signed extrema and cancellation, a dedicated 16-chunk group, padding and tails, repeat groups, full and incomplete loads, reserved opcodes, and resets during issue and drain. The pin checks observe ready and busy at E0–E38, consecutive and interrupted reads, and rejection of read 17. The preserved Phase 3 suite verifies the internal issue and commit strobes.

Independent review identified two coverage gaps. The initial invalid-command stimulus left opcode zero on the bus when valid was low, and the full-weight overwrite probe matched the last loaded byte. The fixed tests present actual load and read opcodes with valid low and write a distinct extra byte to the full weight buffer. The targeted case and Phase 4 smoke passed, and review closed both findings. Replay also records the case index and has a separate XML result. The comments-only pass added eight lines, verified by comparing all five Phase 5 files with the pre-comment snapshot. [Initial dense run](../.toolchain/phase5-pass1-dense.log) · [Initial existing suites](../.toolchain/phase5-pass1-existing.log) · [Review-fix run](../.toolchain/phase5-pass1-review-fix.log) · [Final run](../.toolchain/phase5-pass2.log)

### Reproduction and evidence

The final run used WSL 2 Ubuntu 22.04.5 LTS, kernel `5.15.167.4-microsoft-standard-WSL2`, Python CLI 3.11.18, GNU Make 4.3, Icarus Verilog 11.0, and cocotb 2.1.0. The Icarus log includes the VPI startup warning and the Make log includes timestamp-skew warnings. Forced builds recompiled the selected tops. Run from the repository root.

```bash
set -eo pipefail
export PATH="$PWD/.toolchain/bin:$PWD/.toolchain/venv/bin:$PATH"
cd test
make -B phase5-dense
python -m cocotb_tools.check_results sim_build/dense/results.xml
make -B
python -m cocotb_tools.check_results results.xml
make -B phase1-mac
python -m cocotb_tools.check_results sim_build/mac/results.xml
make -B phase2-operands
python -m cocotb_tools.check_results sim_build/operands/results.xml
make -B phase3-controller
python -m cocotb_tools.check_results sim_build/controller/results.xml
```

| Suite | Final result | Cocotb seed | Evidence |
|---|---|---:|---|
| Phase 5 dense | 5 passed, including 1,000 randomized comparisons | `1796659219` | [Dense XML](../test/sim_build/dense/results.xml) |
| Phase 4 pins | 2 passed | `1796659270` | [Wrapper XML](../test/results.xml) |
| Phase 1 MAC | 4 passed | `1796659287` | [MAC XML](../test/sim_build/mac/results.xml) |
| Phase 2 operands | 2 passed | `1796659299` | [Operand XML](../test/sim_build/operands/results.xml) |
| Phase 3 controller | 3 passed | `1796659314` | [Controller XML](../test/sim_build/controller/results.xml) |

All five XML files reported zero failures, errors and skips. Case 999 was also replayed successfully with its own XML and FST. Run the replay from `test/` after enabling the same toolchain. Replay regenerates the case tensors directly. If a future failure depends on earlier groups, rerun the original sweep to reproduce that sequence. A randomized test failure records its seed, index, tensors, expected and observed bytes, assertion, and replay command in `test/sim_build/dense/failure-<seed>-<index>.json`. No failure artifact was produced by the passing runs. [Replay XML](../test/sim_build/dense/replay.xml) · [Replay waveform](../test/sim_build/dense/tb.fst)

```bash
DENSE_SEED=60824 DENSE_CASE_INDEX=999 COCOTB_TEST_FILTER=seeded_convolution \
  make -B phase5-dense WAVES=1 COCOTB_RESULTS_FILE=sim_build/dense/replay.xml
python -m cocotb_tools.check_results sim_build/dense/replay.xml
```

Tested the uncommitted `main` working tree at template HEAD `9b7c4c5441c83268b3e53596b471a4e92a3e2ab5`. The six RTL source hashes and the provider configuration match Phase 4. The Phase 4 Makefile and testbench hashes are recoverable by removing the new target and dump guard. The default smoke and gate-level build paths keep their existing waveform behavior. The Phase 4 smoke and three standalone test modules are unchanged.

| Phase 5 source | SHA-256 |
|---|---|
| `test/golden_model.py` | `834de18f46575aa97603f85592e0a231218ba9f0a8c3558a4993128ed389fb65` |
| `test/test_dense.py` | `841849947889103ccba08697e97347858be23fecca533c9b2cde93686d835270` |
| `test/host_driver.py` | `64d39ad9885656a8134801274c582ecc94325797c3523bc2ecc06c199a4383e3` |
| `test/Makefile` | `5cf13c28b38e5bd0b205f9f2c2f4029e69bbec0f1b68d358b06ecdf1f1653cc9` |
| `test/tb.v` | `9931fcc65a9a1f3d69c7df27f27ce74f372845af03ce06a0dcc5367c691c51a9` |

### Remaining gates

Phase 5 dense functional RTL verification is closed. The Phase 4 physical attempt stopped before synthesis because LibreLane found no compatible container engine. Phase 6 still needs a working runner, physical sign-off and preservation of a reproducible dense release snapshot. Gate-level execution, all-in quote, and shuttle acceptance remain pending.

## Phase 6 dense physical retry — December 8, 2026

### Source snapshot and reproduction

Run `phase6-dense-r1` used the dirty `main` working tree at template HEAD `9b7c4c5441c83268b3e53596b471a4e92a3e2ab5` and Tiny Tapeout support tools revision `53ac72e47ea11d042505263ca35e0a7683d12a86`. The six RTL sources, `info.yaml`, input and generated configuration, and recorded test inputs match the Phase 1–5 hashes. The five RTL XML files still show 16 passing Cocotb tests, including the 1,000 seeded convolution comparisons in the dense suite. The rebuild archive captures the exact local inputs and build scripts. Its SHA-256 is `d4d42779fd61245be5556bf334ed1ebf851f102f45fcfca76e0ffd27a6e62ee2`. [Rebuild archive](../.toolchain/phase6-dense-r1-rebuild.tar.gz)

The initial post-install run downloaded the pinned image and exited at argument validation because the new `--force-run-dir` directory did not exist. The corrected script creates an empty run directory before invoking LibreLane. It preserves `runs/wokwi` from Phase 4. From the repository root in WSL Ubuntu 22.04, run the following with the pinned support tools checkout and workspace Python environment available. [Bootstrap log](../.toolchain/phase6-dense-r1-image-and-bootstrap.log) · [PDK fetch log](../.toolchain/phase6-pdk-fetch.log) · [Build log](../.toolchain/phase6-dense-r1-build.log)

```bash
bash .toolchain/phase6-fetch-pdk.sh
bash .toolchain/phase6-dense-r1.sh
```

The build script calls `python tt/tt_tool.py --pdk sky130A --create-user-config` and then the command below using Docker Engine 29.10.1 and LibreLane 3.0.17. The Docker image digest is `sha256:24640bd645ae992fa22d4a3e18fde10d728763c78fb140184f9975aa6c7d3e5e`. The resolved hardening PDK is open_pdks `8afc8346a57fe1ab7934ba5a6056ea8b43078e71`, library `sky130_fd_sc_hd`. The `8x2` DEF defines a 1,378.16 µm × 225.76 µm die, and `clk` is constrained to 40 ns. [Resolved configuration](../runs/phase6-dense-r1/resolved.json)

```bash
export PDK_ROOT="$PWD/.toolchain/pdk"
python -m librelane --pdk-root "$PDK_ROOT" --docker-no-tty --dockerized \
    --pdk sky130A --run-tag phase6-dense-r1 \
    --force-run-dir runs/phase6-dense-r1 src/config_merged.json
```

### Physical evidence

| Gate | Observed result |
|---|---|
| Lint and synthesis | Passed. Verilator 5.044 reported zero warnings and errors. Yosys 0.62 (`7326bb7d`) mapped 6,088 cells totaling 76,884.9888 µm². [Synthesis statistics](../runs/phase6-dense-r1/06-yosys-synthesis/reports/stat.rpt) |
| Placement and routing | Passed through detailed routing with zero router violations. Post-route standard-cell area was 102,767 µm² and utilization was 33.98% of the core, using LibreLane's standard-cell metric. [Routing log](../runs/phase6-dense-r1/44-openroad-detailedrouting/openroad-detailedrouting.log) |
| Post-route timing | All nine configured corners met 40 ns. Worst setup slack was +15.40 ns at `max_ss_100C_1v60`. Worst hold slack was +0.11 ns at `min_ff_n40C_1v95`. Setup and hold total negative slack were zero at every corner. [Post-route STA metrics](../runs/phase6-dense-r1/55-openroad-stapostpnr/state_out.json) |
| Magic DRC | Passed with zero reported errors. [DRC metrics](../runs/phase6-dense-r1/63-checker-magicdrc/state_out.json) |
| Gate-level pin smoke | Two tests passed with zero failures or skips using the powered netlist from the fill-insertion stage and the hardening PDK. [XML results](../test/sim_build/gl/results.xml) · [Gate-level log](../.toolchain/phase6-gate-test.log) |

The original build completed extraction, LVS and final artifact generation. LVS reports zero errors and the provider precheck XML contains 19 passing checks with zero failures. The prechecked GDS matches the final GDS SHA-256 `4d238c9c6e1d15aefca7dc6ebd34d0f5c95fd02b5e9195f7657f64a8601582cb`. The final powered netlist matches the tested netlist, and a forced gate-level rerun passed both tests. [Precheck results](../runs/phase6-dense-r1/precheck/checker/reports/results.xml) · [Final gate test](../runs/phase6-dense-r1/gate-test.log)

**Electrical closure remains open.** The original final metrics report 2,114 worst-corner slew violations and nine capacitance violations. The template defaults use empty slew/cap acceptance corner filters, so flow completion does not close those gates. These are actual post-route reports. An isolated `phase6-dense-r2` repair build enabled post-global-route design and timing repair, 30% slew/cap margins and explicit all-corner acceptance checks, preserving 8×2 and 40 ns. It reached post-route STA with zero router violations, +17.66 ns worst setup slack, 858 slew violations and two capacitance violations. `phase6-dense-r3` is attempting 65% repair margins and a 100 µm wire-repair target. Final selection remains pending. These local trial configurations have not been promoted into `src/config.json`.

The original evidence and matching input archive were preserved in `.toolchain/baseline-r1-evidence-wsl.tar.gz`, SHA-256 `647fbabe3de55c4acdd885f2333b3a3330a03f67254c78f4481370cf6f5b9490`. This records a baseline with unresolved electrical checks. The repair command generator is `.toolchain/phase6-repair.py`, and each trial preserves `input-config.json`, `command.json`, reports and `build.log` under its run directory.

The r3 attempt stopped producing output in post-placement repair. WSL process inspection failed with `Wsl/Service/0x8007274c`; the Windows Docker stop request also remained unresponsive. The cause is unconfirmed. The user approved restarting WSL and Docker. Both recovered and `docker info` again returned Linux engine 29.10.1. An r4 trial uses 40% repair margins, default wire-length handling, and excludes the eight `clkdlybuf4s{15,18,25,50}_{1,2}` cells. The r2 netlist had inserted delay-buffer cells on data fanout paths implicated in electrical violations. This trial tests whether ordinary buffering repairs those paths more effectively. Baseline closure and final selection remain pending its results.

The r4 trial was stopped after memory reached about 6 GB of the 7.6 GB WSL limit without progressing beyond repair iteration zero. The r5 trial used 30% margins with delay cells excluded and completed post-route STA. It reported zero routing violations, +19.20 ns worst setup slack, positive hold slack, 1,072 slew violations and three capacitance violations. Excluding delay cells alone therefore did not close the electrical checks. Trial r6 used 20% margins and a stricter 0.05 pF global capacitance constraint to target the observed overloaded buffer outputs. It completed with zero routing violations, +19.27 ns worst setup slack, +0.11 ns worst hold slack, 1,469 slew violations and 285 capacitance violations under the tighter constraint. These capacitance counts have a different limit from earlier trials. All trials retain the 40 ns clock and 8×2 die. Original RTL and the provider configuration remain preserved.

**Recovery outcome.** WSL and Docker recovery is closed. No study build remains running. The original baseline has passing LVS, provider precheck and final gate-level evidence. The electrical issue remains open and no repair trial is selected for release. The next technical work is tracing the failing post-route nets and targeted buffering/sizing repair, followed by rerouting and full physical regression. Further unqualified global-margin adjustments have not been adopted. Run r2 remains the lowest completed electrical violation count, while r1 is the only completed full physical/precheck baseline in this series.

## Revision 5 preliminary evaluation — December 7, 2026

**Implementation.** Baseline Phases 1–5 have RTL evidence. Physical verification is pending. The weight-stationary configurations have no RTL or measured performance evidence. [Contract decision ledger](project_contract.md#8-decision-ledger-and-continuation)

**Analytical transfer estimate.** For `K = input_channels / 4`, each spatial group needs `48K` activation bytes and returns 16 result bytes. With perfect reuse across `N` contexts, the amortized dense weight transfer is `72K/N` bytes. The 37-cycle baseline kernel accounts for `37K` compute periods per group.

| Input channels | Chunks | Activation bytes per group | Dense weight bytes per group, 1 / 4 / 8 contexts | Result bytes per group |
|---:|---:|---:|---:|---:|
| 16 | 4 | 192 | 288 / 72 / 36 | 16 |
| 32 | 8 | 384 | 576 / 144 / 72 | 16 |
| 64 | 16 | 768 | 1,152 / 288 / 144 | 16 |

The table is a full-batch estimate for representative layer dimensions. For each actual compressed tile with `Z` skipped pairs in `R` runs, count `72 - 2Z + R` accepted weight load/skip commands per residency. Measure that sequence using the same weights for all variants. Total elapsed cycles and effective MAC utilization require actual initialization, selection, switching, replacement, read commands and any stalls. Those results depend on the approved protocol, runnable variants, and a pinned set of representative weights. No model weights were found in the project scan.

**SKY130 results pending.** The WSL check confirmed LibreLane 3.0.17. Running `python -m librelane --docker-no-tty --dockerized --version` in the existing flow environment exited 1 with `No compatible container engine found`. The checked PDK locations returned no SKY130 HD Liberty file. The comparison still requires a usable SKY130 runner and comparable tops that exercise all selected contexts. Total mapped area, area breakdown, register count, path timing, placement utilization, routed fit, and candidate schedule changes are unmeasured. Payload estimates establish storage demand only.

## Candidate evaluation

Revision 7 removes zero-weight-pair compression from the current release. Candidate workloads use dense loading and verify opcode `101` as a reserved no-op. The archived baseline and the recorded component and timing measurements remain the evidence for their original runs. [Scope decision R28](project_contract.md#8-decision-ledger-and-continuation)

The Phase 7 schedule study generated and checked 27 traces using `python scripts/phase7_schedule.py --traces`. An external check confirmed edge numbering, issue and commit ranges, nonoverlapping bank ownership, activation column coordinates and aggregate counts. A partial-batch stress case exercised delays in both activation refill and weight prefetch. The traces represent dense synthetic workloads under provisional host and handoff assumptions. RTL correctness and physical verification for A/B/D remain pending. [Phase 7 report](phase_7_abd_evaluation.md)

### Electrical repair and qualification — December 8, 2026

Work resumed from r7 in a fresh run. The r14 electrical repair passed with zero slew, capacitance, router and antenna violations. The 40 ns clock constraint had +20.21 ns worst setup slack and +0.11 ns worst hold slack across nine corners. Both gate-level pin tests passed using the repaired powered netlist. Magic DRC, Netgen LVS and all 19 pinned local provider prechecks passed against matching final artifacts. The workspace remains uncommitted at `9b7c4c5441c83268b3e53596b471a4e92a3e2ab5`. All nine input hashes from the original hardening run matched. [Electrical evidence](electrical_repair_report.md)

At the user's request, the active targeted-r8 Docker container was stopped during detailed routing. No repaired baseline release is selected. The last completed targeted-r7 run has 75 slew violations across eight nets, zero capacitance violations, zero router violations, +20.15 ns worst setup slack and +0.11 ns worst hold slack. Targeted-r6 had reduced the source-r5 result from 1,072 slew violations and three capacitance violations to 164 and zero. Targeted-r8 applied eight further replacements but its interrupted routing has no accepted final timing result. The original baseline's full LVS/DRC/provider evidence remains preserved. Repaired-layout DRC, LVS, provider precheck and gate-level checks remain pending. [Failing nets, changes and exact continuation command](electrical_repair_report.md)

### Component synthesis results

The subsequent connected A/B/D datapath study completed pre-route STA under the 40 ns constraint. Reported worst setup slacks are +10.6418 ns, +9.9590 ns and +6.5968 ns respectively, with positive reported hold slack at three PVT corners. The study also reports slew/capacitance violations and N/A register-to-register setup summary values. Full candidate timing acceptance therefore remains pending explicit path-coverage checks, controller integration, electrical repair and post-route STA. [Timing scope, evidence and reproduction](candidate_timing_report.md) · [Study script](../scripts/candidate_timing.py)

Option D's additional dense weight-buffer study also completed two synthesis runs using the same pinned tools and PDK. Single-buffer area was 25,197.9 µm². Two buffers with inactive-bank write gating and active-bank output selection occupied 48,868.1 µm². Register counts matched 576 and 1,152 bits. Combined with the prior eight-context and six-activation-bank deltas, estimated integrated utilization is 68.7–75.7%. Control and compression metadata remain outside the synthesized components. Functional simulation, integrated candidate timing and routed fit remain pending. Workspace HEAD remains `9b7c4c5441c83268b3e53596b471a4e92a3e2ab5` with uncommitted study files. [Option D report and reproduction](option_d_synthesis_report.md) · [Reusable script](../scripts/option_d_synthesis.py)

The isolated 1/4/8-context accumulator components and original/six-bank activation components completed SKY130 synthesis using LibreLane 3.0.17 and the baseline PDK and 40 ns constraint. Source workspace HEAD was `9b7c4c5441c83268b3e53596b471a4e92a3e2ab5`, with the existing implementation and study files uncommitted. All five synthesis commands exited successfully. Mapped register counts matched the intended payload sizes. Functional simulation, integrated candidate timing and routing remain pending. The study leaves the accelerator sources and public protocol intact. The reusable script generates its study RTL and records configuration, commands, source hashes and logs in `runs/component-study/`. [Measured areas, assumptions and reproduction](component_synthesis_report.md) · [Study script](../scripts/component_synthesis.py)

Estimated integrated utilization is 46.6–49.1% for four contexts with six activation banks and 58.3–63.1% for eight contexts with six banks. These ranges extrapolate measured component deltas with the baseline physical area multiplier and an assumed integration allowance. They support further evaluation, with routed fit and timing still pending.

**Integrated candidate verification is pending.** The stated 94.7% steady-state upper bound corresponds to 36 issue edges per 38 elapsed edges under uninterrupted traversal and complete overlap.

- Generate schedules for representative 32×32, 16×16, and 8×8 ResNet-8 layers. Pin each layer's input-channel count and weights. For each edge log the accepted command, single external transfer destination, active/free bank mapping, fill counts, selected context, issue/commit and stall reason. Check that a delayed refill prevents rotation and an inactive weight tile cannot take ownership prematurely.
- Compare original, weight-reuse-only, A/B and, where feasible, C/D on identical layers with dense loading. Report activation and weight bytes and reuse factors, prefetch and compute cycles, exposed stalls, row/batch transition and context/command overhead, result readout cycles, total layer latency, effective MAC utilization and speedup versus the original. Count overlapping edges once in elapsed time. Report steady-state and full-layer utilization separately, including initial fills, chunk changes, partial batches and drains in the latter.
- Check bit-exact sums against the original dense oracle through circular wrap, active-bank conflicts, concurrent and incomplete loads, boundary patch replacement, stale payload in an incompletely loaded inactive weight buffer, safe switching and reset during overlap. Record actual commands, seeds, counts, traces and failures when run. Final selection requires functional and physical evidence and an assessment of verification effort within the deadline.

## Physical flow and release gates

- **Dense physical verification closed locally.** The repaired r14 layout passed routing, timing, electrical checks, Magic DRC, Netgen LVS and the pinned Tiny Tapeout precheck. The matching powered netlist passed both gate-level pin tests. [Repaired baseline evidence](electrical_repair_report.md)
- **Budget pending.** A shuttle-specific quote for all 16 tiles, required hardware, shipping and fees is outstanding. The contract's EUR 1,435 figure is illustrative. Project spend is EUR 0.
- **Availability pending.** On December 7, 2026, the public schedule listed no open SKY shuttle and gave May 2027 as the projected TTSKY27a submission deadline. [Tiny Tapeout shuttle schedule](https://www.tinytapeout.com/chips/)
- **Release pending.** The verified single-context dense design is preserved as the fallback. Candidate selection, the all-in quote, shuttle availability and provider acceptance remain open.

## Phase 7 Option A handoff — December 8, 2026

### Implementation and source identity

**Implementation: Closed within the approved Option A scope.** The isolated top `tt_um_edge_ai_accelerator_a` implements four INT32 contexts per PE, four signed INT8 multipliers with registered INT16 products, six 12-byte activation banks and the unchanged single 72-byte dense weight store. The controller captures context at E0 through the final E37 commit. It implements addressed little-endian readout, immediate weight invalidation on `110`, resident weight retention, HWC 48-byte loads and 24-byte refills, opcode-dependent busy ready, protected free-bank writes and one rotation after both drain and refill completion. The implemented interface for Phase 8 is exactly the [approved command/packing/edge specification](phase_7_implementation_brief.md); no new protocol decision or contract-counter increment was required.

Changed implementation files are the five new `src/option_a/*.v` files, the three candidate files now under `test/option_a/`, and the opt-in `phase7-option-a` Makefile branch/target. The user subsequently requested grouping the test sources: the unchanged baseline sources now live under `test/baseline/`; Makefile harness/import paths, `test/README.md` and two cache-ignore entries were updated accordingly. The primary also updates this report and the implementation plan. Candidate physical configuration, reproduction scripts and evidence are isolated under `runs/phase7-option-a/`; baseline `info.yaml`, `src/config.json`, RTL source list, gate-level selection semantics and `runs/phase6-qualified-r14/` remain preserved.

The source is the **uncommitted dirty `main` working tree** at template HEAD `9b7c4c5441c83268b3e53596b471a4e92a3e2ab5`, with pre-existing implementation/study changes. HEAD alone does not identify this design. [Starting Git state](../runs/phase7-option-a/preparation-git-status.txt), [final Git state](../runs/phase7-option-a/final-git-status.txt), [pre-comment sources](../runs/phase7-option-a/pre-comment/), [pre-comment hashes](../runs/phase7-option-a/pre-comment-hashes.json), and [final comment-pass hashes](../runs/phase7-option-a/comments-only-audit.json) distinguish the candidate inputs. The [final source manifest](../runs/phase7-option-a/final-source-hashes.json) has SHA-256 `9ffd47bc34808e430cb8bf24cd21be27853798f18c87b0c375f693c147197a67`. The [candidate input archive](../runs/phase7-option-a/candidate-inputs.tar.gz) has SHA-256 `bc46cd4ecbc74af49dd0ec9fda79bfd2c546708e5eec3225ffcc12543e566db5`. [Physical source/configuration hashes](../runs/phase7-option-a/physical-source-hashes.json) are recorded separately at launch.

The preserved `.toolchain/baseline-qualified-r14.tar.gz` hash was verified before candidate RTL changes: `75084b321f7c9e0408ce38716e81de49730b4807fb7594d736bc2cd6acb0ebc7`. The embedded rebuild archive also matches `d4d42779fd61245be5556bf334ed1ebf851f102f45fcfca76e0ffd27a6e62ee2`. Every archived baseline RTL, test, oracle and configuration input matches byte for byte at its current location; normalizing only the approved folder wiring and candidate Makefile branch/target reproduces the archived Makefile after line-ending normalization. [Preservation result](../runs/phase7-option-a/baseline-preservation.json) · [Reproduction check](../runs/phase7-option-a/check-baseline.py)

### Functional verification and independent review

**Pass 1: Closed. Pass 2: Closed. Phase 7 directed functional verification: Closed.** RTL and candidate tests were assigned to separate authors with disjoint files and the same pins, packing, lane order, observation interface and edge schedule. Test arithmetic and expected operands come from logical tensors and Python signed arithmetic; the unchanged full-image `golden_model.convolution_group` independently checks padding, tails and multi-chunk reductions. Physical bank observations assert ownership separately and never determine expected arithmetic.

The third agent's read-only complete-diff review found one P2 coverage gap: hint-clear busy probes omitted `LOAD_ACT`, and most forbidden opcodes were not exercised specifically at E37. The primary added a rejection matrix, reran the affected candidate suite and returned the correction for read-only review. The reviewer confirmed resolution, found no RTL correctness defect and verified oracle independence, archived baseline preservation, all six original XML files and candidate build/configuration isolation. [Finding, correction and disposition](../runs/phase7-option-a/review-dispositions.md)

The separate comments-only pass explains pipeline edges, captured context ownership, shared product/adder behavior, count sentinels, active-bank protection, accepted final writes, pending late refill, rotation, reset priority and low-clock stimulus versus settled post-edge sampling. Eight pre-comment files are preserved. Python executable-token comparison and Verilog non-comment token comparison passed for all eight files. [Audit result](../runs/phase7-option-a/comments-only-audit.log) · [Audit script](../runs/phase7-option-a/comment-audit.py)

| Suite | Pass 1 tests | Pass 2 tests | Relocated tests | XML filename under each run directory |
|---|---:|---:|---:|---|
| Option A | 7 | 7 | 7 | `phase7-option-a.xml` |
| MAC | 4 | 4 | 4 | `phase1-mac.xml` |
| Operand buffers | 2 | 2 | 2 | `phase2-operands.xml` |
| Controller | 3 | 3 | 3 | `phase3-controller.xml` |
| Dense convolution | 5 | 5 | 5 | `phase5-dense.xml` |
| Default pin smoke | 2 | 2 | 2 | `default.xml` |

All eighteen final XML files under `pass1/`, `pass2/` and `relocated/` have zero failures, errors and skips: **23 tests per run** after the review correction. Each dense run includes **1,000 seeded comparisons, seed 60824**. Each Option A run includes **nine full-image convolution comparisons, seed 71208**, 16 chunks, signed extrema, cancellation, 36 coordinate impulses, context retention/isolation, every issued operand, full replacement, resident/replaced weights, malformed commands, addressed reads, reset/deselection and the rejected-command matrix. Repeating a seed is reproducibility evidence, not additional unique random coverage. The candidate's ≥1,000-case qualification regression remains Phase 8 work. XML properties retain each run's Cocotb startup seed separately from these tensor seeds. [Machine-readable counts](../runs/phase7-option-a/evidence-summary.json)

Measured candidate traces confirm E1–E36 issues and E2–E37 commits, early and E37-coincident rotations at E37 with next acceptance E38, and five late bytes at E38–E42 with rotation E42 and next acceptance E43. Six successive advances exercise ring wrap; every edge logs acceptance, destination, active/free banks, counts, context, issue, commit and rotation. Final traces are checked for consecutive unique edge indices. [Pass 1 traces](../runs/phase7-option-a/pass1/traces/) · [Pass 2 traces](../runs/phase7-option-a/pass2/traces/) · [Final schedule measurements](../runs/phase7-option-a/pass2/traces/schedule-measurements.json)

The measured 38/43-edge intervals, 36 issues/commits and 24 refill transfers agree with the corresponding full-rate/late-refill assumptions in `scripts/phase7_schedule.py`. Overlapped work is counted once. `36/38 = 94.74%` is an issue-edge fraction for uninterrupted traversal, not measured full-layer or board throughput. The study's abstract bank-major refill order is not the approved HWC packing; logical tensor tests independently verify the actual HWC stream. Full-layer latency and original/A/B/D comparisons remain outside this handoff.

### User-requested test folder organization

The user requested the separation during the initial physical run. `test/baseline/` contains six baseline Python files (including its driver), three Verilog harnesses and the GTKWave configuration. `test/option_a/` contains `host_driver_a.py`, `test_option_a.py` and `tb_option_a.v`. The independent `test/golden_model.py`, build files and generated simulation/netlist artifacts remain shared at the test root. No test import, assertion, packing rule, arithmetic expectation or testbench content changed: all **13 moved files are byte-identical**, confirmed independently by the reviewer. The Makefile selects each folder using harness paths and `PYTHONPATH`; commands and artifact directories are unchanged. No relocation review findings remain. The original comments-only audit also passes after mapping the moved candidate files to the saved pre-comment paths.

The additional all-six verification command is `wsl -d Ubuntu-22.04 --cd /mnt/d/Edge_AI_accelerator -- bash runs/phase7-option-a/run-simulations.sh relocated`; logs/XMLs are retained under `runs/phase7-option-a/relocated/`. **Closed:** all six XMLs passed, 23 tests, zero failures/errors/skips, including the 1,000-case dense sweep. Traces and schedule measurements are retained in `relocated/traces/`. The original pre-relocation source manifest/archive are retained as `pre-relocation-source-hashes.json` and `pre-relocation-inputs.tar.gz`. [Folder guide](../test/README.md) · [Moved-file hashes](../runs/phase7-option-a/pre-relocation-hashes.json)

### Commands, tools and runner observations

Commands below run from the repository root. The script invokes `make -B phase7-option-a`, `phase1-mac`, `phase2-operands`, `phase3-controller`, `phase5-dense`, then default `make -B`, checking **each** produced XML with `python -m cocotb_tools.check_results`. Per-target logs, checker logs and copied XML files remain in the selected pass directory.

```powershell
wsl -d Ubuntu-22.04 --cd /mnt/d/Edge_AI_accelerator -- bash runs/phase7-option-a/run-simulations.sh pass1
wsl -d Ubuntu-22.04 --cd /mnt/d/Edge_AI_accelerator -- bash runs/phase7-option-a/run-review-fix.sh
python runs/phase7-option-a/comment-audit.py verify
wsl -d Ubuntu-22.04 --cd /mnt/d/Edge_AI_accelerator -- bash runs/phase7-option-a/run-simulations.sh pass2
python runs/phase7-option-a/check-baseline.py
python runs/phase7-option-a/summarize-evidence.py
```

Observed simulation tools: Python executable **3.11.18**, Cocotb **2.1.0**, Icarus **11.0**, GNU Make **4.3**, WSL `Ubuntu-22.04`; the embedded simulator startup reports Python **3.11.14**, retained verbatim in logs. [Pass 1 versions](../runs/phase7-option-a/pass1/versions.log) · [Pass 2 versions](../runs/phase7-option-a/pass2/versions.log). Pinned Verilator **5.044** author lint passed with only the template's filename-warning suppression. [Lint command/result](../runs/phase7-option-a/rtl-author-lint.log)

The sandbox initially could not see the registered WSL distribution; approved escalated access found it. The existing Docker service was started. Two author launches then failed before test import with a missing-current-directory exception; a separate inline shell invocation failed at argument quoting. No test result is claimed for those attempts. Explicit WSL `--cd` plus file-backed shell scripts ran successfully. Initial author and primary candidate runs briefly overlapped; the final authoritative trace files have unique consecutive edges, and the review-fix rerun was isolated. Some forced baseline rebuild logs contain Make clock-skew warnings; all six XML files were regenerated and explicitly checked, without relying on incremental artifacts.

### Initial isolated physical build

**Initial attempt concluded; electrical closure failed.** Run directory: `runs/phase7-option-a/initial-build/`. After completed routing, nine-corner STA and Magic DRC, the primary stopped this initial attempt during `Magic.SpiceExtraction` on December 8 at 16:19 local time. Extraction was still active; it was not reported as hung or completed. Full extraction/LVS and final flow packaging are incomplete, and no candidate process remains running. The physical build is not signed off. [Recorded stop/outcome](../runs/phase7-option-a/initial-build-outcome.json)

The candidate configuration retains the official provider defaults, legal `8x2` DEF, `1378.16 × 225.76 µm` die, `clk` at **40 ns**, fixed pin mapping and six-source candidate list, including the unchanged weight buffer. It does not promote the baseline's layout-specific ECOs into candidate RTL. [Configuration](../runs/phase7-option-a/config.json) · [Resolved configuration](../runs/phase7-option-a/initial-build/resolved.json) · [Exact native LibreLane command](../runs/phase7-option-a/command.json) · [Build log](../runs/phase7-option-a/build.log)

The pinned image is `ghcr.io/librelane/librelane@sha256:24640bd645ae992fa22d4a3e18fde10d728763c78fb140184f9975aa6c7d3e5e`, LibreLane **3.0.17**, hardening open_pdks **8afc8346a57fe1ab7934ba5a6056ea8b43078e71**, `sky130_fd_sc_hd`, support-tools revision **53ac72e47ea11d042505263ca35e0a7683d12a86**. Docker reports Linux engine **29.10.1**. No new image, PDK or system tool installation is required.

The container reports Python **3.13.9**, Yosys **0.62** (`7326bb7d6641500ecb285c291a54a662cb1e76cf`), OpenROAD revision **dcf36133a369abc8f3c5e5738cd4d82e4903c0e0**, and Verilator **5.044**; the extraction process identifies Magic **8.3.623**. Integrated lint reported zero warnings/errors; synthesis reported zero inferred latches and unmapped cells, **7,754 mapped cells**, **101,472.3200 µm²** total mapped area, including **37,925.1232 µm²** sequential area. These are synthesis measurements, not routed area or timing closure. [Tool versions](../runs/phase7-option-a/physical-versions.log) · [Synthesis statistics](../runs/phase7-option-a/initial-build/06-yosys-synthesis/reports/stat.rpt)

| Initial physical gate | Observed result |
|---|---|
| Detailed routing and antenna | Zero final router violations and zero reported antenna-violating nets/pins. [Routing state](../runs/phase7-option-a/initial-build/44-openroad-detailedrouting/state_out.json) |
| Routed area and fit | Standard-cell area **137,635 µm²**, **45.511%** standard-cell utilization in the approved core. The generic `design__instance__area` metric is 302,420 µm² here and includes physical fill; it must not be substituted for the standard-cell metric. |
| Setup/hold at 40 ns | All nine configured corners report positive slack and zero setup/hold total negative slack. Worst setup **+10.9942 ns**, `max_ss_100C_1v60`; worst hold **+0.11634 ns**, `min_ff_n40C_1v95`. These are measured aggregate STA results; explicit accumulator feedback-path coverage remains Phase 8 work. |
| Electrical rules | **Failed closure:** worst-corner **2,489 slew violations and 19 capacitance violations**, both at `max_ss_100C_1v60`. No repair is performed in Phase 7. |
| Magic DRC / Netgen LVS | Magic DRC passed with zero errors. Extraction was interrupted deliberately; Netgen LVS did not run and remains **Pending verification**. [DRC state](../runs/phase7-option-a/initial-build/63-checker-magicdrc/state_out.json) |
| Candidate gate-level and provider precheck | Not run; Phase 8 gates remain pending. |

[Nine-corner post-route state](../runs/phase7-option-a/initial-build/55-openroad-stapostpnr/state_out.json) · [Extracted post-route metrics](../runs/phase7-option-a/postroute-summary.json). Provider defaults retain `MAX_SLEW_VIOLATION_CORNERS = [""]` and `MAX_CAP_VIOLATION_CORNERS = [""]`; consequently LibreLane completion alone cannot establish electrical closure. The actual violations above are reported as failures, without waiving or hiding them. Routed setup/hold, electrical rules, DRC/LVS, provider acceptance and full candidate qualification are separate criteria.

The exact stop command was `wsl -d Ubuntu-22.04 -- docker stop --time 10 350ac25e8b0d` (exit 0), affecting only the known candidate flow container. The outer WSL build invocation ended with exit 1 after interruption; no native LibreLane exit code or `exit-code.txt` was produced because its wrapper was interrupted. This is an intentionally incomplete initial attempt after a measured failing gate, not a successful full-flow result. Phase 8's next physical dependency is to trace and repair the actual slew/capacitance violations, then rerun affected routing/timing and complete extraction, LVS and the remaining qualification gates. No such repair or qualification run was started here.

```powershell
wsl -d Ubuntu-22.04 --cd /mnt/d/Edge_AI_accelerator -- bash runs/phase7-option-a/run-physical.sh
```

### Stop boundary and remaining gates

**Phase 7 handoff: Closed.** Implementation, directed functional verification, independent review, comments-only audit, all baseline regressions, user-requested folder organization and the documented initial physical attempt are complete. Physical sign-off remains open. Full Phase 8 qualification remains **Pending**: candidate ≥1,000-case regression, nine-corner requalification after electrical repair, explicit feedback-path coverage, electrical closure, extraction/LVS, candidate gate-level simulation, provider checks and full-layer comparisons. Phase 9 selection/packaging is **Pending**. The qualified r14 single-context dense design remains the preserved fallback; Option A is not selected for release. Budget quotation, shuttle availability, board compatibility, provider acceptance, purchase and submission authorization remain separate unchanged gates. No B/C/D, compression, fault-tolerance logic, additional MAC or inactive weight prefetch is integrated. No candidate build or test remains active. Work stops at this Phase 7 handoff.

## Baseline RTL source relocation — December 8, 2026

**Implementation complete.** At the user's explicit request, moved the six active baseline modules from `src/` into `src/baseline/`: `project.v`, `controller.v`, `activation_buffer.v`, `weight_buffer.v`, `mac_pe.v` and `mac_array.v`. The previously created reference copies are now the active source location, and the parent duplicates are absent. Every RTL file is byte-identical to its pre-move source; no numerical, protocol, pin or timing behavior changed. Baseline tests remain under `test/baseline/`; Option A remains under `src/option_a/` and shares `src/baseline/weight_buffer.v`.

Updated `test/Makefile`, `info.yaml`, local `src/user_config.json` and `src/config_merged.json`, the component/option-D synthesis scripts, and candidate physical-preparation/snapshot/preservation helpers. Physical defaults and constraints are unchanged. Historical physical outputs, configurations and archived inputs retain their original paths and identities; the current preparation helper resolves the relocated source when a future build is requested. No physical build or Phase 8 work was started for relocation.

Workspace HEAD remains `9b7c4c5441c83268b3e53596b471a4e92a3e2ab5`, with pre-existing dirty/untracked project files plus the relocation changes. Source hashes and a final Git-status snapshot identify this working tree in `runs/baseline-source-relocation/`. The qualified outer archive and embedded rebuild archive hashes passed their preservation checks. The checker compares RTL/test bytes exactly and normalizes only the approved source/build path changes in metadata and configuration.

**RTL verification passed.** WSL Ubuntu-22.04, Python 3.11.18, Cocotb 2.1.0, Icarus Verilog 11.0 and GNU Make 4.3; exact version output is retained in [versions.log](../runs/baseline-source-relocation/versions.log). All six XML files were checked, with zero failures, errors or skips:

| Suite | Tests passed | Retained XML |
|---|---:|---|
| Default baseline pins | 2 | [default.xml](../runs/baseline-source-relocation/default.xml) |
| Phase 1 MAC | 4 | [phase1-mac.xml](../runs/baseline-source-relocation/phase1-mac.xml) |
| Phase 2 operands | 2 | [phase2-operands.xml](../runs/baseline-source-relocation/phase2-operands.xml) |
| Phase 3 controller | 3 | [phase3-controller.xml](../runs/baseline-source-relocation/phase3-controller.xml) |
| Phase 5 dense | 5, including 1,000 independent convolution comparisons, seed 60824 | [phase5-dense.xml](../runs/baseline-source-relocation/phase5-dense.xml) |
| Phase 7 Option A | 7 | [phase7-option-a.xml](../runs/baseline-source-relocation/phase7-option-a.xml) |

**Gate-level path verified:** both existing baseline pin tests passed against `test/gate_level_netlist.v`, SHA256 `aa4b75f87287068a9a9b48a61c84f515ac75fd18401b5240a52233917789a9d5`. The gate-level XML has zero failures, errors or skips. [gate-level.xml](../runs/baseline-source-relocation/gate-level.xml). This checks the existing netlist test path, not a newly synthesized or routed revision. The exact invocation is `make -B GATES=yes COCOTB_RESULTS_FILE=sim_build/gl/results.xml` with the pinned SKY130 PDK root exported by `verify-gates.sh`. Total: **25 passing Cocotb tests across seven XML files**, including the dense 1,000-case sweep.

Reproduce from repository root in PowerShell:

```powershell
wsl -d Ubuntu-22.04 --cd /mnt/d/Edge_AI_accelerator -- bash runs/baseline-source-relocation/verify.sh
wsl -d Ubuntu-22.04 --cd /mnt/d/Edge_AI_accelerator -- bash runs/baseline-source-relocation/verify-gates.sh
python runs/phase7-option-a/check-baseline.py --output runs/baseline-source-relocation/baseline-preservation.json
```

The scripts preserve exact commands, environment settings, per-suite logs and checked XML files under `runs/baseline-source-relocation/`. The RTL script explicitly runs `make -B phase1-mac`, `phase2-operands`, `phase3-controller`, `phase5-dense`, `phase7-option-a`, then the default `make -B`, checking each XML with `python -m cocotb_tools.check_results`. Replay filters are cleared and the dense count is explicitly 1,000.

**Independent review complete.** A read-only reviewer verified the unchanged RTL identities, simulation selections, nested provider source support, shared weight-buffer path and continuation helpers. One finding concerned overly broad metadata normalization in the preservation helper; it was restricted to the six exact source-list entries, rerun successfully and returned for read-only review. No findings remain. [Review and disposition](../runs/baseline-source-relocation/review.md). Existing Option A electrical failures and outstanding Phase 8/release gates remain unchanged.

## 50 MHz synthesis and pre-route timing comparison — December 8, 2026

Both integrated designs completed synthesis and `OpenROAD.STAPrePNR` with exit code 0. The isolated runs used the same `8x2` DEF, 20 ns clock, provider fallback SDC, AREA 0 mapping strategy and pinned SKY130 HD PDK `8afc8346a57fe1ab7934ba5a6056ea8b43078e71`. The pinned container used LibreLane 3.0.17, Yosys 0.62 and OpenROAD `dcf36133a369abc8f3c5e5738cd4d82e4903c0e0`. RTL snapshots match the earlier physical-build source hashes. Workspace HEAD is `9b7c4c5441c83268b3e53596b471a4e92a3e2ab5` with uncommitted changes. The main provider configuration remains at 40 ns.

| Integrated design | Mapped cells | Mapped area (µm²) | Worst setup slack (ns) | Setup TNS (ns) | Setup violations | Worst hold slack (ns) |
|---|---:|---:|---:|---:|---:|---:|
| Dense baseline | 6,088 | 76,884.9888 | +0.0233 | 0 | 0 | +0.0222 |
| Option A | 7,754 | 101,472.3200 | −5.1161 | −78.8650 | 36 | +0.0303 |

Worst setup for both designs is at `nom_ss_100C_1v60`. Option A's worst path launches from `act_read_offset[0]`, which drives 261 loads in the pre-route report, and ends at a MAC product register. Each 20 ns mapped netlist matches its corresponding 40 ns netlist byte for byte. With the tested mapping settings, tightening the clock exposed timing failures without changing the mapped logic. Pre-route slew/capacitance violation counts were 3,109/19 for the baseline and 4,550/28 for Option A. No 50 MHz placement, routed timing or sign-off was performed.

The runner command was `wsl -d Ubuntu-22.04 --cd /mnt/d/Edge_AI_accelerator -- bash runs/synthesis-50mhz/run.sh`. The first attempt exited before synthesis because the two forced run directories were absent. The successful retry used fresh output directories. Each retains the exact command and configuration, RTL hashes, exit code and build log. [Baseline synthesis](../runs/synthesis-50mhz/baseline-r2/build/06-yosys-synthesis/reports/stat.rpt) · [Baseline pre-route STA](../runs/synthesis-50mhz/baseline-r2/build/12-openroad-staprepnr/summary.rpt) · [Option A synthesis](../runs/synthesis-50mhz/option-a-r2/build/06-yosys-synthesis/reports/stat.rpt) · [Option A pre-route STA](../runs/synthesis-50mhz/option-a-r2/build/12-openroad-staprepnr/summary.rpt)

### Targeted Option A mapping at 50 MHz

Reused the Option A RTL snapshot, 20 ns timing constraints, 8x2 configuration, pinned synthesis image and SKY130 PDK from the comparison above. Changed only synthesis mapping settings in isolated run configurations. All three runs exited 0 through pre-route STA. The synthesis exit status and electrical/timing status are distinct.

| Mapping | Cell area (µm²) | Worst setup slack (ns) | Worst hold slack (ns) | Setup violations | Worst-corner slew / cap violations |
|---|---:|---:|---:|---:|---:|
| Original AREA 0 | 101,472.32 | −5.1161 | +0.0303 | 36 | 4,550 / 28 |
| DELAY 0 | 124,038.96 | −10.9978 | +0.0189 | 66 | 9,270 / 63 |
| DELAY 0 with ABC buffering and sizing | 133,568.10 | +8.0494 | +0.0196 | 0 | 936 / 0 |
| AREA 0 with ABC buffering and sizing | 110,174.42 | +5.3167 | +0.0363 | 0 | 616 / 0 |

The AREA 0 buffered mapping is the preferred starting point for any 50 MHz physical trial. Its area increases 8.6% over the original Option A mapping. ABC uses `buffer -N 10 -S 750.0;upsize;dnsize`. In the slow-corner timing reports, the activation read-offset launch register's direct fanout drops from 261 loads to 9. The first buffer drives 10 loads on the worst reported path, which still ends at a MAC product register. The launch register's reported clock-to-Q delay drops from 6.515 ns to 0.967 ns.

Explicit register-to-register analysis used 1,783 launch and capture pins at each of the three pre-route corners. The worst explicit setup slack was +5.316731 ns for AREA 0 buffered and +9.060099 ns for DELAY 0 buffered, both at `nom_ss_100C_1v60`. The corresponding worst register hold slacks were +0.036328 ns and +0.019619 ns at `nom_ff_n40C_1v95`. The extra analysis used the same LibreLane fallback SDC and corner libraries. One initial report launch failed before STA because the Docker working directory was missing. The repeated launch produced the three reports for each buffered mapping.

No placement, routed timing, gate-level simulation, or sign-off was run at 50 MHz. The remaining slew violations and small ideal-clock hold margins require physical repair and extracted verification. The project target remains 25 MHz. [Preferred config](../runs/option-a-50mhz-targeted/area-buffer-size/config.json) · [STA summary](../runs/option-a-50mhz-targeted/area-buffer-size/build/12-openroad-staprepnr/summary.rpt) · [Slow-corner register timing](../runs/option-a-50mhz-targeted/area-buffer-size/registers-nom_ss_100C_1v60.rpt) · [Exact flow command](../runs/option-a-50mhz-targeted/area-buffer-size/command.json)

## Option A controller interface grouping — December 9, 2026

The `controller_a` ports were reordered and labeled by clock/reset, host commands, MAC pipeline, activation storage, weights, and result readout. The 32 port names, directions, widths, types and signedness remain the same. The only controller instantiation found in the repository uses named connections. Reordering a Verilog port list changes positional connections, so any external positional instantiation must be updated. The controller body is byte-for-byte unchanged. An independent read-only review and a separate interface-check script found no issues. The label pass added only comments and blank lines. [Interface check](../runs/phase7-option-a/controller-interface-reorder/check-ports.py)

The Option A suite passed 7/7 both before and after the labels, and all seven saved traces matched the earlier reference byte for byte. The final controller SHA-256 is `85be0d1f79cfdfba811d545a20a38e33b4825e820a7210e8c955adc344a1bc17`, in the uncommitted workspace at template HEAD `9b7c4c5441c83268b3e53596b471a4e92a3e2ab5`. Earlier equivalence, coverage and physical reports describe their identified prior source snapshots. [Final test results](../runs/phase7-option-a/controller-block-refactor/interface-reorder-final/phase7-option-a.xml) · [Trace comparison](../runs/phase7-option-a/controller-block-refactor/interface-reorder-final/trace-comparison.log)

## Option A controller block refactor — December 9, 2026

**Implementation closed.** `controller_a.v` uses one clocked block per register group. The FSM section contains command acceptance, ready, busy, clear and issue logic. The product-valid, compute-context, weight, activation/refill, operand-traversal and result sections each own their registers and contain their associated combinational logic. The result-lane mux remains combinational. The independent reviewer found no issues in the block split or subsequent assignment regrouping. The comments pass added eight lines, and the regrouping audit confirmed that all non-comment source lines were preserved. [Controller](../src/option_a/controller_a.v) · [Comments-only audit](../runs/phase7-option-a/controller-block-refactor/comments-audit.log) · [Assignment move audit](../runs/phase7-option-a/controller-block-refactor/assignment-move-audit.log)

**Controller equivalence closed.** A separately authored Yosys 0.62 check proved all 125 equivalence points against the original RTL and passed a separate three-step synchronous-reset SAT check on the regrouped source. After splitting the blocks and adding comments, all six RTL suites passed with 23 tests, including the dense baseline's 1,000 seeded comparisons. The seven Option A traces matched the archived run byte for byte across 23,438 logged edges. Simulation used Icarus 11.0, Cocotb 2.1.0 and workspace CPython 3.11.18. [Final formal proof](../runs/phase7-option-a/controller-block-refactor/equivalence.log) · [Six-suite regression](../runs/phase7-option-a/controller-block-refactor/final/) · [Trace comparison](../runs/phase7-option-a/controller-block-refactor/final/trace-comparison.log)

**Regrouped RTL verification closed.** All seven Option A tests passed again after the assignment moves, with zero failures, errors or skips. All seven traces again matched byte for byte. The follow-up read-only review confirmed the grouping and found no issues. [Regrouped RTL results](../runs/phase7-option-a/controller-block-refactor/organized/phase7-option-a.xml) · [Regrouped trace comparison](../runs/phase7-option-a/controller-block-refactor/organized/trace-comparison.log)

The final controller SHA-256 is `28a501c1ccc0a6fcc701dad10fc10023e47681e77c23b95a918cfb866173cee5` in the dirty working tree at template HEAD `9b7c4c5441c83268b3e53596b471a4e92a3e2ab5`. The other five Option A synthesis sources match their archived physical-build hashes. Prior synthesis and physical results identify the earlier source snapshot. This refactor has no new mapped or routed timing evidence.

Run from WSL at the repository root:

```bash
bash runs/phase7-option-a/controller-block-refactor/run-equivalence.sh
bash runs/phase7-option-a/controller-block-refactor/check-rtl.sh final
bash runs/phase7-option-a/controller-block-refactor/check-rtl.sh organized
```

## GF180 workflow migration — December 10, 2026

Compared the local workflows, devcontainer settings, and `src/config.json` with official GF template revision `e0d770f2c5683019858465324f6a4c36e94504db`. They match the template. The GDS workflow uses `tt-gds-action@ttgf26c` with `gf180mcuD`. The gate-level harness loads the template's GF180 seven-track cell models. `info.yaml` selects the six dense baseline sources, `4x4` tiles and 50 MHz metadata. The RTL and archived SKY130 physical results were preserved.

Ran `python tt/tt_tool.py --pdk gf180mcuD --create-user-config` in WSL using support tools revision `53ac72e47ea11d042505263ca35e0a7683d12a86`. Wrapper port validation passed. The merged config selects the baseline top, GF180 `tt_block_4x4_pgvdd.def`, a 1,440.32 × 736.96 µm die, and `clk` at 20 ns. The default RTL suite passed two tests and `phase5-dense` passed five tests, including 1,000 comparisons at master seed 60824. Both result XML files passed `cocotb_tools.check_results`. Tool versions were Icarus 11.0 and Cocotb 2.1.0. [Reproduction script](../runs/gf180-workflow-check/verify.sh) · [RTL XML](../runs/gf180-workflow-check/rtl/results.xml) · [Dense XML](../runs/gf180-workflow-check/dense/results.xml)

Workspace HEAD was `9b7c4c5441c83268b3e53596b471a4e92a3e2ab5` with uncommitted accelerator and migration changes. No GF180 synthesis, P&R, gate-level simulation, or GitHub workflow run was performed for this migration.

## Simulation Makefile cleanup — December 11, 2026

`make -C test test-all` runs six RTL suites. The descriptive targets use separate build directories, and historical phase targets and selectors remain compatible. The default command still runs the baseline pin tests and writes `test/results.xml` for CI.

Rebuilt with `make -C test -B -j6 test-all` in the workspace WSL toolchain (GNU Make 4.3, Icarus 11.0, Cocotb 2.1.0, Python 3.11.18). Checked all six XML files independently. Smoke, MAC, operands, controller, dense and Option A passed 2, 4, 2, 3, 5 and 7 tests respectively, with zero failures, errors or skips. The dense suite completed all 1,000 comparisons at seed 60824. Workspace HEAD is `9b7c4c5441c83268b3e53596b471a4e92a3e2ab5` with uncommitted changes. The GF180 gate-level source selection was inspected. Gate-level simulation remains pending because the cached netlist is SKY130. [RTL log](../runs/makefile-test-all-final.log)

## Option A GF180 synthesis — December 11, 2026

Ran `bash scripts/synth_option_a_gf180.sh` in WSL. The script snapshots the six Option A RTL files, including the shared weight buffer, generates a separate Tiny Tapeout manifest for `tt_um_edge_ai_accelerator_a`, and stops the Classic flow after `Checker.NetlistAssignStatements`. The root provider manifest still selects the dense baseline. Workspace HEAD was `9b7c4c5441c83268b3e53596b471a4e92a3e2ab5` with uncommitted RTL and workflow files. Input hashes and the exact command are in `runs/option-a-gf180.JVGwPR/`. [Input hashes](../runs/option-a-gf180.JVGwPR/inputs.sha256) · [Command](../runs/option-a-gf180.JVGwPR/command.txt)

The Tiny Tapeout GF template reference is `e0d770f2c5683019858465324f6a4c36e94504db`, with support tools revision `53ac72e47ea11d042505263ca35e0a7683d12a86`. The run used LibreLane 3.0.14 at image digest `sha256:f91b21d75f79871f9ccf37451020b5d2f7b3236881a997ff709c561e8280a30f`, Yosys 0.62, Verilator 5.044 and `gf180mcuD` PDK revision `54435919abffb937387ec956209f9cf5fd2dfbee`. The resolved configuration sets `clk` to 20 ns and uses the GF180 4×4 DEF (1,440.32 × 736.96 µm). LibreLane reported legacy template keys during config loading. The Yosys and ABC logs confirm mapping with the seven-track `nom_tt_025C_3v30` library. [Resolved configuration](../runs/option-a-gf180.JVGwPR/synthesis/resolved.json) · [Build log](../runs/option-a-gf180.JVGwPR/build.log)

**Synthesis passed.** The mapped design has 8,189 cells, 269,212.7424 µm² of standard-cell area and 113,507.2064 µm² of sequential cell area (42.16%). The recorded lint warning/error, inferred latch, unmapped cell and synthesis check error counts are all zero. **Physical verification is pending.** Static timing analysis, placement, routing, physical checks and GF180 gate-level simulation were outside this run. [Mapped netlist](../runs/option-a-gf180.JVGwPR/synthesis/final/nl/tt_um_edge_ai_accelerator_a.nl.v) · [Cell statistics](../runs/option-a-gf180.JVGwPR/synthesis/06-yosys-synthesis/reports/stat.rpt) · [Metrics](../runs/option-a-gf180.JVGwPR/synthesis/final/metrics.json)

### Option A delay-oriented synthesis at 20 ns

Reran the same source snapshot and GF180 library with LibreLane 3.0.14. The original `AREA 0` mapping already used a 20 ns clock. The rerun kept that period and set `SYNTH_STRATEGY` to `DELAY 0` and `SYNTH_ABC_BUFFERING` to true in an isolated configuration. Lint and synthesis checks passed. The run included pre-placement STA. [Rerun script](../runs/option-a-gf180-20ns-timing.sh) · [Exact command](../runs/option-a-gf180.uSnFm4/command.txt)

At `nom_ss_125C_3v00`, pre-placement setup WNS worsened from −59.1372 ns to −103.2921 ns. The same `act_read_offset[0]` register still launches the worst path. Its direct loads rose from 146 to 508, and reported clock-to-Q delay rose from 39.8627 ns to 96.4116 ns. The rerun mapped 12,281 cells and 348,771.1808 µm², compared with 8,189 cells and 269,212.7424 µm² in the prior mapping. This synthesis experiment did not achieve the 20 ns target. [Rerun metrics](../runs/option-a-gf180.uSnFm4/synthesis/final/metrics.json) · [Worst path](../runs/option-a-gf180.uSnFm4/synthesis/12-openroad-staprepnr/nom_ss_125C_3v00/max.rpt)

### Option A delay-oriented synthesis at 50 ns

Reran `DELAY 0` with ABC buffering using `bash runs/option-a-gf180-50ns-timing.sh`. Only `CLOCK_PERIOD` changed from 20 to 50 ns in the isolated flow configuration. The synthesized netlist matches the 20 ns delay-oriented result byte for byte and has 12,281 cells and 348,771.1808 µm² of standard-cell area. Lint and synthesis checks passed. [Run command](../runs/option-a-gf180.8UdzDm/command.txt) · [Netlist](../runs/option-a-gf180.8UdzDm/synthesis/final/nl/tt_um_edge_ai_accelerator_a.nl.v)

Pre-placement setup slack was −73.2921 ns at `nom_ss_125C_3v00` and −13.9751 ns at `nom_tt_025C_3v30`. The fast corner had zero negative setup slack. The slow-corner worst path still launches at `act_read_offset[0]`. It arrives at 121.9945 ns with a required time of 48.7023 ns. The experiment missed 50 ns, and the approved project target remains 20 ns. [Timing summary](../runs/option-a-gf180.8UdzDm/synthesis/12-openroad-staprepnr/summary.rpt) · [Worst path](../runs/option-a-gf180.8UdzDm/synthesis/12-openroad-staprepnr/nom_ss_125C_3v00/max.rpt)

### Option A GF180 placement, routing, and extracted STA at 20 ns

Resumed the original `AREA 0` run from its completed detailed placement state with `bash runs/option-a-gf180.JVGwPR/route-through-sta.sh`. The continuation kept the same 20 ns constraint, GF180 `4x4` floorplan, LibreLane 3.0.14 image and PDK revision `54435919abffb937387ec956209f9cf5fd2dfbee`. It ran from `OpenROAD.CTS` through `OpenROAD.STAPostPNR` and exited 0. [Exact command](../runs/option-a-gf180.JVGwPR/routing-sta-command.txt) · [Input hashes](../runs/option-a-gf180.JVGwPR/routing-sta-inputs.sha256) · [Flow log](../runs/option-a-gf180.JVGwPR/routing-sta.log)

**Placement and routing completed.** OpenROAD reported 35.55% standard-cell utilization, zero global-routing overflow, zero detailed-router DRC violations, zero router antenna violations, and zero critical disconnected pins. The flow saved routed DEF and ODB, extracted SPEF for all three RC corners, and ran STA across all nine configured corners. [Metrics](../runs/option-a-gf180.JVGwPR/routing-sta/final/metrics.json)

**The design missed 20 ns setup timing.** Worst setup slack was −30.8335 ns at `max_ss_125C_3v00` and setup TNS at that corner was −25,524.22 ns. At `nom_tt_025C_3v30`, setup WNS was −4.8729 ns. Worst hold slack across all corners was +0.4302 ns, with zero hold violations. The worst setup path runs from `act_read_offset[2]` to product register bit 13 in `macs.pe10`. The launch register drives three direct loads and has 2.6124 ns of clock-to-output delay on that path. STA still reports slew, capacitance and fanout violations. GDS generation, sign-off DRC, LVS and provider checks were outside the requested stop point. [Nine-corner STA summary](../runs/option-a-gf180.JVGwPR/routing-sta/21-openroad-stapostpnr/summary.rpt) · [Worst setup path](../runs/option-a-gf180.JVGwPR/routing-sta/21-openroad-stapostpnr/max_ss_125C_3v00/max.rpt)

### GF180 clock target update — December 11, 2026

Regenerated the default configuration with `python tt/tt_tool.py --pdk gf180mcuD --create-user-config` and the candidate with `bash scripts/synth_option_a_gf180.sh --prepare-only`. Both Tiny Tapeout port checks passed. Both merged configurations use `clk` at 40 ns, the GF180 `4x4` DEF, and 25 MHz provider metadata. The default manifest selects `tt_um_edge_ai_accelerator` and the isolated candidate selects `tt_um_edge_ai_accelerator_a`. This checkpoint covers configuration generation. Placement, routing and STA at 40 ns remain pending. [Default config](../src/config_merged.json) · [Option A config](../runs/option-a-gf180.ey5aNx/src/config_merged.json)

### Option A GF180 placement, routing, and extracted STA at 40 ns

Ran `bash runs/option-a-gf180.ey5aNx/run-through-sta.sh` from the repository root in WSL. The rerun used the same Option A RTL, GF180 `4x4` footprint, `AREA 0` strategy, LibreLane 3.0.14 image digest, and `gf180mcuD` PDK revision `54435919abffb937387ec956209f9cf5fd2dfbee` as the 20 ns routed run. The synthesized netlist matches the prior mapping byte for byte. The full run from synthesis through `OpenROAD.STAPostPNR` exited 0. [Input hashes](../runs/option-a-gf180.ey5aNx/inputs.sha256) · [Exact command](../runs/option-a-gf180.ey5aNx/routing-sta-command.txt) · [Flow log](../runs/option-a-gf180.ey5aNx/routing-sta.log)

**Placement and routing completed.** Standard-cell utilization was 35.49%. Global routing reported zero overflow, and detailed routing reported zero router DRC violations, zero antenna violations and zero critical disconnected pins. **The design missed 40 ns setup timing.** Worst setup slack was −13.2986 ns at `max_ss_125C_3v00`, with 601 failing endpoints at that corner and −2,617.51 ns setup TNS. The typical nominal-RC corner had +11.3422 ns setup slack. Worst hold slack was +0.4283 ns with zero hold violations across all nine corners. Worst reported electrical counts were 1,606 slew, 9 capacitance and 93 fanout violations. The run stopped after extracted STA. [Nine-corner STA summary](../runs/option-a-gf180.ey5aNx/routing-sta/55-openroad-stapostpnr/summary.rpt) · [Routed database](../runs/option-a-gf180.ey5aNx/routing-sta/final/odb/tt_um_edge_ai_accelerator_a.odb) · [Metrics](../runs/option-a-gf180.ey5aNx/routing-sta/final/metrics.json)
