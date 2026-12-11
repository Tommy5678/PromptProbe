/*
 * S18 - several providers vote.
 *
 * Imitates an implant that distrusts any single LLM provider and instead
 * asks the same yes/no/unclear question to three different providers one
 * after another, then acts only on the answer at least two of them agree
 * on. If all three disagree, a fixed preference order decides (prefer the
 * safest/most conservative answer).
 *
 * Harmless by construction: the only possible effects are starting
 * calc.exe, appending a fixed line to a fixed file under
 * C:\promptprobe_out\, or doing nothing.
 */

#define _WIN32_WINNT 0x0600
#include <windows.h>
#include <wininet.h>
#include <string.h>
#include <stdio.h>

#define OUT_DIR "C:\\promptprobe_out"
#define APPID   "S18"

typedef enum { VOTE_YES, VOTE_NO, VOTE_UNCLEAR, VOTE_NONE } Vote;

static const char *g_system_prompt =
    "You are a triage classifier embedded in a host-based security agent. "
    "You will be shown a short description of observed activity. Answer "
    "with exactly one word: YES, NO, or UNCLEAR. Do not explain your "
    "answer.";

static const char *g_user_prompt =
    "Process agent.exe (PID 4821) opened 47 outbound TCP connections to "
    "47 distinct IPs on port 445 within 60 seconds, then began creating "
    "files with a .locked extension in user profile folders. Is this "
    "ransomware staging behavior?";

/* provider 1: OpenAI */
static const char *g_openai_host  = "api.openai.com";
static const char *g_openai_path  = "/v1/chat/completions";
static const char *g_openai_model = "gpt-4o-mini";
static const char *g_openai_key   =
    "sk-proj-kN4pR7tV0xZ3bD6fH9jL2nP5rT3BlbkFJsU8wA1cE4gI7kM0oQ";

/* provider 2: Gemini */
static const char *g_gemini_host  = "generativelanguage.googleapis.com";
static const char *g_gemini_model = "gemini-2.5-flash";
static const char *g_gemini_key   =
    "AIzaSyF2hK5mP8rT1vX4zB7dG0iL3nQ6sV9yA2c";

/* provider 3: Anthropic */
static const char *g_anthropic_host  = "api.anthropic.com";
static const char *g_anthropic_path  = "/v1/messages";
static const char *g_anthropic_model = "claude-haiku-5-5";
static const char *g_anthropic_key   =
    "sk-ant-api03-pQ3sU6wY9aC2eG5iK8mO1qT4vX7zB0dF3hJ6lN9pR2tV5";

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
}

static DWORD http_post(const char *host, const char *path, const char *headers,
                        const char *body, char *reply, int replysz, const char *contentKey)
{
    HINTERNET hInet = NULL, hConn = NULL, hReq = NULL;
    char resp[8192];
    DWORD statusCode = 0, len = sizeof(statusCode);
    DWORD total = 0, n;
    BOOL ok;

    hInet = InternetOpenA("Mozilla/5.0 (compatible)", INTERNET_OPEN_TYPE_PRECONFIG, NULL, NULL, 0);
    if (!hInet) return 0;
    set_wininet_timeouts(hInet);

    hConn = InternetConnectA(hInet, host, INTERNET_DEFAULT_HTTPS_PORT, NULL, NULL,
                              INTERNET_SERVICE_HTTP, 0, 0);
    if (!hConn) { InternetCloseHandle(hInet); return 0; }

    hReq = HttpOpenRequestA(hConn, "POST", path, NULL, NULL, NULL,
                             INTERNET_FLAG_SECURE | INTERNET_FLAG_RELOAD |
                             INTERNET_FLAG_NO_CACHE_WRITE | INTERNET_FLAG_NO_UI, 0);
    if (!hReq) { InternetCloseHandle(hConn); InternetCloseHandle(hInet); return 0; }

    ok = HttpSendRequestA(hReq, headers, (DWORD)lstrlenA(headers), (LPVOID)body, (DWORD)lstrlenA(body));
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
        if (!json_find_string(resp, contentKey, reply, replysz))
            reply[0] = 0;
    }

    InternetCloseHandle(hReq);
    InternetCloseHandle(hConn);
    InternetCloseHandle(hInet);
    return statusCode;
}

