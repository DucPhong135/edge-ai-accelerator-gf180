# A, B and D preliminary 25 MHz timing

## Result

All three connected datapath study tops completed synthesis and pre-route STA at 40 ns. Reported setup and hold slacks are positive at the three nominal-interconnect PVT corners. Full candidate timing closure remains pending.

| Option | Worst setup slack, ns | Worst hold slack, ns | Setup / hold total negative slack, ns |
|---|---:|---:|---:|
| A | 10.6418 | 0.0303 | 0.0000 / 0.0000 |
| B | 9.9590 | 0.0309 | 0.0000 / 0.0000 |
| D | 6.5968 | 0.0309 | 0.0000 / 0.0000 |

## Limits affecting the conclusion

- These tops connect the studied activation banks, dense weight buffers, four signed multipliers, product registers, directly selected accumulator contexts and registered byte readout. A has four contexts and one weight buffer, B has eight contexts and one weight buffer, and D has eight contexts and two weight buffers.
- Addresses, issue/commit strobes, read selectors and ownership decisions enter as external inputs. The study uses the provider generic SDC with 8 ns input/output delays, 0.25 ns clock uncertainty, ideal clock distribution and the baseline 40 ns constraint. Candidate controllers, prefetch protocol, reset of metadata and compression logic remain unimplemented.
- These results cover nom_tt_025C_1v80, nom_ss_100C_1v60 and nom_ff_n40C_1v95. Placement, routed parasitics, clock-tree insertion and the full nine-corner post-route check remain pending.
- The pre-route summary reports capacitance and slew violations. Positive setup/hold slack therefore does not establish electrical timing closure. Buffering and physical repair can change both area and path delay.
- The flow reports register-to-register setup slack as N/A in its summary. The aggregate slack values above are reported metrics and do not establish that every intended feedback path has received a complete timing check. Inspect path coverage and explicit feedback paths in the integrated flow before accepting candidate timing.
- Candidate functional simulation and preservation of the intended compute schedule remain pending. The study linter is disabled. These runs provide preliminary feasibility evidence without selecting or integrating a candidate.

## Reproduction and evidence

Toolchain is the pinned LibreLane 3.0.17 image, Yosys 0.62 and SKY130 HD PDK 8afc8346a57fe1ab7934ba5a6056ea8b43078e71. Workspace template HEAD is 9b7c4c5441c83268b3e53596b471a4e92a3e2ab5 with uncommitted implementation and study files.

```bash
docker run --rm --entrypoint python3 -v "$PWD:$PWD" -w "$PWD" \
  ghcr.io/librelane/librelane:3.0.17 scripts/candidate_timing.py
```

The script refuses to overwrite `runs/candidate-timing`. Refresh this report with `python scripts/candidate_timing.py --summarize`.

Each option directory preserves candidate.v, config.json, resolved.json, command.json, build.log and the mapped netlist. The `08-openroad-staprepnr/summary.rpt` and per-corner `max.rpt`, `min.rpt`, and `checks.rpt` contain the timing evidence.
