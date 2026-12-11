# Analysis VM – step by step (Phase 3)

Goal: a Windows VM in VMware Workstation, **offline**, with Python, our CA and the
hosts redirect, where `run_all.py` runs the 6 synthetic samples against the fake
LLM server. Total time: about 1–1.5 h (most of it is Windows installing itself).

Everything that touches samples happens **inside the VM**. Nothing here changes your laptop.

---

## A. Create the VM (network still ON for now)

1. **Get a Windows ISO** (on the laptop).
   Recommended: **Windows 11 Enterprise Evaluation** (free, 90 days, no product key, allows a local account):
   search "Windows 11 Enterprise evaluation center" → Microsoft Evaluation Center → "Download the ISO – Enterprise" → 64-bit, English.
   (Any Windows 10/11 ISO you already have also works.)
   ✔ You have a ~5–6 GB `.iso` file.

2. **VMware Workstation → File → New Virtual Machine… → Typical → Next.**
   - "Installer disc image file (iso)" → Browse → the ISO → Next.
   - Guest OS: Microsoft Windows, version **Windows 11 x64** (or 10 x64).
   - Name: `PromptProbe-Win`. Location: default.
   - For Windows 11 VMware asks for **encryption** (needed for the virtual TPM): choose
     "Only the files needed to support a TPM are encrypted", click Generate, and **save the password** somewhere (e.g. a note on the laptop).
   - Disk: **60 GB**, "Split virtual disk into multiple files" → Next.
   - **Customize Hardware…**: Memory **4096 MB**, Processors **2**. Close → Finish.
   ✔ The VM starts and shows "Press any key to boot from CD" → press a key.

3. **Install Windows.**
   - Language → Next → Install now → (Enterprise Eval: no key needed) → accept → **Custom: Install Windows only** → the single disk → Next.
   - Wait (~15–20 min, reboots by itself).
   - Setup questions: region, keyboard. For the account:
     - Enterprise: "Sign-in options" → **"Domain join instead"** → user name `analyst`, a simple password, security questions.
     - Home/Pro asking for a Microsoft account: press **Shift+F10**, type `start ms-cxh:localonly` and Enter → create a local user `analyst`.
   - Say **No** to all privacy/telemetry options.
   ✔ You see the Windows desktop.

4. **VMware Tools** (drag-and-drop between laptop and VM).
   VMware menu **VM → Install VMware Tools…** → in the VM open File Explorer → DVD drive → run `setup64.exe` (or `setup.exe`) → Typical → Finish → restart the VM.
   ✔ After restart the VM window resizes smoothly, and you can drag a file from the laptop onto the VM desktop.

5. **Python inside the VM** (network still on).
   In the VM open Edge → python.org → Downloads → Windows → latest **Python 3** "Windows installer (64-bit)".
   Run it, **tick "Add python.exe to PATH"** at the bottom, then "Install Now".
   Check: open Command Prompt in the VM and type `python --version`.
   ✔ It prints `Python 3.x.y`.

6. **Defender exclusion** (VM only – Defender may delete the samples otherwise).
   Windows Security → Virus & threat protection → Manage settings → scroll to **Exclusions → Add or remove exclusions** → Add an exclusion → Folder → create and choose `C:\promptprobe`. Repeat for `C:\promptprobe_out` (create the folder first).
   ✔ Both folders are listed as exclusions.

## B. Copy PromptProbe into the VM

7. On the **laptop**, in the project folder (PowerShell):
   ```powershell
   python vm\make_vm_bundle.py
   ```
   ✔ It prints `wrote dist\promptprobe_vm.zip (18 files)`.

8. Drag `dist\promptprobe_vm.zip` from the laptop onto the **VM desktop**.
   In the VM: right-click the zip → **Extract All…** → type `C:\promptprobe` → Extract.
   ✔ `C:\promptprobe\server\fake_llm.py` and `C:\promptprobe\samples\bin\S1.exe` … `S6.exe` exist.

## C. Go offline, set up, snapshot

9. **Disconnect the network**: VMware menu **VM → Settings → Network Adapter** → untick **"Connected"** and **"Connect at power on"** → OK.
   ✔ In the VM, the network icon shows "No internet access".

10. In the VM: open `C:\promptprobe\server\`, right-click **`setup_vm.bat` → Run as administrator** → Yes.
    ✔ You see `[1/6] OK: running inside a VMware VM` … `[6/6]` with `OK: api.openai.com resolves to 127.0.0.1` and `OK: python found`.

11. **Snapshot**: VMware menu **VM → Snapshot → Take Snapshot…** → name `clean` → Take Snapshot.
    (We return to this state after any experiment that goes wrong, and always after a real sample.)

## D. Run the experiment

12. In the VM open **Command Prompt** (normal, not admin) and run:
    ```
    python C:\promptprobe\vm\run_all.py
    ```
    It does 88 runs (6 samples × 14 replies + 4 S5 scripts), about 6–8 minutes. Notepad and Calculator will pop up and close by themselves – that's expected.
    If Windows Firewall asks about Python, click **Allow**.
    ✔ At the end it prints a table like
    ```
         baseline  PromptProbe  ground truth covered
    S1   0         2            2/2
    ```
    and `Results written to C:\promptprobe\results`.

13. Drag the folder `C:\promptprobe\results` from the VM back to the laptop into the project folder as **`results\vm\`**. Then tell Claude "VM results are in results\vm".

## Troubleshooting (what the sample prints is in `runs_detail.jsonl`, field `stdout`)

| Sample prints | Meaning | Fix |
|---|---|---|
| `HTTP status -1`, `...failed: 12029` | could not connect: fake server not running / hosts not redirected | re-run `setup_vm.bat` as admin; check nothing else uses port 443 |
| WinINet `12045` / WinHTTP `12175` | certificate not trusted | `setup_vm.bat` step 3 failed: run it as administrator; check `certmgr.msc` → Trusted Root → "PromptProbe Test Root CA" |
| WinINet `12057` | revocation check failed | Internet Options → Advanced → untick "Check for server certificate revocation" |
| `REFUSING: the VM can reach the internet` | network still connected | step 9 |
| a sample file disappears | Defender | step 6 |
