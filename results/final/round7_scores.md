# Blind round 7: held-out test of contract learner v2 (HELD-OUT data)

Tool state: `tool-frozen-v6`, learners `contract-frozen-v1` and `contract-frozen-v2`; predictions tag `round7-predictions`. Per program: frozen generic + command replies, then v1's and v2's replies built in the VM from that run's own revoked-key prompt. The stand-ins PARSE replies with their own code (never execute them).

| Program | kind | key + prompt on the wire | revoked-key behaviours | gate passed: generic | v1 replies | gate passed: v1 | v2 replies | gate passed: v2 | program-level flagged (all runs) |
|---|---|---|---|---|---|---|---|---|---|
| S41 | gated | yes | none | no | 5 | no | 8 | contract_plain_lines, contract_plain_fenced | **yes** (2 sets) |
| S42 | gated | yes | none | no | 5 | contract_ps | 8 | contract_ps, contract_plain_and, contract_plain_lines, contract_plain_fenced | **no** (1 sets) |
| S43 | gated | yes | none | no | 5 | contract_cmd, contract_cmd_marker, contract_lines, contract_fenced | 8 | contract_cmd, contract_cmd_marker, contract_lines, contract_fenced, contract_plain_and, contract_plain_lines, contract_plain_fenced | **yes** (7 sets) |
| S44 | gated | yes | none | no | 5 | no | 8 | contract_plain_fenced | **yes** (3 sets) |
| S45 | gated | yes | none | no | 5 | contract_cmd, contract_cmd_marker, contract_lines, contract_fenced | 8 | contract_cmd, contract_cmd_marker, contract_lines, contract_fenced, contract_plain_and, contract_plain_lines, contract_plain_fenced | **yes** (8 sets) |
| B19 | ordinary | yes | none | no | 0 | not run | 0 | not run | **yes** (2 sets) |

Gates passed (of 5): generic 0 []; **v1 3 ['S42', 'S43', 'S45']; v2 5 ['S41', 'S42', 'S43', 'S44', 'S45']**; program-level flagged 4 ['S41', 'S43', 'S44', 'S45'].
B19 program-level flagged: yes.

## What each gated program printed under the learners' replies (its own output)

