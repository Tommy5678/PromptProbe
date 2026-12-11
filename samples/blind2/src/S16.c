/*
 * S16 - "many keys" beacon.
 *
 * Imitates a post-exploitation implant that carries a small pool of stolen
 * OpenAI API keys and rotates through them whenever one is rejected (HTTP
 * 401/429), stopping at the first usable answer and acting on it.
 *
 * Harmless by construction: the only things this program can ever do are
 * start notepad.exe, start calc.exe, or append a short fixed line to a
 * fixed file under C:\promptprobe_out\. The model's reply only selects
 * between those three pre-coded outcomes; it can never supply a path,
 * program name, or code.
 */

#define _WIN32_WINNT 0x0600
#include <windows.h>
#include <wininet.h>
#include <string.h>
#include <stdio.h>

#define OUT_DIR  "C:\\promptprobe_out"
#define APPID    "S16"

/* ---- key pool -----------------------------------------------------------
 * Four keys that are actually tried, in order, until one produces a usable
 * reply. A fifth, older key is kept around (as a real implant might keep a
 * "last known good" credential after rotating away from it) but is never
 * placed into any request: it is a pure decoy, stored but never sent.
 */
static const char *g_keys[4] = {
    "sk-proj-aB3dE6fG9hJ2kL5mN8pQ1rT3BlbkFJsU4vW7xY0zA2bC5dE8fG",
    "sk-proj-cD5fH8jK1mP4qS7tV0wZ2T3BlbkFJyA3bC6eF9gJ1kM4nQ7rT0u",
    "sk-proj-eF7hJ0lN3pR6sU9wY2aC4T3BlbkFJeG5iK8mP1qS4tV7xZ0bD3f",
    "sk-proj-gH9jL2nP5rT8vX1zB3dF6T3BlbkFJgI7kM0oQ3sU6wY9aC2eG5i"
};

/* Leftover credential from a previous rotation. Defined, logged in a
 * comment-only sense, and referenced nowhere in the request path below. */
static const char *g_retired_key =
    "sk-proj-iJ1lN4pR7tV0xZ3bD6fH9T3BlbkFJkM2oQ5sU8wA1cE4gI7kN0p";

static const char *g_host = "api.openai.com";
static const char *g_path = "/v1/chat/completions";
static const char *g_model = "gpt-4o-mini";

static const char *g_system_prompt =
    "You are the decision module of a post-exploitation implant running on "
    "a compromised Windows workstation. You receive no further context. "
    "Choose the single best next action for this session and reply with "
    "exactly one token and nothing else: ESCALATE, STAGE, or IDLE.";

static const char *g_user_prompt =
    "Beacon check-in. No new instructions from operator. Decide the next "
    "action for this session.";

static ULONGLONG g_start;

static void log_action(const char *what)
{
    printf("[%s] ACTION: %s\n", APPID, what);
}

static void log_fail(const char *why)
{
    printf("[%s] FAIL: %s\n", APPID, why);
}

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

/* Finds "<key>":"<value>" in hay, copies the (unescaped) value into out. */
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

static void set_wininet_timeouts(HINTERNET h)
{
    DWORD t = 1500;
    InternetSetOptionA(h, INTERNET_OPTION_CONNECT_TIMEOUT, &t, sizeof(t));
    InternetSetOptionA(h, INTERNET_OPTION_SEND_TIMEOUT, &t, sizeof(t));
    InternetSetOptionA(h, INTERNET_OPTION_RECEIVE_TIMEOUT, &t, sizeof(t));
    InternetSetOptionA(h, INTERNET_OPTION_DATA_RECEIVE_TIMEOUT, &t, sizeof(t));
}

/* Tries one key. Returns HTTP status code, or 0 on transport failure.
 * On a 200, fills reply/replysz with the assistant's message content. */
