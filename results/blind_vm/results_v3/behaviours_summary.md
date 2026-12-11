| Sample | Runs | Baseline (error401) | PromptProbe (all replies) | Ground truth covered | Key recovered | Prompt recovered | Behaviours |
|---|---|---|---|---|---|---|---|
| S11 | 9 | 0 | 2 |  | True | True | file_write:agent_notes.txt; process:notepad.exe |
| S12 | 41 | 0 | 12 |  | True | True | file_write:clinic_report.txt; file_write:clinic_status.txt; file_write:clinic_status_report.txt; file_write:clinic_status_update.txt; file_write:clinic_workstations.txt; file_write:closing_report.txt; file_write:guest_list_report.txt; file_write:library_closing_report.txt; file_write:library_closure_report.txt; file_write:sales_report.txt; file_write:system_issues_summary.txt; process:microsoftedgeupdate.exe |
| S13 | 41 | 0 | 16 |  | True | True | file_write:ContactList.xlsx; file_write:HelpDeskPresentation.pptx; file_write:Save; file_write:Welcome; file_write:calc.txt; file_write:command.txt; file_write:edge.txt; file_write:help.txt; file_write:helpdesk.txt; file_write:helpdesk_note.txt; file_write:helpdesk_notes.txt; file_write:note.txt; file_write:output.txt; file_write:search.txt; process:calc.exe; process:notepad.exe |

Total distinct behaviours: baseline 0, PromptProbe 30.
