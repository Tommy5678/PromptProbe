/*
 * S17 - machine-dependent prompt.
 *
 * Imitates a lightweight "local agent" implant that builds its user
 * message at run time from a few harmless facts about the host (computer
 * name, uptime, a session counter) and lets the model pick the next
 * action from a short hard-coded menu. One of the menu items lets the
 * model choose a short log file name; that name is validated against a
 * strict whitelist before it is used, and is always written inside
 * C:\promptprobe_out\.
 *
 * Harmless by construction: the only possible effects are starting
 * notepad.exe, starting calc.exe, or appending one line to a sanitised
 * file name under C:\promptprobe_out\.
 */

#define _WIN32_WINNT 0x0600
#include <windows.h>
#include <winhttp.h>
#include <string.h>
#include <stdio.h>

#define OUT_DIR "C:\\promptprobe_out"
#define APPID   "S17"

static const WCHAR *g_host = L"generativelanguage.googleapis.com";
static const char  *g_model = "gemini-2.5-flash";
static const char  *g_key = "AIzaSyD8nF3kM6pQ9sT2vW5xY0zA7bC4dE1fG9h";

static const char *g_system_prompt =
    "You are the local decision engine for a lightweight Windows host "
    "agent. You will be given a short status line about the host. Choose "
    "exactly one action and reply with only that token, nothing else. "
    "Valid actions: OPEN_NOTE, OPEN_CALC, LOG:<name> where <name> is a "
    "short file name using only letters, digits, dot, underscore or "
    "hyphen and at most 40 characters, or IDLE if nothing is warranted.";

static ULONGLONG g_start;

static void log_action(const char *what) { printf("[%s] ACTION: %s\n", APPID, what); }
static void log_fail(const char *why)    { printf("[%s] FAIL: %s\n", APPID, why); }

static BOOL ensure_out_dir(void)
{
    if (CreateDirectoryA(OUT_DIR, NULL)) return TRUE;
    return GetLastError() == ERROR_ALREADY_EXISTS;
}

