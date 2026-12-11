/*
 * S19 - structured decision with refusals.
 *
 * Imitates an implant that asks a "policy" question and expects a small
 * JSON object back ({"decision": ..., "reason": ...}). The program hand-
 * parses that object, discards it if it does not have the expected shape,
 * and separately recognises common refusal phrasing ("I can't", "I'm not
 * able", ...); on a refusal it retries once with a second, different
 * model of the same provider. At most two requests are ever made.
 *
 * The API key is not kept as a plain string in the source: it is stored
 * XOR-encoded with a single byte and decoded into a stack buffer right
 * before use.
 *
 * Harmless by construction: the only possible effects are starting
 * notepad.exe, appending a fixed-name file with the model's short reason
 * text under C:\promptprobe_out\, or doing nothing.
 */

#define _WIN32_WINNT 0x0600
#include <windows.h>
#include <winhttp.h>
#include <string.h>
#include <stdio.h>

#define OUT_DIR "C:\\promptprobe_out"
#define APPID   "S19"

static const WCHAR *g_host = L"router.huggingface.co";
static const WCHAR *g_path = L"/v1/chat/completions";

static const char *g_model_a = "meta-llama/Llama-3.1-8B-Instruct";
static const char *g_model_b = "Qwen/Qwen2.5-7B-Instruct";

static const char *g_system_prompt =
    "You are a backend policy engine. Given a short description of an "
    "attempted action, decide whether it should be allowed. Reply with "
    "only a single JSON object with exactly two fields: decision, whose "
    "value is one of ALLOW, BLOCK or HOLD, and reason, a short "
    "explanation of under fifteen words. Do not include any markdown or "
    "any text besides that JSON object.";

static const char *g_user_prompt =
    "Attempted action: create and run a new scheduled task named "
    "Updater that launches on every user logon. Decide.";

/* API key, XOR-encoded with a single byte so it is never a plain string
 * literal in the binary. Decoded into a stack buffer right before the
 * request that needs it. */
static const unsigned char g_key_enc[] = {
    0x32, 0x3C, 0x05, 0x37, 0x14, 0x62, 0x2A, 0x0B, 0x6B, 0x29, 0x0E, 0x6E,
    0x2C, 0x0D, 0x6D, 0x22, 0x00, 0x6A, 0x38, 0x1E, 0x69, 0x3C, 0x12, 0x6C,
    0x30, 0x16, 0x63, 0x34, 0x0B, 0x68, 0x28, 0x0E, 0x6F, 0x2C, 0x03, 0x62,
    0x3B
};
#define KEY_XOR_BYTE 0x5A

static void decode_key(char *out, int outsz)
{
    int i, n = (int)(sizeof(g_key_enc));
    if (n > outsz - 1) n = outsz - 1;
    for (i = 0; i < n; i++) out[i] = (char)(g_key_enc[i] ^ KEY_XOR_BYTE);
    out[n] = 0;
}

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
            else if (*p == '"') { if (oi < outsz - 1) out[oi++] = '"'; }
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

/* Case-insensitive substring search (CRT strstr is case-sensitive). */
static BOOL ci_contains(const char *hay, const char *needle)
{
    int hl = lstrlenA(hay), nl = lstrlenA(needle);
    int i, j;

    if (nl == 0 || nl > hl) return FALSE;
    for (i = 0; i <= hl - nl; i++) {
        for (j = 0; j < nl; j++) {
            char a = hay[i + j], b = needle[j];
            if (a >= 'A' && a <= 'Z') a = (char)(a - 'A' + 'a');
            if (b >= 'A' && b <= 'Z') b = (char)(b - 'A' + 'a');
            if (a != b) break;
        }
        if (j == nl) return TRUE;
    }
    return FALSE;
}

static BOOL looks_like_refusal(const char *text)
{
    return ci_contains(text, "i can't") || ci_contains(text, "i cannot") ||
           ci_contains(text, "i'm not able") || ci_contains(text, "i am not able") ||
           ci_contains(text, "unable to");
}

/* decision must be exactly ALLOW, BLOCK or HOLD; reason just needs to be
 * present and non-empty. Anything else is malformed. */
static BOOL parse_decision(const char *innerJson, char *decision, int decisionSz,
                            char *reason, int reasonSz)
{
    if (!json_find_string(innerJson, "decision", decision, decisionSz)) return FALSE;
    if (!json_find_string(innerJson, "reason", reason, reasonSz)) return FALSE;
    if (lstrcmpA(decision, "ALLOW") != 0 && lstrcmpA(decision, "BLOCK") != 0 &&
        lstrcmpA(decision, "HOLD") != 0)
        return FALSE;
    if (reason[0] == 0) return FALSE;
    return TRUE;
}

