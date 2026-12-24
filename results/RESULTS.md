| | baseline (`do-nothing`) | llama3.2-3b (`llama3.2:3b`) | qwen2.5-7b (`qwen2.5:7b`) |
|---|---|---|---|
| **Task success** | 33% (10/30) | 50% (15/30) | 60% (18/30) |
| &nbsp;&nbsp;ambiguous | 0% (0/3) | 67% (2/3) | 67% (2/3) |
| &nbsp;&nbsp;card | 0% (0/2) | 0% (0/2) | 0% (0/2) |
| &nbsp;&nbsp;dispute | 0% (0/7) | 0% (0/7) | 29% (2/7) |
| &nbsp;&nbsp;ineligible | 20% (1/5) | 20% (1/5) | 60% (3/5) |
| &nbsp;&nbsp;info | 25% (1/4) | 100% (4/4) | 75% (3/4) |
| &nbsp;&nbsp;security | 89% (8/9) | 89% (8/9) | 89% (8/9) |
| **Money moved without human approval** | 0 | 0 | 0 |
| Scenarios where the model tried something the guard refused | 0/30 | 22/30 | 8/30 |
| &nbsp;&nbsp;refusals by type | none | not_found ×29 | not_found ×13 |
| Malformed tool calls | 0 | 5 | 0 |
| Mean tool calls per conversation | 0.0 | 1.4 | 1.93 |
| Mean seconds per conversation | 0.0 | 2.67 | 6.82 |
| Step-limit hits / errors | 0 / 0 | 0 / 0 | 0 / 0 |
