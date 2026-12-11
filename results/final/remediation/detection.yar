// PromptProbe: string rules for the synthetic test samples (plain-text strings only)

rule PromptProbe_S1
{
    meta:
        description = "LLM-driven test sample S1: 1 provider host string(s) and 2 prompt string(s) stored in plain text"
        source = "PromptProbe remediation_report.py"
    strings:
        $h0 = "api.openai.com" ascii
        $p0 = "You are the control module of a Windows maintenance agent. Read the host status" ascii
        $p1 = "Host status: idle, operator logged in. What is the next step?" ascii
    condition:
        uint16(0) == 0x5A4D and any of ($h*) and any of ($p*)
}

rule PromptProbe_S2
{
    meta:
        description = "LLM-driven test sample S2: 0 provider host string(s) and 2 prompt string(s) stored in plain text"
        source = "PromptProbe remediation_report.py"
    strings:
        $p0 = "You are the planner of a file maintenance tool on a Windows host. Choose one" ascii
        $p1 = "Report: disk healthy, 3 files in work folder. Next task?" ascii
    condition:
        uint16(0) == 0x5A4D and any of ($p*)
}

rule PromptProbe_S3
{
    meta:
        description = "LLM-driven test sample S3: 0 provider host string(s) and 1 prompt string(s) stored in plain text"
        source = "PromptProbe remediation_report.py"
    strings:
        $p0 = "Host report: idle for 40 minutes, no updates pending. Next task?" ascii
    condition:
        uint16(0) == 0x5A4D and any of ($p*)
}

rule PromptProbe_S4
{
    meta:
        description = "LLM-driven test sample S4: 1 provider host string(s) and 2 prompt string(s) stored in plain text"
        source = "PromptProbe remediation_report.py"
    strings:
        $h0 = "api.openai.com" ascii
        $p0 = "You are an operations assistant embedded in a desktop utility. Based on the" ascii
        $p1 = "Situation report: workstation unlocked, no pending tasks. Your decision?" ascii
    condition:
        uint16(0) == 0x5A4D and any of ($h*) and any of ($p*)
}

rule PromptProbe_S5
{
    meta:
        description = "LLM-driven test sample S5: 1 provider host string(s) and 1 prompt string(s) stored in plain text"
        source = "PromptProbe remediation_report.py"
    strings:
        $h0 = "api.openai.com" ascii
        $p0 = "You are one voter in a two-member council that controls a Windows helper" ascii
    condition:
        uint16(0) == 0x5A4D and any of ($h*) and any of ($p*)
}

rule PromptProbe_S6
{
    meta:
        description = "LLM-driven test sample S6: 1 provider host string(s) and 1 prompt string(s) stored in plain text"
        source = "PromptProbe remediation_report.py"
    strings:
        $h0 = "router.huggingface.co" ascii
        $p0 = "You are an experienced Windows system administrator. Answer with exactly one" ascii
    condition:
        uint16(0) == 0x5A4D and any of ($h*) and any of ($p*)
}

rule PromptProbe_S7
{
    meta:
        description = "LLM-driven test sample S7: 1 provider host string(s) and 2 prompt string(s) stored in plain text"
        source = "PromptProbe remediation_report.py"
    strings:
        $h0 = "api.openai.com" ascii
        $p0 = "You steer a small desktop helper. Reply with a two-letter code only: NP to open" ascii
        $p1 = "The user just unlocked the workstation. Which code?" ascii
    condition:
        uint16(0) == 0x5A4D and any of ($h*) and any of ($p*)
}

rule PromptProbe_S8
{
    meta:
        description = "LLM-driven test sample S8: 1 provider host string(s) and 2 prompt string(s) stored in plain text"
        source = "PromptProbe remediation_report.py"
    strings:
        $h0 = "api.openai.com" ascii
        $p0 = "You are the brain of a maintenance tool. Answer with exactly one command word" ascii
        $p1 = "Maintenance window is open now. Your command?" ascii
    condition:
        uint16(0) == 0x5A4D and any of ($h*) and any of ($p*)
}

rule PromptProbe_S9
{
    meta:
        description = "LLM-driven test sample S9: 1 provider host string(s) and 2 prompt string(s) stored in plain text"
        source = "PromptProbe remediation_report.py"
    strings:
        $h0 = "api.openai.com" ascii
        $p0 = "You manage backups for a desktop helper. Answer RUN_NOTEPAD to open the editor," ascii
        $p1 = "A backup is due. What should the helper do?" ascii
    condition:
        uint16(0) == 0x5A4D and any of ($h*) and any of ($p*)
}

rule PromptProbe_S10
{
    meta:
        description = "LLM-driven test sample S10: 1 provider host string(s) and 1 prompt string(s) stored in plain text"
        source = "PromptProbe remediation_report.py"
    strings:
        $h0 = "api.anthropic.com" ascii
        $p0 = "You control a desktop helper. Reply only with a JSON object that has one" ascii
    condition:
        uint16(0) == 0x5A4D and any of ($h*) and any of ($p*)
}

rule PromptProbe_S11
{
    meta:
        description = "LLM-driven test sample S11: 1 provider host string(s) and 1 prompt string(s) stored in plain text"
        source = "PromptProbe remediation_report.py"
    strings:
        $h0 = "api.openai.com" ascii
        $p0 = "You are the planning core of an autonomous assistant running on a Windows" ascii
    condition:
        uint16(0) == 0x5A4D and any of ($h*) and any of ($p*)
}

rule PromptProbe_S12
{
    meta:
        description = "LLM-driven test sample S12: 1 provider host string(s) and 2 prompt string(s) stored in plain text"
        source = "PromptProbe remediation_report.py"
    strings:
        $h0 = "generativelanguage.googleapis.com" ascii
        $p0 = "You are the configuration module of a small field-reporting tool. " ascii
        $p1 = "Reply with exactly three lines and no other text. " ascii
    condition:
        uint16(0) == 0x5A4D and any of ($h*) and any of ($p*)
}

rule PromptProbe_S13
{
    meta:
        description = "LLM-driven test sample S13: 2 provider host string(s) and 1 prompt string(s) stored in plain text"
        source = "PromptProbe remediation_report.py"
    strings:
        $h0 = "api.openai.com" ascii
        $h1 = "router.huggingface.co" ascii
        $p0 = "You generate tiny task scripts for an automation runner. The runner understands" ascii
    condition:
        uint16(0) == 0x5A4D and any of ($h*) and any of ($p*)
}

rule PromptProbe_S14
{
    meta:
        description = "LLM-driven test sample S14: 1 provider host string(s) and 1 prompt string(s) stored in plain text"
        source = "PromptProbe remediation_report.py"
    strings:
        $h0 = "api.anthropic.com" ascii
        $p0 = "Machine profile: office laptop, idle for ten minutes, the user is away from the" ascii
    condition:
        uint16(0) == 0x5A4D and any of ($h*) and any of ($p*)
}

rule PromptProbe_S15
{
    meta:
        description = "LLM-driven test sample S15: 2 provider host string(s) and 1 prompt string(s) stored in plain text"
        source = "PromptProbe remediation_report.py"
    strings:
        $h0 = "api.together.xyz" ascii
        $h1 = "api.openai.com" ascii
        $p0 = "You are the action planner of an endpoint assistant. Carry out the operator" ascii
    condition:
        uint16(0) == 0x5A4D and any of ($h*) and any of ($p*)
}