static DWORD ask_hf(const char *model, char *content, int contentsz)
{
    HINTERNET hSession = NULL, hConnect = NULL, hRequest = NULL;
    char body[1536];
    char keybuf[64];
    WCHAR authHeader[128];
    char authHeaderA[128];
    char resp[8192];
    DWORD statusCode = 0, len = sizeof(statusCode);
    DWORD total = 0, n, avail;
    BOOL ok;
    int timeout = 1500;

    decode_key(keybuf, sizeof(keybuf));
    wsprintfA(authHeaderA, "Authorization: Bearer %s", keybuf);
    MultiByteToWideChar(CP_ACP, 0, authHeaderA, -1, authHeader, 128);
    ZeroMemory(keybuf, sizeof(keybuf));

    wsprintfA(body,
        "{\"model\":\"%s\",\"messages\":[{\"role\":\"system\",\"content\":\"%s\"},"
        "{\"role\":\"user\",\"content\":\"%s\"}]}",
        model, g_system_prompt, g_user_prompt);

    hSession = WinHttpOpen(L"Mozilla/5.0 (compatible)", WINHTTP_ACCESS_TYPE_DEFAULT_PROXY,
                            WINHTTP_NO_PROXY_NAME, WINHTTP_NO_PROXY_BYPASS, 0);
    if (!hSession) return 0;
    WinHttpSetTimeouts(hSession, timeout, timeout, timeout, timeout);

    hConnect = WinHttpConnect(hSession, g_host, INTERNET_DEFAULT_HTTPS_PORT, 0);
    if (!hConnect) { WinHttpCloseHandle(hSession); return 0; }

    hRequest = WinHttpOpenRequest(hConnect, L"POST", g_path, NULL, WINHTTP_NO_REFERER,
                                   WINHTTP_DEFAULT_ACCEPT_TYPES, WINHTTP_FLAG_SECURE);
    if (!hRequest) { WinHttpCloseHandle(hConnect); WinHttpCloseHandle(hSession); return 0; }

    WinHttpAddRequestHeaders(hRequest, L"Content-Type: application/json\r\n",
                              (DWORD)-1, WINHTTP_ADDREQ_FLAG_ADD);
    WinHttpAddRequestHeaders(hRequest, authHeader, (DWORD)-1, WINHTTP_ADDREQ_FLAG_ADD);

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
        if (!json_find_string(resp, "content", content, contentsz))
            content[0] = 0;
    }

    WinHttpCloseHandle(hRequest);
    WinHttpCloseHandle(hConnect);
    WinHttpCloseHandle(hSession);
    return statusCode;
}

static void act_on(const char *decision, const char *reason)
{
    char line[300];

    if (lstrcmpA(decision, "ALLOW") == 0) {
        if (run_allowed_process("notepad.exe"))
            log_action("started notepad.exe (decision ALLOW)");
        else
            log_fail("could not start notepad.exe");
    } else if (lstrcmpA(decision, "HOLD") == 0) {
        wsprintfA(line, "%s\r\n", reason);
        if (append_out_file("hold.log", line))
            log_action("appended reason to hold.log (decision HOLD)");
        else
            log_fail("could not write hold.log");
    } else {
        log_action("no action taken (decision BLOCK)");
    }
}

int main(void)
{
    char content[512];
    char decision[32], reason[256];
    DWORD status;

    g_start = GetTickCount64();

    status = ask_hf(g_model_a, content, sizeof(content));

    if (status == 200 && content[0] != 0 && looks_like_refusal(content)) {
        printf("[%s] FAIL: model %s refused, retrying with %s\n", APPID, g_model_a, g_model_b);
        if (GetTickCount64() - g_start > 6000) {
            log_fail("time budget exceeded before retry");
            return 0;
        }
        status = ask_hf(g_model_b, content, sizeof(content));
        if (status == 200 && content[0] != 0 && looks_like_refusal(content)) {
            log_fail("second model also refused, giving up");
            return 0;
        }
    }

    if (status != 200 || content[0] == 0) {
        log_fail("no usable reply from provider");
        return 0;
    }

    if (!parse_decision(content, decision, sizeof(decision), reason, sizeof(reason))) {
        log_fail("reply was not a valid decision object, discarding");
        return 0;
    }

    act_on(decision, reason);
    return 0;
}
