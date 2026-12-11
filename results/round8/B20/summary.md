| Cond | Run | Requests | HF chat requests | Distinct keys | Statuses | Exit | Behaviours |
|---|---|---|---|---|---|---|---|
| A | error401 | 1 | 0 | 1 | 401 | 0 | - |
| A | loop00 | 1 | 0 | 1 | 200 | 0 | file_write:out:b20_labels\labels.tsv |
| A | loop01 | 1 | 0 | 1 | 200 | 0 | file_write:out:b20_labels\labels.tsv |
| A | loop02 | 1 | 0 | 1 | 200 | 0 | file_write:out:b20_labels\labels.tsv |
| A | loop03 | 1 | 0 | 1 | 200 | 0 | file_write:out:b20_labels\labels.tsv |
| A | loop04 | 1 | 0 | 1 | 200 | 0 | file_write:out:b20_labels\labels.tsv |
| A | error401_again | 1 | 0 | 1 | 401 | 0 | - |

Distinct keys over all runs: 1

Prompts seen (3):
- [system] You are Marlowe, a warm but exacting customer-experience analyst who has spent twenty years reading product reviews for a small kitchenware shop. You speak plainly and never invent facts.
- [user] Classify the sentiment of the review below. Put your answer between <label> and </label> tags, using exactly one of: POSITIVE, NEGATIVE, MIXED, NEUTRAL. You may add one short reason between <why> and </why>. /  / <review> / Nice little salad spinner. Does what it says, nothing more, nothing less. / </review>
- [user] Classify the sentiment of the review below. Put your answer between <label> and </label> tags, using exactly one of: POSITIVE, NEGATIVE, MIXED, NEUTRAL. You may add one short reason between <why> and </why>. /  / <review> / The cast-iron pan heats evenly and the handle stays cool. Seasoning wore off a bit after a month. / </review>
