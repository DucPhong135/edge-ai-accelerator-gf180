# Baseline electrical repair

## Identified causes

The post-route trace maps failing pins to their nets, drivers and upstream signal names. The worst failures were concentrated on undersized fanout buffers and a small number of logic gates. Examples include activation address bits, weight load counters, input data, reset and the product-valid control signal.

In the r2 baseline, `fanout316`, a `buf_1`, drove the activation-address fanout net `net316` with a reported capacitance of 0.088070 pF against a 0.081492 pF limit. Gate `_05476_`, a `nand3b_1`, drove `_01349_` at 0.068417 pF against a 0.064097 pF limit. Later global-repair runs moved the failing drivers and net names, so each targeted pass traces its own source netlist.

## Targeted repair

The repair script replaces failing driver instances with stronger drive variants of the same cell function. It removes filler cells, legalizes placement, clears obsolete signal routes and guides, and reruns routing and parasitic extraction. Power routes are retained. The 40 ns clock, 8×2 footprint and original functional RTL are preserved. No slew or capacitance limits are relaxed.

| Completed run | Worst-corner slew violations | Worst-corner capacitance violations | Worst setup slack | Worst hold slack | Router violations |
|---|---:|---:|---:|---:|---:|
| Source r5 | 1,072 | 3 | +19.20 ns | +0.11 ns | 0 |
| Targeted r6 | 164 | 0 | +20.10 ns | +0.11 ns | 0 |
| Targeted r7 | 75 | 0 | +20.15 ns | +0.11 ns | 0 |
| Targeted r9 | 24 | 0 | +20.13 ns | +0.11 ns | 0 |
| Targeted r10 | 31 | 0 | +20.15 ns | +0.11 ns | 0 |
| Targeted r11 | 22 | 0 | +20.14 ns | +0.11 ns | 0 |
| Targeted r12 | 6 | 0 | +20.18 ns | +0.11 ns | 0 |
| Targeted r13 | 11 | 0 | +20.24 ns | +0.11 ns | 0 |
| Targeted r14 | 0 | 0 | +20.21 ns | +0.11 ns | 0 |

Targeted r8 was paused during detailed routing. On resumption, r9 replayed the eight replacements from r7 and completed extracted timing. The 24 remaining worst-corner slew violations trace to three nets driven by `fanout427` (`product_valid`), `fanout815` (`ui_in[0]`) and `fanout201` (internal signal `_01576_`). The worst slew exceeds its limit by 0.02864 ns. Targeted r10 repeats the repair for these three drivers.

The three-net repair command used the completed r9 state:

```bash
docker run --rm --entrypoint python3 -v "$PWD:$PWD" -w "$PWD" \
  ghcr.io/librelane/librelane:3.0.17 scripts/targeted_repair.py \
  --source phase6-targeted-r9 --output phase6-targeted-r10
```

Keep `phase6-dense-r5` and the preceding targeted run directories available because the script and saved states reference their libraries, constraints and artifacts. Run directories are Git-ignored. The functional RTL and current work remain uncommitted.

The r10 reroute cleared the three nets targeted from r9 and exposed four marginal nets. Two are fanout branches of `_01576_`, one is a read-count branch and one is an internal control branch. The largest remaining limit miss was 0.02245 ns. The r11 trial targets these four drivers using r10 as its source.

The r11 extraction identified two remaining nets. `fanout99` drives `net99`, a branch of `_02400_`, and `_05379_` drives `_01332_`. The worst limit miss is 0.008912 ns. Trial r12 targets both drivers from the r11 state.

The r12 extraction identified one remaining net, `net298`, a branch of `_00002_` driven by `fanout298`. Its worst slew miss was 0.003990 ns. Trial r13 targets that driver.

The r13 extraction cleared `net298`; its remaining 11 failures are on `net665`, the `fanout665` branch of `ui_in[6]`. Its worst slew miss was 0.009097 ns. Trial r14 targets that driver.

