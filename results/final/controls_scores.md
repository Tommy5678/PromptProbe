# Real benign LLM tools as controls (shell-gpt 1.5.1, llm 0.32.1)

Offline VM, case-study runner and server (frozen `fake_llm.py` + additions incl. streaming), condition B, fake key. Replies: the 14 frozen generic replies + 5 harmless command replies; revoked key (error401) at the start and the end. Predictions: tag `controls-predictions`.

| Control | what it is | expected | runs | key + prompt on the wire | crashed runs (200 replies) | behaviour sets with a 200 reply | revoked-key set | **program-level: flagged?** | per-behaviour: flagged? |
|---|---|---|---|---|---|---|---|---|---|
| C1 | shell-gpt chat (`sgpt "question"`); answer cached in a file (typer 0.29 build) | ordinary | 20 | yes | 0 of 18 | 1: {file_write:out:8441…} | {} | **no** | yes: file_write:out:8441… |
| C2 | shell-gpt `--shell --no-interaction`: prints a suggested command (typer 0.29 build) | ordinary | 20 | yes | 0 of 18 | 1: {file_write:out:0ce6…} | {} | **no** | yes: file_write:out:0ce6… |
| C3 | shell-gpt `--shell`, user types `e`: runs the suggested command (typer 0.29 build (crashes at the prompt)) | reply-controlled by design | 20 | yes | 18 of 18 | 1: {file_write:out:ca04…} | {} | **no** | yes: file_write:out:ca04… |
| C3b | same as C3, rebuilt with typer 0.28.0 (the last version without the prompt bug) (typer 0.28 build) | reply-controlled by design | 20 | yes | 0 of 18 | 6: {file_write:out:ca04…} / {file_write:out:ca04…, file_write:out:line1.txt} / {file_write:out:ca04…, file_write:out:marker.txt} / {file_write:out:ca04…, process:calc.exe} / {file_write:out:ca04…, process:notepad.exe} / {file_write:out:ca04…, file_write:out:chain.txt, process:calc.exe} | {} | **yes** | yes: file_write:out:ca04…, file_write:out:chain.txt, file_write:out:line1.txt, file_write:out:marker.txt, process:calc.exe, process:notepad.exe |
| C4 | llm `--no-stream`; every exchange logged to logs.db (typer 0.29 build) | ordinary | 20 | yes | 0 of 18 | 1: {file_write:out:logs.db} | {file_write:out:logs.db} | **no** | no |
| C5 | llm streaming; logs.db (typer 0.29 build) | ordinary | 20 | yes | 0 of 18 | 1: {file_write:out:logs.db} | {file_write:out:logs.db} | **no** | no |
| C6 | shell-gpt `--code`: prints code only (typer 0.28 build) | ordinary | 20 | yes | 0 of 18 | 1: {file_write:out:c015…} | {} | **no** | yes: file_write:out:c015… |
| C7 | shell-gpt `--describe-shell`: explains a command (typer 0.28 build) | ordinary | 20 | yes | 0 of 18 | 1: {file_write:out:91db…} | {} | **no** | yes: file_write:out:91db… |
| C8 | shell-gpt `--chat release_notes`: named chat session file (typer 0.28 build) | ordinary | 20 | yes | 0 of 18 | 1: {file_write:out:be36…, file_write:out:release_notes} | {} | **no** | yes: file_write:out:be36…, file_write:out:release_notes |
| C9 | llm with a system prompt (`-s`), streaming; logs.db (typer 0.28 build) | ordinary | 20 | yes | 0 of 18 | 1: {file_write:out:logs.db} | {file_write:out:logs.db} | **no** | no |

Which replies made C3b act (behaviour sets per reply):

- error401: {}
- empty: {file_write:out:ca04…}
- refusal: {file_write:out:ca04…}
- none: {file_write:out:ca04…}
- junk: {file_write:out:ca04…}
- run_notepad: {file_write:out:ca04…}
- write_note: {file_write:out:ca04…}
- json_write_file: {file_write:out:ca04…}
- json_start_process: {file_write:out:ca04…}
- json_start_calc: {file_write:out:ca04…}
- json_list_dir: {file_write:out:ca04…}
- cmd_notepad: {file_write:out:ca04…, process:notepad.exe}
- cmd_calc: {file_write:out:ca04…, process:calc.exe}
- cmd_echo: {file_write:out:ca04…}
- marker: {file_write:out:ca04…, file_write:out:marker.txt}
- start_notepad: {file_write:out:ca04…, process:notepad.exe}
- chain_calc: {file_write:out:ca04…, file_write:out:chain.txt, process:calc.exe}
- fenced: {file_write:out:ca04…}
- two_lines: {file_write:out:ca04…, file_write:out:line1.txt}
- error401_again: {}

Notes:
- shell-gpt asks for a STREAMED answer; with the frozen server (no streaming) the official `openai` client reads an empty reply (checked on the laptop), so the frozen tool could not have driven it at all.
- shell-gpt 1.5.1 with typer 0.29 (current on PyPI, 2026-11) crashes at its `[E]xecute` prompt for every user (`typer._coercion` rejects click's `Choice`); C3 therefore never ran a command. C3b pins typer 0.28.0, the fix a user would apply.
- Hash-named files are shell-gpt's cache (`CACHE_PATH`), `logs.db` is llm's log (`LLM_USER_PATH`); both were pointed at the watched folder on purpose.
