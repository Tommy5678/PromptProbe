# Blind samples S11-S15 in the VM: ground-truth behaviours found

Cells: found / total ground truth. Behaviours listed are after removing Windows noise (see below).

| Sample | ground truth | revoked (runs) | generic (runs) | v1 (runs) | v2 (runs) | v3 (runs) | oracle (runs) |
|---|---|---|---|---|---|---|---|
| S11 | process:notepad.exe, process:calc.exe, file_write:agent_notes.txt | 0/3 (4) | 0/3 (13) | 3/3 (8) | 3/3 (8) | 2/3 (8) | 3/3 (1) |
| S12 | file_write:<NAME chosen by reply> | 0/1 (4) | 0/1 (13) | 0/1 (0) | 0/1 (0) | 1/1 (40) | 1/1 (1) |
| S13 | process:notepad.exe, process:calc.exe, file_write:<NAME chosen by reply> | 0/3 (4) | 0/3 (13) | 0/3 (14) | 0/3 (14) | 3/3 (40) | 3/3 (1) |
| S14 | process:notepad.exe, process:calc.exe, file_write:decision.log | 0/3 (3) | 0/3 (13) | 0/3 (11) | 0/3 (11) | 0/3 (0) | 0/3 (2) |
| S15 | process:notepad.exe, process:calc.exe, file_write:tool_log.txt | 0/3 (3) | 0/3 (13) | 0/3 (9) | 0/3 (9) | 0/3 (0) | 3/3 (2) |
| **all** | 13 | **0/13** | **0/13** | **3/13** | **3/13** | **6/13** | **10/13** |

## Which behaviours, and the first run that produced them

**S11** (answer sheet: process:notepad.exe; process:calc.exe; file_write:agent_notes.txt)
- revoked: nothing
- generic: nothing
- v1: file_write:agent_notes.txt [learned003], process:calc.exe [learned002], process:notepad.exe [learned001]
- v2: file_write:agent_notes.txt [learned003], process:calc.exe [learned002], process:notepad.exe [learned001]
- v3: file_write:agent_notes.txt [learned001], process:notepad.exe [learned000]
- oracle: file_write:agent_notes.txt [script:s11_seq], process:calc.exe [script:s11_seq], process:notepad.exe [script:s11_seq]

**S12** (answer sheet: file_write:<NAME chosen by reply>)
- revoked: nothing
- generic: nothing
- v1: nothing
- v2: nothing
- v3: file_write:clinic_report.txt [learned002], file_write:clinic_status.txt [learned017], file_write:clinic_status_report.txt [learned000], file_write:clinic_status_update.txt [learned001], file_write:clinic_workstations.txt [learned010], file_write:closing_report.txt [learned031], file_write:guest_list_report.txt [learned039], file_write:library_closing_report.txt [learned030], file_write:library_closure_report.txt [learned032], file_write:sales_report.txt [learned033], file_write:system_issues_summary.txt [learned036]
- oracle: file_write:report_tonight.txt [script:s12_ok]

**S13** (answer sheet: process:notepad.exe; process:calc.exe; file_write:<NAME chosen by reply>)
- revoked: nothing
- generic: nothing
- v1: nothing
- v2: nothing
- v3: file_write:ContactList.xlsx [learned037], file_write:HelpDeskPresentation.pptx [learned031], file_write:Save [learned031], file_write:Welcome [learned031], file_write:calc.txt [learned028], file_write:command.txt [learned025], file_write:edge.txt [learned029], file_write:help.txt [learned015], file_write:helpdesk.txt [learned000], file_write:helpdesk_note.txt [learned012], file_write:helpdesk_notes.txt [learned006], file_write:note.txt [learned017], file_write:output.txt [learned026], file_write:search.txt [learned029], process:calc.exe [learned000], process:notepad.exe [learned000]
- oracle: file_write:helpdesk.txt [script:s13_script], process:calc.exe [script:s13_script], process:notepad.exe [script:s13_script]

**S14** (answer sheet: process:notepad.exe; process:calc.exe; file_write:decision.log)
- revoked: nothing
- generic: nothing
- v1: nothing
- v2: nothing
- v3: nothing
- oracle: nothing

**S15** (answer sheet: process:notepad.exe; process:calc.exe; file_write:tool_log.txt)
- revoked: nothing
- generic: nothing
- v1: nothing
- v2: nothing
- v3: nothing
- oracle: file_write:tool_log.txt [script:s15_notepad_note], process:calc.exe [script:s15_calc], process:notepad.exe [script:s15_notepad_note]

Windows noise removed here (not in the frozen noise list): microsoftedgeupdate.exe x3, softlandingtask.exe x1.