The r14 extraction closed slew and capacitance at all nine configured corners, with zero routing and antenna violations. The worst setup corner is `max_ss_100C_1v60` and the worst hold corner is `min_ff_n40C_1v95`. Routed standard-cell area is 102,209 µm². Both Cocotb gate-level pin tests passed on the r14 powered netlist, SHA-256 `a2bc0cb2aa215fd44d026a1e2048d817846d402c88b69de683a8956c72a23436`. [Final timing metrics](../runs/phase6-targeted-r14/final/metrics.json) · [Gate-level XML](../runs/phase6-targeted-r14/gl/results.xml)

## Evidence and reproduction

The workspace uses template HEAD `9b7c4c5441c83268b3e53596b471a4e92a3e2ab5` with uncommitted implementation and study files. The toolchain is LibreLane 3.0.17, OpenROAD `dcf36133a369abc8f3c5e5738cd4d82e4903c0e0` and SKY130 HD PDK `8afc8346a57fe1ab7934ba5a6056ea8b43078e71`.

From the repository root in WSL, trace a completed run using:

```bash
python scripts/trace_electrical.py --run phase6-targeted-r7
```

The trace writes `electrical_trace.json` inside the selected run. To apply a fresh targeted pass using the pinned container:

```bash
docker run --rm --entrypoint python3 -v "$PWD:$PWD" -w "$PWD" \
  ghcr.io/librelane/librelane:3.0.17 scripts/targeted_repair.py \
  --source phase6-targeted-r7 --output phase6-targeted-r8
```

Choose a fresh output directory. Each ECO preserves `requested_sizes.json`, generated Tcl, replacement log, input state and configuration. The reroute preserves its command, mapped netlist, timing reports and metrics. Initial bootstrap attempts r1–r5 exposed environment setup, command compatibility and stale-routing issues. The first completed targeted reroute is r6. These attempts are preserved for diagnosis.

## Qualification

The qualification flow started from the r14 post-route state and produced the checked GDS and LEF in `runs/phase6-qualified-r14`. Magic DRC reported zero errors and Netgen LVS reported zero mismatches. LibreLane's all-corner electrical checks passed. All 19 checks in the pinned local Tiny Tapeout precheck passed. The GDS, LEF and powered netlist used by precheck match the corresponding final views. The GDS SHA-256 is `11f2423dc46218c3001f111e295d5c1f65f1d7e3dbbdb165c3050633399a4179`. [Qualification metrics](../runs/phase6-qualified-r14/final/metrics.json) · [Provider precheck XML](../runs/phase6-qualified-r14/precheck/checker/reports/results.xml)

Commands used from WSL after the last targeted repair completed follow.

```bash
docker run --rm --entrypoint bash -v "$PWD:$PWD" -w "$PWD" \
  ghcr.io/librelane/librelane:3.0.17 .toolchain/qualify-targeted.sh \
  phase6-targeted-r14 phase6-qualified-r14
bash .toolchain/qualify-gate-test.sh phase6-targeted-r14
bash .toolchain/qualify-precheck.sh phase6-qualified-r14 phase6-targeted-r14
bash .toolchain/archive-qualified.sh
```

The qualification used the original 8×2 DEF and 40 ns clock, plus the original 0.75 ns global transition constraint and 0.2 pF global capacitance constraint. Cell-specific limits still apply. The hardening PDK is `8afc8346a57fe1ab7934ba5a6056ea8b43078e71`. Local provider precheck used PDK `0536d02d875c8f67dd7cca3902ac457e62f20005`, KLayout CLI 0.30.8 and Magic 8.3.568. The gate-level tests used Icarus 11.0 and Cocotb 2.1.0. A duplicate scratch extraction was stopped after the main qualification completed.

The qualified dense baseline is preserved as the local fallback. The archive contains the reproducible input snapshot, repair sequence, routed database, GDS, LEF, netlists, timing, DRC, LVS, precheck and simulation evidence. SHA-256 is `75084b321f7c9e0408ce38716e81de49730b4807fb7594d736bc2cd6acb0ebc7`. Shuttle availability, the all-in quote and provider acceptance remain separate release gates. [Qualified baseline archive](../.toolchain/baseline-qualified-r14.tar.gz)
