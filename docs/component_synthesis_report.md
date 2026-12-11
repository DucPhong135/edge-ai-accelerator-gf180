# Component synthesis estimate

## Measured component area

These isolated synthesis results use LibreLane 3.0.17, its Yosys 0.62, SKY130 HD, open_pdks revision `8afc8346a57fe1ab7934ba5a6056ea8b43078e71`, and the baseline 40 ns constraint. They stop at synthesis. Routed fit and timing remain pending.

| Component | Cell area, µm² | Cells | Sequential area, µm² |
|---|---:|---:|---:|
| acc1 | 12,439.4 | 1140 | 2,722.6 |
| acc4 | 35,853.1 | 3210 | 10,890.4 |
| acc8 | 62,264.7 | 5268 | 21,780.9 |
| activation48 | 20,158.1 | 1382 | 8,167.8 |
| activation6 | 25,323.0 | 1715 | 12,251.8 |

## Estimated integrated area

The measured baseline occupies 102,767 µm² of a 302,420 µm² core. For each configuration, subtract the one-context component and original activation component as applicable, then add their replacements. Multiply the measured area increase by the baseline physical area uplift of 1.337. The range below adds zero to 20% extra allowance to that increase for control and integration. That allowance is an engineering assumption.

| Configuration | Estimated routed cell area, µm² | Estimated utilization |
|---|---:|---:|
| 4 contexts, original activation buffer | 134,063–140,322 | 44.3–46.4% |
| 4 contexts, six activation banks | 140,966–148,606 | 46.6–49.1% |
| 8 contexts, original activation buffer | 169,365–182,685 | 56.0–60.4% |
| 8 contexts, six activation banks | 176,269–190,969 | 58.3–63.1% |

## Scope and limitations

- Each context holds four INT32 sums. Each PE shares one 32-bit adder across contexts and sign-extends a supplied INT16 product. Multipliers and product registers remain in the baseline area.
- Synchronous clear zeros every sum. The external controller must keep the selected context associated with its pending product. The component has independent compute and read context inputs and direct byte selection.
- Six activation banks hold 72 bytes total. A common row/channel offset feeds two bank selections. One external write targets one bank. Payload has no reset, matching the baseline buffer.
- Ownership, fill counts, context latching, prefetch protocol, window rotation, reset of metadata and compression validity require integration. These are estimates for dense components. The optional second weight buffer is outside this run.
- The one-context reference includes the same component interface as the multi-context cases. Synthesis can optimize the standalone components differently from the full design.
- ABC mapping targets 40 ns through the pinned flow. This study does not establish candidate path slack, initiation interval, or preservation of the 37-period schedule. Those require integrated timing and behavioral verification.
- All five synthesis commands exited successfully. Register counts were checked against 128, 512, 1024, 384 and 576 bits respectively. Functional simulation of these study components is pending. The standalone synthesis configurations turn off the flow linter; the baseline flow configuration is preserved.

## Reproduce and inspect

Run from WSL in the repository root. Use `--output-dir runs/component-study-r2` for a fresh run. The script preserves existing results by refusing to overwrite them.

```bash
docker run --rm --entrypoint python3 -v "$PWD:$PWD" -w "$PWD" \
  ghcr.io/librelane/librelane:3.0.17 scripts/component_synthesis.py
```

Refresh this report from completed runs with `python scripts/component_synthesis.py --summarize`.

Per-component generated Verilog, configuration, exact command, synthesis log, mapped netlist and `reports/stat.rpt` are under `runs/component-study/<component>/`. These files preserve the actual component assumptions.