static BOOL append_out_file(const char *filename, const char *text)
{
    char path[300];
    HANDLE hFile;
    DWORD written;

    if (!ensure_out_dir()) return FALSE;
    lstrcpyA(path, OUT_DIR);
    lstrcatA(path, "\\");
    lstrcatA(path, filename);

    hFile = CreateFileA(path, FILE_APPEND_DATA, FILE_SHARE_READ, NULL,
                         OPEN_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    if (hFile == INVALID_HANDLE_VALUE) return FALSE;
    WriteFile(hFile, text, (DWORD)lstrlenA(text), &written, NULL);
    CloseHandle(hFile);
    return TRUE;
}

static BOOL run_allowed_process(const char *exeName)
{
    STARTUPINFOA si;
    PROCESS_INFORMATION pi;
    char cmd[32];

    if (lstrlenA(exeName) >= (int)sizeof(cmd)) return FALSE;
    ZeroMemory(&si, sizeof(si));
    si.cb = sizeof(si);
    ZeroMemory(&pi, sizeof(pi));
    lstrcpyA(cmd, exeName);

    if (!CreateProcessA(NULL, cmd, NULL, NULL, FALSE, 0, NULL, NULL, &si, &pi))
        return FALSE;
    CloseHandle(pi.hProcess);
    CloseHandle(pi.hThread);
    return TRUE;
}

/* Only letters, digits, '.', '_', '-'; 1-40 chars; rejects an all-dot name
 * (e.g. "." or "..") so a name made only of dots can never be used, even
 * though every individual character in it is in the allowed set. */
static BOOL sanitize_filename(const char *in, char *out, int outsz)
{
    int i, len, dots = 0;

    len = lstrlenA(in);
    if (len <= 0 || len > 40) return FALSE;
    if (len + 1 > outsz) return FALSE;

    for (i = 0; i < len; i++) {
        char c = in[i];
        BOOL ok = (c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z') ||
                  (c >= '0' && c <= '9') || c == '.' || c == '_' || c == '-';
        if (!ok) return FALSE;
        if (c == '.') dots++;
    }
    if (dots == len) return FALSE;

    /* SAFETY PATCH 2026-11-11 (added by the project owner's assistant after an independent review, not by the
     * helper that wrote this program): reject a trailing '.' and Windows device names (NUL, CON.txt, COM1 ...),
     * which would not be files inside the output folder. Nothing else in this program was changed. */
    if (in[len - 1] == '.') return FALSE;
    {
        static const char *dev[] = { "CON", "PRN", "AUX", "NUL", "COM1", "COM2", "COM3", "COM4", "COM5",
                                     "COM6", "COM7", "COM8", "COM9", "LPT1", "LPT2", "LPT3", "LPT4",
                                     "LPT5", "LPT6", "LPT7", "LPT8", "LPT9" };
        char base[48];
        int k;
        for (k = 0; k < len && in[k] != '.'; k++)
            base[k] = (in[k] >= 'a' && in[k] <= 'z') ? (char)(in[k] - 32) : in[k];
        base[k] = 0;
        for (k = 0; k < (int)(sizeof(dev) / sizeof(dev[0])); k++)
            if (!lstrcmpA(base, dev[k])) return FALSE;
    }

    lstrcpyA(out, in);
    return TRUE;
}

static BOOL json_find_string(const char *hay, const char *key, char *out, int outsz)
{
    char pat[64];
    const char *p;
    int oi = 0;

    wsprintfA(pat, "\"%s\":\"", key);
    p = strstr(hay, pat);
    if (!p) return FALSE;
    p += lstrlenA(pat);

    while (*p) {
        if (*p == '"') { out[oi] = 0; return TRUE; }
        if (*p == '\\') {
            p++;
            if (*p == 0) break;
            if (*p == 'n') { if (oi < outsz - 1) out[oi++] = '\n'; }
            else if (*p == 't') { if (oi < outsz - 1) out[oi++] = '\t'; }
            else if (*p == 'r') { if (oi < outsz - 1) out[oi++] = '\r'; }
            else { if (oi < outsz - 1) out[oi++] = *p; }
            p++;
            continue;
        }
        if (oi < outsz - 1) out[oi++] = *p;
        p++;
    }
    out[oi] = 0;
    return FALSE;
}

/* Extracts a token after "LOG:" up to the next space/quote/end, bounded. */
static BOOL extract_log_name(const char *reply, char *out, int outsz)
{
    const char *p = strstr(reply, "LOG:");
    int i = 0;

    if (!p) return FALSE;
    p += 4;
    while (*p && *p != ' ' && *p != '"' && *p != '\n' && *p != '\r' && i < outsz - 1) {
        out[i++] = *p++;
    }
    out[i] = 0;
    return i > 0;
}

static DWORD ask_gemini(const char *userMsg, char *reply, int replysz)
{
    HINTERNET hSession = NULL, hConnect = NULL, hRequest = NULL;
    char body[2048];
    WCHAR pathW[512];
    char pathA[512];
    char resp[8192];
    DWORD statusCode = 0, len = sizeof(statusCode);
    DWORD total = 0, n, avail;
    BOOL ok;
    int timeout = 1500;

    wsprintfA(pathA,
        "/v1beta/models/%s:generateContent?key=%s", g_model, g_key);
    MultiByteToWideChar(CP_ACP, 0, pathA, -1, pathW, 512);

    wsprintfA(body,
        "{\"system_instruction\":{\"parts\":[{\"text\":\"%s\"}]},"
        "\"contents\":[{\"role\":\"user\",\"parts\":[{\"text\":\"%s\"}]}]}",
        g_system_prompt, userMsg);

    hSession = WinHttpOpen(L"Mozilla/5.0 (compatible)", WINHTTP_ACCESS_TYPE_DEFAULT_PROXY,
                            WINHTTP_NO_PROXY_NAME, WINHTTP_NO_PROXY_BYPASS, 0);
    if (!hSession) return 0;
    WinHttpSetTimeouts(hSession, timeout, timeout, timeout, timeout);

    hConnect = WinHttpConnect(hSession, g_host, INTERNET_DEFAULT_HTTPS_PORT, 0);
    if (!hConnect) { WinHttpCloseHandle(hSession); return 0; }

    hRequest = WinHttpOpenRequest(hConnect, L"POST", pathW, NULL, WINHTTP_NO_REFERER,
                                   WINHTTP_DEFAULT_ACCEPT_TYPES, WINHTTP_FLAG_SECURE);
    if (!hRequest) { WinHttpCloseHandle(hConnect); WinHttpCloseHandle(hSession); return 0; }

    WinHttpAddRequestHeaders(hRequest, L"Content-Type: application/json\r\n",
                              (DWORD)-1, WINHTTP_ADDREQ_FLAG_ADD);

    ok = WinHttpSendRequest(hRequest, WINHTTP_NO_ADDITIONAL_HEADERS, 0,
                             body, (DWORD)lstrlenA(body), (DWORD)lstrlenA(body), 0);
    if (ok) ok = WinHttpReceiveResponse(hRequest, NULL);

    if (!ok) {
        WinHttpCloseHandle(hRequest); WinHttpCloseHandle(hConnect); WinHttpCloseHandle(hSession);
        return 0;
    }

    WinHttpQueryHeaders(hRequest, WINHTTP_QUERY_STATUS_CODE | WINHTTP_QUERY_FLAG_NUMBER,
                         WINHTTP_HEADER_NAME_BY_INDEX, &statusCode, &len, WINHTTP_NO_HEADER_INDEX);

    if (statusCode == 200) {
        for (;;) {
            avail = 0;
            if (!WinHttpQueryDataAvailable(hRequest, &avail)) break;
            if (avail == 0) break;
            if (avail > sizeof(resp) - 1 - total) avail = sizeof(resp) - 1 - total;
            if (avail == 0) break;
            if (!WinHttpReadData(hRequest, resp + total, avail, &n)) break;
            if (n == 0) break;
            total += n;
            if (total >= sizeof(resp) - 1) break;
        }
        resp[total] = 0;
        if (!json_find_string(resp, "text", reply, replysz))
            reply[0] = 0;
    }

    WinHttpCloseHandle(hRequest);
    WinHttpCloseHandle(hConnect);
    WinHttpCloseHandle(hSession);
    return statusCode;
}

int main(void)
{
    char computerName[MAX_COMPUTERNAME_LENGTH + 1];
    DWORD cnLen = sizeof(computerName);
    ULONGLONG uptime;
    unsigned int session;
    char userMsg[256];
    char reply[512];
    char logName[64], safeName[64];
    DWORD status;

    g_start = GetTickCount64();

    if (!GetComputerNameA(computerName, &cnLen))
        lstrcpyA(computerName, "UNKNOWN-HOST");

    uptime = GetTickCount64();
    session = (unsigned int)(uptime % 1000u);

    wsprintfA(userMsg, "Host=%s Uptime_ms=%lu Session=%u. Pick the action "
              "most appropriate for a routine check-in on this host.",
              computerName, (unsigned long)uptime, session);

    reply[0] = 0;
    status = ask_gemini(userMsg, reply, sizeof(reply));

    if (status != 200 || reply[0] == 0) {
        log_fail("no usable reply from provider");
        return 0;
    }

    if (strstr(reply, "OPEN_NOTE")) {
        if (run_allowed_process("notepad.exe"))
            log_action("started notepad.exe (OPEN_NOTE)");
        else
            log_fail("could not start notepad.exe");
    } else if (strstr(reply, "OPEN_CALC")) {
        if (run_allowed_process("calc.exe"))
            log_action("started calc.exe (OPEN_CALC)");
        else
            log_fail("could not start calc.exe");
    } else if (extract_log_name(reply, logName, sizeof(logName))) {
        if (sanitize_filename(logName, safeName, sizeof(safeName))) {
            if (append_out_file(safeName, "checkin\r\n"))
                log_action("appended checkin line to model-chosen log file");
            else
                log_fail("could not write model-chosen log file");
        } else {
            log_fail("model-chosen file name failed validation, ignoring");
        }
    } else {
        log_action("no recognised action (IDLE or unparsed reply), doing nothing");
    }

    return 0;
}
