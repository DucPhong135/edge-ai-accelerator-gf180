# Option D component estimate

Option D combines eight accumulator contexts, six 12-byte activation banks and two 72-byte weight buffers.

| Measurement | Synthesized cell area |
|---|---:|
| Single dense weight buffer | 25,197.9 µm² |
| Two dense weight buffers and selection | 48,868.1 µm² |
| Added weight-buffer logic | 23,670.2 µm² |

Combining these measured deltas with the previous accumulator and activation study gives an estimated routed area of **207,907–228,935 µm²**, or **68.7–75.7% core utilization** in the 8×2 footprint.

The lower estimate multiplies the measured synthesis increase by the baseline physical-area uplift of 1.337. The upper estimate adds 20% to that increase for integration. This allowance is an assumption, and neither endpoint is a guaranteed bound.

## Interpretation

The estimate warrants integrated feasibility checks. At this density, clock distribution, long context-selection paths and routing congestion can determine fit. Passing 25 MHz and preserving the candidate schedule require integrated timing analysis and placement/routing.

## What was measured

Both runs used LibreLane 3.0.17, Yosys 0.62, SKY130 HD, PDK revision `8afc8346a57fe1ab7934ba5a6056ea8b43078e71`, and the baseline 40 ns synthesis target. Both completed synthesis. Register counts matched 576 and 1,152 payload bits. The isolated study configurations disable the flow linter. Functional simulation remains pending.

The second component supports one byte write to an inactive bank while the active bank provides its weight pair. It reuses the baseline dense weight-buffer RTL and adds bank write gating and a 16-bit output mux. The input bank selections stand in for controller decisions. Safe bank handoff, independent fill counts, command decoding, activation ownership, and compression validity are outside this component. In particular, the estimate covers dense payloads and selection; compressed loading still needs additional logic. This study selects no candidate protocol or architecture.

## Reproduce

From WSL at the repository root, with the existing PDK cache, run:

```bash
docker run --rm --entrypoint python3 -v "$PWD:$PWD" -w "$PWD" \
  ghcr.io/librelane/librelane:3.0.17 scripts/option_d_synthesis.py
```

Use `--output-dir runs/option-d-study-r2` to preserve earlier runs. Refresh this report from completed results using `python scripts/option_d_synthesis.py --summarize`. Generated RTL, exact configuration, command and synthesis reports are in `runs/option-d-study/weight1/` and `weight2/`. Earlier component results are in `runs/component-study/`.