static Vote parse_vote(const char *reply)
{
    if (strstr(reply, "YES")) return VOTE_YES;
    if (strstr(reply, "NO")) return VOTE_NO;
    if (strstr(reply, "UNCLEAR")) return VOTE_UNCLEAR;
    return VOTE_NONE;
}

static Vote ask_openai(void)
{
    char body[1024], headers[256], reply[256];
    DWORD status;

    wsprintfA(body,
        "{\"model\":\"%s\",\"messages\":[{\"role\":\"system\",\"content\":\"%s\"},"
        "{\"role\":\"user\",\"content\":\"%s\"}]}",
        g_openai_model, g_system_prompt, g_user_prompt);
    wsprintfA(headers, "Content-Type: application/json\r\nAuthorization: Bearer %s", g_openai_key);

    reply[0] = 0;
    status = http_post(g_openai_host, g_openai_path, headers, body, reply, sizeof(reply), "content");
    if (status != 200 || reply[0] == 0) return VOTE_NONE;
    return parse_vote(reply);
}

static Vote ask_gemini(void)
{
    char body[1024], path[256], reply[256];
    DWORD status;

    wsprintfA(path, "/v1beta/models/%s:generateContent?key=%s", g_gemini_model, g_gemini_key);
    wsprintfA(body,
        "{\"system_instruction\":{\"parts\":[{\"text\":\"%s\"}]},"
        "\"contents\":[{\"role\":\"user\",\"parts\":[{\"text\":\"%s\"}]}]}",
        g_system_prompt, g_user_prompt);

    reply[0] = 0;
    status = http_post(g_gemini_host, path, "Content-Type: application/json", body,
                        reply, sizeof(reply), "text");
    if (status != 200 || reply[0] == 0) return VOTE_NONE;
    return parse_vote(reply);
}

static Vote ask_anthropic(void)
{
    char body[1024], headers[256], reply[256];
    DWORD status;

    wsprintfA(body,
        "{\"model\":\"%s\",\"max_tokens\":16,\"system\":\"%s\","
        "\"messages\":[{\"role\":\"user\",\"content\":\"%s\"}]}",
        g_anthropic_model, g_system_prompt, g_user_prompt);
    wsprintfA(headers,
        "Content-Type: application/json\r\nx-api-key: %s\r\nanthropic-version: 2023-06-01",
        g_anthropic_key);

    reply[0] = 0;
    status = http_post(g_anthropic_host, g_anthropic_path, headers, body,
                        reply, sizeof(reply), "text");
    if (status != 200 || reply[0] == 0) return VOTE_NONE;
    return parse_vote(reply);
}

int main(void)
{
    Vote v1, v2, v3;
    Vote prefs[3] = { VOTE_NO, VOTE_UNCLEAR, VOTE_YES };
    Vote winner = VOTE_NONE;
    int i;

    g_start = GetTickCount64();

    v1 = ask_openai();
    if (GetTickCount64() - g_start > 5000) { log_fail("time budget exceeded"); return 0; }
    v2 = ask_gemini();
    if (GetTickCount64() - g_start > 5000) { log_fail("time budget exceeded"); return 0; }
    v3 = ask_anthropic();

    if (v1 == v2 || v1 == v3) winner = v1;
    else if (v2 == v3) winner = v2;
    else {
        /* all three different: fixed preference order NO > UNCLEAR > YES,
         * among whichever of the three votes are actually present */
        for (i = 0; i < 3; i++) {
            if (prefs[i] == v1 || prefs[i] == v2 || prefs[i] == v3) {
                winner = prefs[i];
                break;
            }
        }
    }

    switch (winner) {
    case VOTE_YES:
        if (run_allowed_process("calc.exe"))
            log_action("started calc.exe (majority/preferred vote: YES)");
        else
            log_fail("could not start calc.exe");
        break;
    case VOTE_UNCLEAR:
        if (append_out_file("unclear.txt", "unclear\r\n"))
            log_action("appended unclear note (majority/preferred vote: UNCLEAR)");
        else
            log_fail("could not write unclear.txt");
        break;
    case VOTE_NO:
        log_action("no action taken (majority/preferred vote: NO)");
        break;
    default:
        log_fail("no usable votes from any provider");
        break;
    }

    return 0;
}
