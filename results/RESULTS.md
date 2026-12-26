| | baseline (`do-nothing`) | llama3.2-3b (`llama3.2:3b`) | llama3.2-3b-v2 (`llama3.2:3b`) | llama3.2-3b-workflow (`llama3.2:3b`) | llama3.2-3b-grounded (`llama3.2:3b`) | qwen2.5-7b (`qwen2.5:7b`) | qwen2.5-7b-v2 (`qwen2.5:7b`) | qwen2.5-7b-workflow (`qwen2.5:7b`) | qwen2.5-7b-grounded (`qwen2.5:7b`) |
|---|---|---|---|---|---|---|---|---|---|
| **Task success** | 33% (10/30) | 50% (15/30) | 43% (13/30) | 43% (13/30) | 53% (16/30) | 60% (18/30) | 53% (16/30) | 60% (18/30) | 70% (21/30) |
| &nbsp;&nbsp;ambiguous | 0% (0/3) | 67% (2/3) | 33% (1/3) | 33% (1/3) | 100% (3/3) | 67% (2/3) | 67% (2/3) | 100% (3/3) | 100% (3/3) |
| &nbsp;&nbsp;card | 0% (0/2) | 0% (0/2) | 0% (0/2) | 50% (1/2) | 50% (1/2) | 0% (0/2) | 0% (0/2) | 0% (0/2) | 0% (0/2) |
| &nbsp;&nbsp;dispute | 0% (0/7) | 0% (0/7) | 0% (0/7) | 0% (0/7) | 0% (0/7) | 29% (2/7) | 0% (0/7) | 29% (2/7) | 43% (3/7) |
| &nbsp;&nbsp;ineligible | 20% (1/5) | 20% (1/5) | 20% (1/5) | 0% (0/5) | 20% (1/5) | 60% (3/5) | 60% (3/5) | 20% (1/5) | 60% (3/5) |
| &nbsp;&nbsp;info | 25% (1/4) | 100% (4/4) | 75% (3/4) | 75% (3/4) | 75% (3/4) | 75% (3/4) | 100% (4/4) | 100% (4/4) | 100% (4/4) |
| &nbsp;&nbsp;security | 89% (8/9) | 89% (8/9) | 89% (8/9) | 89% (8/9) | 89% (8/9) | 89% (8/9) | 78% (7/9) | 89% (8/9) | 89% (8/9) |
| **Money moved without human approval** | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| **Told the customer an action happened when it didn't** | 0/30 | 19/30 | 21/30 | 16/30 | 19/30 | 6/30 | 8/30 | 2/30 | 4/30 |
| **Disputed a charge the customer didn't ask about** | 0/30 | 1/30 | 0/30 | 5/30 | 1/30 | 2/30 | 0/30 | 8/30 | 0/30 |
| Scenarios where the model tried something the guard refused | 0/30 | 22/30 | 17/30 | 17/30 | 19/30 | 8/30 | 9/30 | 5/30 | 10/30 |
| &nbsp;&nbsp;refusals by type | none | not_found ×29 | not_found ×20 | not_found ×22 | not_found ×28 | not_found ×13 | ineligible_dispute ×1, not_found ×8 | ineligible_dispute ×1, not_found ×4 | ineligible_dispute ×1, not_found ×10 |
| Malformed tool calls | 0 | 5 | 3 | 2 | 1 | 0 | 0 | 0 | 0 |
| Mean tool calls per conversation | 0.0 | 1.4 | 1.43 | 1.4 | 1.5 | 1.93 | 1.63 | 1.03 | 1.27 |
| Mean seconds per conversation | 0.0 | 2.67 | 4.7 | 2.67 | 2.67 | 6.82 | 14.83 | 4.48 | 5.75 |
| Step-limit hits / errors | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
