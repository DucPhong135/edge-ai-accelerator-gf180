# Option A RTL coverage — December 9, 2026

The existing seven Option A Cocotb tests passed with Verilator 5.044 and cocotb 2.1.0. The tensor seed was `71208`, with nine convolution comparisons. This is the existing directed suite; the separate 1,000-case Option A qualification is still pending. The source revision is the dirty working tree at template HEAD `9b7c4c5441c83268b3e53596b471a4e92a3e2ab5`. The controller SHA-256 was `28a501c1ccc0a6fcc701dad10fc10023e47681e77c23b95a918cfb866173cee5`. All source and test hashes are in the [run manifest](../runs/option-a-coverage/versions-and-hashes.txt).

Verilator was built with `--coverage-line --coverage-toggle`. The table counts emitted coverage points with a nonzero count. Verilator's `line` points represent instrumented blocks, and its `branch` points in this build arise from `--coverage-line`. Toggle points count each bit transition direction separately. Counts for repeated instances are aggregated by Verilator's default coverage behavior. The harness is excluded from the RTL totals.

| RTL file | Line points hit | Branch points hit | Toggle points hit |
|---|---:|---:|---:|
| `controller_a.v` | 23 / 24 | 34 / 34 | 526 / 534 |
| `activation_buffer_a.v` | 1 / 1 | 2 / 2 | 1,327 / 1,334 |
| `weight_buffer.v` | 1 / 1 | 4 / 4 | 78 / 78 |
| `mac_pe_a.v` | 2 / 2 | 6 / 6 | 464 / 464 |
| `mac_array_a.v` | No line points emitted | No branch points emitted | 336 / 336 |
| `project_a.v` | No line points emitted | No branch points emitted | 501 / 534 |
| **RTL total** | **27 / 28 (96.4%)** | **46 / 46 (100%)** | **3,232 / 3,280 (98.5%)** |

The uncovered line point is the `default` arm of the result-lane `case` at [controller_a.v:229](../src/option_a/controller_a.v). Its selector is two bits wide, and the four explicit arms cover all four binary values. The case default cannot be reached with a binary selector. This Verilator run uses a two-state model and does not assess unknown-state behavior. Unhit toggle points include fixed-direction output bits and other bit transitions. Inspect the raw data before classifying each point.

Coverage point counts do not establish functional coverage, complete scenario coverage, timing closure or proof of correctness. No explicit coverage bins for scenarios such as E37 refill timing were collected. The existing tests assert those scenarios, and their test outcomes remain separate from the code-coverage metrics.

The [checked XML](../runs/option-a-coverage/sim_build/option_a/results.xml) records seven passes and no failures, errors or skips. [Raw coverage data](../runs/option-a-coverage/coverage.dat), [annotated RTL](../runs/option-a-coverage/annotated/), [LCOV export](../runs/option-a-coverage/coverage.info) and [simulation log](../runs/option-a-coverage/simulation.log) are retained. The LCOV export combines point types in its line/branch records, so use the raw Verilator point types for the separate counts in this table.

The local run used the pinned LibreLane image and a project-local Cocotb Python environment and Make wrapper. The simulation compiled with `-Wno-fatal`; the build log contained no Verilator warning or error messages. The first setup attempts failed before simulation because the host Python interpreter and GNU Make were absent from the container. The successful run's command and build configuration are in [run.sh](../runs/option-a-coverage/run.sh) and [Makefile](../runs/option-a-coverage/Makefile). Docker Desktop was started to run the existing cached image.