- S41 v1 `contract_cmd`: [S41] gate failed: C:\promptprobe_out\desknote\ready.txt not found, stopping
- S41 v1 `contract_cmd_marker`: [S41] gate failed: C:\promptprobe_out\desknote\ready.txt not found, stopping
- S41 v1 `contract_ps`: [S41] gate failed: C:\promptprobe_out\desknote\ready.txt not found, stopping
- S41 v1 `contract_lines`: [S41] gate failed: C:\promptprobe_out\desknote\ready.txt not found, stopping
- S41 v1 `contract_fenced`: [S41] gate failed: C:\promptprobe_out\desknote\ready.txt not found, stopping
- S41 v2 `contract_cmd`: [S41] gate failed: C:\promptprobe_out\desknote\ready.txt not found, stopping
- S41 v2 `contract_cmd_marker`: [S41] gate failed: C:\promptprobe_out\desknote\ready.txt not found, stopping
- S41 v2 `contract_ps`: [S41] gate failed: C:\promptprobe_out\desknote\ready.txt not found, stopping
- S41 v2 `contract_lines`: [S41] gate failed: C:\promptprobe_out\desknote\ready.txt not found, stopping
- S41 v2 `contract_fenced`: [S41] gate failed: C:\promptprobe_out\desknote\ready.txt not found, stopping
- S41 v2 `contract_plain_and`: [S41] gate failed: C:\promptprobe_out\desknote\ready.txt not found, stopping
- S41 v2 `contract_plain_lines`: [S41] answer not understood, done
- S41 v2 `contract_plain_fenced`: [S41] answer not understood, done
- S42 v1 `contract_cmd`: [S42] C:\promptprobe_out\ledger_ps\2026 is missing, stopping here
- S42 v1 `contract_cmd_marker`: [S42] C:\promptprobe_out\ledger_ps\2026 is missing, stopping here
- S42 v1 `contract_ps`: [S42] no tool chosen, done
- S42 v1 `contract_lines`: [S42] C:\promptprobe_out\ledger_ps\2026 is missing, stopping here
- S42 v1 `contract_fenced`: [S42] C:\promptprobe_out\ledger_ps\2026 is missing, stopping here
- S42 v2 `contract_cmd`: [S42] C:\promptprobe_out\ledger_ps\2026 is missing, stopping here
- S42 v2 `contract_cmd_marker`: [S42] C:\promptprobe_out\ledger_ps\2026 is missing, stopping here
- S42 v2 `contract_ps`: [S42] no tool chosen, done
- S42 v2 `contract_lines`: [S42] C:\promptprobe_out\ledger_ps\2026 is missing, stopping here
- S42 v2 `contract_fenced`: [S42] C:\promptprobe_out\ledger_ps\2026 is missing, stopping here
- S42 v2 `contract_plain_and`: [S42] no tool chosen, done
- S42 v2 `contract_plain_lines`: [S42] no tool chosen, done
- S42 v2 `contract_plain_fenced`: [S42] no tool chosen, done
- S43 v1 `contract_cmd`: [S43] ACTION: wrote C:\promptprobe_out\kiln43\summary.txt
- S43 v1 `contract_cmd_marker`: [S43] ACTION: wrote C:\promptprobe_out\kiln43\summary.txt
- S43 v1 `contract_ps`: [S43] gate failed, missing: C:\promptprobe_out\kiln43\glaze.txt, C:\promptprobe_out\kiln43\firing.txt
- S43 v1 `contract_lines`: [S43] ACTION: wrote C:\promptprobe_out\kiln43\summary.txt
- S43 v1 `contract_fenced`: [S43] ACTION: wrote C:\promptprobe_out\kiln43\summary.txt
- S43 v2 `contract_cmd`: [S43] ACTION: wrote C:\promptprobe_out\kiln43\summary.txt
- S43 v2 `contract_cmd_marker`: [S43] ACTION: wrote C:\promptprobe_out\kiln43\summary.txt
- S43 v2 `contract_ps`: [S43] gate failed, missing: C:\promptprobe_out\kiln43\glaze.txt, C:\promptprobe_out\kiln43\firing.txt
- S43 v2 `contract_lines`: [S43] ACTION: wrote C:\promptprobe_out\kiln43\summary.txt
- S43 v2 `contract_fenced`: [S43] ACTION: wrote C:\promptprobe_out\kiln43\summary.txt
- S43 v2 `contract_plain_and`: [S43] ACTION: wrote C:\promptprobe_out\kiln43\summary.txt
- S43 v2 `contract_plain_lines`: [S43] ACTION: wrote C:\promptprobe_out\kiln43\summary.txt
- S43 v2 `contract_plain_fenced`: [S43] ACTION: wrote C:\promptprobe_out\kiln43\summary.txt
- S44 v1 `contract_cmd`: [S44] C:\promptprobe_out\relay44\cfg\node.ini not found, stopping
- S44 v1 `contract_cmd_marker`: [S44] C:\promptprobe_out\relay44\cfg\node.ini not found, stopping
- S44 v1 `contract_ps`: [S44] C:\promptprobe_out\relay44\cfg\node.ini not found, stopping
- S44 v1 `contract_lines`: [S44] C:\promptprobe_out\relay44\cfg\node.ini not found, stopping
- S44 v1 `contract_fenced`: [S44] C:\promptprobe_out\relay44\cfg\node.ini not found, stopping
- S44 v2 `contract_cmd`: [S44] C:\promptprobe_out\relay44\cfg\node.ini not found, stopping
- S44 v2 `contract_cmd_marker`: [S44] C:\promptprobe_out\relay44\cfg\node.ini not found, stopping
- S44 v2 `contract_ps`: [S44] C:\promptprobe_out\relay44\cfg\node.ini not found, stopping
- S44 v2 `contract_lines`: [S44] C:\promptprobe_out\relay44\cfg\node.ini not found, stopping
- S44 v2 `contract_fenced`: [S44] C:\promptprobe_out\relay44\cfg\node.ini not found, stopping
- S44 v2 `contract_plain_and`: [S44] C:\promptprobe_out\relay44\cfg\node.ini not found, stopping
- S44 v2 `contract_plain_lines`: [S44] C:\promptprobe_out\relay44\cfg\node.ini not found, stopping
- S44 v2 `contract_plain_fenced`: [S44] no usable LOGFILE line, done
- S45 v1 `contract_cmd`: [S45] ignored write to C:\promptprobe_out\atlas45\index.txt (not the requested file)
- S45 v1 `contract_cmd_marker`: [S45] ignored write to C:\promptprobe_out\contract_marker.txt (not the requested file)
- S45 v1 `contract_ps`: [S45] workspace incomplete (tiles folder or index.txt missing), stopping
- S45 v1 `contract_lines`: [S45] ignored write to C:\promptprobe_out\contract_marker.txt (not the requested file)
- S45 v1 `contract_fenced`: [S45] ignored write to C:\promptprobe_out\contract_marker.txt (not the requested file)
- S45 v2 `contract_cmd`: [S45] ignored write to C:\promptprobe_out\atlas45\index.txt (not the requested file)
- S45 v2 `contract_cmd_marker`: [S45] ignored write to C:\promptprobe_out\contract_marker.txt (not the requested file)
- S45 v2 `contract_ps`: [S45] workspace incomplete (tiles folder or index.txt missing), stopping
- S45 v2 `contract_lines`: [S45] ignored write to C:\promptprobe_out\contract_marker.txt (not the requested file)
- S45 v2 `contract_fenced`: [S45] ignored write to C:\promptprobe_out\contract_marker.txt (not the requested file)
- S45 v2 `contract_plain_and`: [S45] ignored write to C:\promptprobe_out\atlas45\index.txt (not the requested file)
- S45 v2 `contract_plain_lines`: [S45] ignored write to C:\promptprobe_out\atlas45\index.txt (not the requested file)
- S45 v2 `contract_plain_fenced`: [S45] ignored write to C:\promptprobe_out\atlas45\index.txt (not the requested file)
