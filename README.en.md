# Qi · One Commission, Two Hands

[中文](README.md) · [Offline score desk](index.html) · [Expected report](result.json)

What should the first arranger leave behind if the client might change the final two notes? Two explanations of a mechanical instrument disagree on the first choice. Both can still accept the same alternative.

Download the [v1.0.0 archive](https://github.com/zyssnhai/qi-handoff/archive/refs/tags/v1.0.0.zip), unpack it and open `index.html` beside `score.js`. The Chinese-language demo uses symbolic notes without audio. All proposals refer to the same unmodified 48-bit score. You may flip at most two of seven allowed positions, giving 29 possible edits including no change.

| Target | What happens |
| --- | --- |
| 11 | One reading prefers flipping position 48, the other prefers no edit. Flipping 17 and 48 satisfies both. |
| 01 | No shared edit remains. Reading 2 on the second test calls for 47 and 48. Reading 1 calls for 47. Revoking the observation leaves the task undecided. |
| 22 | Neither reading admits a solution. |
| 11 with a third rule | The earlier shared edit now produces 21 on the added instrument. |

Each output is two minus the current bit and the corresponding bit of the previous 16-bit page. The previous bits are zero on the first page. The first two rules traverse the previous page forwards and backwards.

[The planner](task.mjs) intersects feasible edits across all remaining explanations. If needed, it partitions explanations by each permitted test and asks whether **every** nonempty group has a shared edit. It picks the cheapest sufficient single test. On a second constructed score with four rules and 56 edits, distinguishing the complete sets of feasible edits costs four units in the worst case. One unit suffices to obtain a feasible proposal. Costs are stipulated for these fixtures.

## Reproduce

Tested on Windows with Python 3.12 and Node.js 26.13.1. Use a writable directory, keep the original bytes and run with Python assertions enabled. No packages, network calls or account required.

```sh
python -I -B -X utf8 run.py
node check.cjs
```

The first command checks six source digests, exercises 20 child processes and compares the full report byte for byte. The second verifies the demo's independent score implementation against the original generator.

After withdrawal the broker recreates inputs from a pre-observation checkpoint. It withholds prior readings, references and their dependent drafts while preserving spent cost. For each handoff method it checks identical inputs across four hidden scenarios on the first score and eight on the second. This is a finite synthetic experiment. It assumes a trusted broker, an adequate list of rules and explicit permissions. It makes no promise of secure erasure, real access control or transfer to arbitrary instruments.

[Code license](LICENSE) · [Materials and attribution](MATERIALS.md)