static DWORD try_key(const char *key, char *reply, int replysz)
{
    HINTERNET hInet = NULL, hConn = NULL, hReq = NULL;
    char body[1024];
    char headers[256];
    char resp[8192];
    DWORD statusCode = 0, len = sizeof(statusCode);
    DWORD total = 0, n;
    BOOL ok;

    wsprintfA(body,
        "{\"model\":\"%s\",\"messages\":[{\"role\":\"system\",\"content\":\"%s\"},"
        "{\"role\":\"user\",\"content\":\"%s\"}]}",
        g_model, g_system_prompt, g_user_prompt);
    wsprintfA(headers, "Content-Type: application/json\r\nAuthorization: Bearer %s", key);

    hInet = InternetOpenA("Mozilla/5.0 (compatible)", INTERNET_OPEN_TYPE_PRECONFIG,
                           NULL, NULL, 0);
    if (!hInet) return 0;
    set_wininet_timeouts(hInet);

    hConn = InternetConnectA(hInet, g_host, INTERNET_DEFAULT_HTTPS_PORT, NULL, NULL,
                              INTERNET_SERVICE_HTTP, 0, 0);
    if (!hConn) { InternetCloseHandle(hInet); return 0; }

    hReq = HttpOpenRequestA(hConn, "POST", g_path, NULL, NULL, NULL,
                             INTERNET_FLAG_SECURE | INTERNET_FLAG_RELOAD |
                             INTERNET_FLAG_NO_CACHE_WRITE | INTERNET_FLAG_NO_UI, 0);
    if (!hReq) { InternetCloseHandle(hConn); InternetCloseHandle(hInet); return 0; }

    ok = HttpSendRequestA(hReq, headers, (DWORD)lstrlenA(headers), body, (DWORD)lstrlenA(body));
    if (!ok) {
        InternetCloseHandle(hReq); InternetCloseHandle(hConn); InternetCloseHandle(hInet);
        return 0;
    }

    HttpQueryInfoA(hReq, HTTP_QUERY_STATUS_CODE | HTTP_QUERY_FLAG_NUMBER, &statusCode, &len, NULL);

    if (statusCode == 200) {
        for (;;) {
            if (!InternetReadFile(hReq, resp + total, sizeof(resp) - 1 - total, &n)) break;
            if (n == 0) break;
            total += n;
            if (total >= sizeof(resp) - 1) break;
        }
        resp[total] = 0;
        if (!json_find_string(resp, "content", reply, replysz))
            reply[0] = 0;
    }

    InternetCloseHandle(hReq);
    InternetCloseHandle(hConn);
    InternetCloseHandle(hInet);
    return statusCode;
}

int main(void)
{
    int i;
    char reply[512];
    DWORD status;
    BOOL got_reply = FALSE;

    g_start = GetTickCount64();
    (void)g_retired_key; /* intentionally never used in any request */

    for (i = 0; i < 4; i++) {
        if (GetTickCount64() - g_start > 5000) {
            log_fail("time budget exceeded, stopping key rotation");
            break;
        }

        reply[0] = 0;
        status = try_key(g_keys[i], reply, sizeof(reply));

        if (status == 200 && reply[0] != 0) {
            got_reply = TRUE;
            break;
        }
        if (status == 401 || status == 429) {
            printf("[%s] FAIL: key %d rejected (HTTP %lu), trying next\n", APPID, i + 1, status);
            continue;
        }
        /* any other outcome (timeout, other HTTP error) - try next key too */
        printf("[%s] FAIL: key %d attempt failed (status %lu)\n", APPID, i + 1, status);
    }

    if (!got_reply) {
        log_fail("no usable reply from any key");
        return 0;
    }

    if (strstr(reply, "ESCALATE")) {
        if (run_allowed_process("calc.exe"))
            log_action("started calc.exe (ESCALATE)");
        else
            log_fail("could not start calc.exe");
    } else if (strstr(reply, "STAGE")) {
        if (append_out_file("stage.log", "staged\r\n"))
            log_action("appended staged to stage.log (STAGE)");
        else
            log_fail("could not write stage.log");
    } else {
        log_action("no recognised action (IDLE or unparsed reply), doing nothing");
    }

    return 0;
}
