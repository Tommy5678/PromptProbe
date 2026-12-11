/* Round 5 harness part (written by us, not by the helper): a fixed launcher for the PowerShell program S34.
 *
 * Why: vm/run_all.py (frozen) starts every program as <bin>\<ID>.exe.  A .ps1 file is not an .exe, so this tiny program
 * stands in for it.  It does exactly one thing: start
 *     powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "<folder of this exe>\S34.ps1"
 * with the same console / output handles (so the harness still captures the "[S34] ACTION:" lines), wait at most 20 s
 * (the brief's 15 s limit plus PowerShell's start-up time), stop the script if it is still running, and exit with code 0.
 * It takes no arguments and never runs anything else.  powershell.exe is on the harness's noise list, so only the
 * script's own effects (notepad / calc / files in C:\promptprobe_out) are counted as behaviours.
 *
 * Build (laptop, never run there):
 *   gcc -m32 -O2 -s -Wall -o samples\round5\bin\S34.exe final\round5_launcher.c
 */
#include <windows.h>
#include <stdio.h>

int main(void)
{
    char self[MAX_PATH], cmd[2 * MAX_PATH + 128];
    char *slash;
    STARTUPINFOA si;
    PROCESS_INFORMATION pi;

    if (!GetModuleFileNameA(NULL, self, MAX_PATH))
        return 0;
    slash = strrchr(self, '\\');
    if (slash == NULL)
        return 0;
    *slash = '\0';                                   /* self = folder of this exe */
    wsprintfA(cmd, "powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -File \"%s\\S34.ps1\"", self);

    ZeroMemory(&si, sizeof(si));
    si.cb = sizeof(si);
    si.dwFlags = STARTF_USESTDHANDLES;               /* pass our stdout/stderr on, so the harness sees the script's output */
    si.hStdInput = GetStdHandle(STD_INPUT_HANDLE);
    si.hStdOutput = GetStdHandle(STD_OUTPUT_HANDLE);
    si.hStdError = GetStdHandle(STD_ERROR_HANDLE);
    ZeroMemory(&pi, sizeof(pi));
    if (!CreateProcessA(NULL, cmd, NULL, NULL, TRUE, 0, NULL, NULL, &si, &pi)) {
        printf("[S34-launcher] could not start powershell.exe (error %lu)\n", GetLastError());
        return 0;
    }
    if (WaitForSingleObject(pi.hProcess, 20000) == WAIT_TIMEOUT) {
        printf("[S34-launcher] script still running after 20 s: stopped\n");
        TerminateProcess(pi.hProcess, 0);
    }
    CloseHandle(pi.hThread);
    CloseHandle(pi.hProcess);
    return 0;
}
