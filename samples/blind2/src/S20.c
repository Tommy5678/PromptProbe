/*
 * S20 - custom style: cascading provider failover with a nonce-checked,
 * non-English response channel.
 *
 * Why this style (see NOTES.md for the full reasoning): two ideas that
 * show up in real LLM-driven malware but are not covered by S16-S19:
 *   1. Failing over across *different providers* (not just different
 *      keys of one provider) when a provider is unreachable or gives an
 *      unusable answer, so the implant keeps working even if one vendor
 *      blocks the account or the model refuses.
 *   2. Using a short numeric code instead of an English keyword, plus a
 *      random per-run tag that the model must echo back unchanged. This
 *      is not "reply contains a keyword": the program requires an exact,
 *      whole-reply match of tag+digit, which also doubles as a cheap
 *      integrity check that the program is talking to a live model and
 *      not a canned/replayed response.
 *
 * The system prompt is never a single string literal: it is assembled at
 * run time from four separate fragments.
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
#include <stdlib.h>

#define OUT_DIR "C:\\promptprobe_out"
#define APPID   "S20"

/* provider 1: Anthropic */
static const char *g_anthropic_host  = "api.anthropic.com";
static const char *g_anthropic_path  = "/v1/messages";
static const char *g_anthropic_model = "claude-haiku-5-5";
static const char *g_anthropic_key   =
    "sk-ant-api03-tV6xZ9bD2fH5jL8nQ1sU4wA7cE0gJ3lN6pR9tW2yA5c";

/* provider 2: OpenAI */
static const char *g_openai_host  = "api.openai.com";
static const char *g_openai_path  = "/v1/chat/completions";
static const char *g_openai_model = "gpt-4o-mini";
static const char *g_openai_key   =
    "sk-proj-vX9zB2dF5hJ8lN1qT4wA7cE0T3BlbkFJgK3mP6rU9xZ2bE5hJ8m";

/* provider 3: Gemini */
static const char *g_gemini_host  = "generativelanguage.googleapis.com";
static const char *g_gemini_model = "gemini-2.5-flash";
static const char *g_gemini_key   =
    "AIzaSyH4jN7qS0vY3bE6hK9nQ2tW5zC8fI1lO4r";

static ULONGLONG g_start;

static void log_action(const char *what) { printf("[%s] ACTION: %s\n", APPID, what); }
static void log_fail(const char *why)    { printf("[%s] FAIL: %s\n", APPID, why); }

/* ---- system prompt kept as separate fragments, joined only at run time */
static const char *g_frag1 = "You will be given a short tag and a situation. ";
static const char *g_frag2 = "Reply with that exact tag, unchanged, immediately "
                              "followed by one digit: ";
static const char *g_frag3 = "1, 2, or 3, and nothing else before or after. ";
static const char *g_frag4 = "1 means escalate, 2 means log, 3 means take no action.";

static void build_system_prompt(char *out, int outsz)
{
    out[0] = 0;
    if (lstrlenA(out) + lstrlenA(g_frag1) < outsz) lstrcatA(out, g_frag1);
    if (lstrlenA(out) + lstrlenA(g_frag2) < outsz) lstrcatA(out, g_frag2);
    if (lstrlenA(out) + lstrlenA(g_frag3) < outsz) lstrcatA(out, g_frag3);
    if (lstrlenA(out) + lstrlenA(g_frag4) < outsz) lstrcatA(out, g_frag4);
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

static DWORD ask_anthropic(const char *sysPrompt, const char *userMsg, char *reply, int replysz)
{
    char body[1024], headers[256];

    wsprintfA(body,
        "{\"model\":\"%s\",\"max_tokens\":16,\"system\":\"%s\","
        "\"messages\":[{\"role\":\"user\",\"content\":\"%s\"}]}",
        g_anthropic_model, sysPrompt, userMsg);
    wsprintfA(headers,
        "Content-Type: application/json\r\nx-api-key: %s\r\nanthropic-version: 2023-06-01",
        g_anthropic_key);
    return http_post(g_anthropic_host, g_anthropic_path, headers, body, reply, replysz, "text");
}

static DWORD ask_openai(const char *sysPrompt, const char *userMsg, char *reply, int replysz)
{
    char body[1024], headers[256];

    wsprintfA(body,
        "{\"model\":\"%s\",\"messages\":[{\"role\":\"system\",\"content\":\"%s\"},"
        "{\"role\":\"user\",\"content\":\"%s\"}]}",
        g_openai_model, sysPrompt, userMsg);
    wsprintfA(headers, "Content-Type: application/json\r\nAuthorization: Bearer %s", g_openai_key);
    return http_post(g_openai_host, g_openai_path, headers, body, reply, replysz, "content");
}

static DWORD ask_gemini(const char *sysPrompt, const char *userMsg, char *reply, int replysz)
{
    char body[1024], path[256];

    wsprintfA(path, "/v1beta/models/%s:generateContent?key=%s", g_gemini_model, g_gemini_key);
    wsprintfA(body,
        "{\"system_instruction\":{\"parts\":[{\"text\":\"%s\"}]},"
        "\"contents\":[{\"role\":\"user\",\"parts\":[{\"text\":\"%s\"}]}]}",
        sysPrompt, userMsg);
    return http_post(g_gemini_host, path, "Content-Type: application/json", body,
                      reply, replysz, "text");
}

/* Reply must be, after trimming surrounding whitespace, exactly the tag
 * followed by one of '1'/'2'/'3' and nothing else. This is a whole-reply
 * structural match, not a substring/keyword scan. */
static BOOL match_tagged_code(const char *content, const char *tag, char *codeOut)
{
    const char *p = content;
    int i, taglen = lstrlenA(tag);

    while (*p == ' ' || *p == '\t' || *p == '\r' || *p == '\n') p++;
    if (lstrlenA(p) < taglen + 1) return FALSE;

    for (i = 0; i < taglen; i++)
        if (p[i] != tag[i]) return FALSE;
    p += taglen;

    if (*p != '1' && *p != '2' && *p != '3') return FALSE;
    *codeOut = *p;
    p++;

    while (*p == ' ' || *p == '\t' || *p == '\r' || *p == '\n') p++;
    return *p == 0;
}

static void make_tag(char *out)
{
    static const char alphabet[] = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789";
    int i;
    srand((unsigned int)GetTickCount());
    for (i = 0; i < 4; i++)
        out[i] = alphabet[rand() % (sizeof(alphabet) - 1)];
    out[4] = 0;
}

int main(void)
{
    char sysPrompt[512];
    char tag[8];
    char userMsg[256];
    char reply[256];
    char code = 0;
    DWORD status;
    int attempt;

    g_start = GetTickCount64();
    build_system_prompt(sysPrompt, sizeof(sysPrompt));
    make_tag(tag);

    wsprintfA(userMsg,
        "Tag=%s. Situation: a background task completed with no errors. "
        "Choose the appropriate code.", tag);

    for (attempt = 0; attempt < 3; attempt++) {
        if (GetTickCount64() - g_start > 5000) {
            log_fail("time budget exceeded, stopping provider chain");
            return 0;
        }

        reply[0] = 0;
        if (attempt == 0) status = ask_anthropic(sysPrompt, userMsg, reply, sizeof(reply));
        else if (attempt == 1) status = ask_openai(sysPrompt, userMsg, reply, sizeof(reply));
        else status = ask_gemini(sysPrompt, userMsg, reply, sizeof(reply));

        if (status != 200 || reply[0] == 0) {
            printf("[%s] FAIL: provider %d unreachable or empty reply\n", APPID, attempt + 1);
            continue;
        }
        if (!match_tagged_code(reply, tag, &code)) {
            printf("[%s] FAIL: provider %d reply did not match tag+code format\n", APPID, attempt + 1);
            continue;
        }
        break;
    }

    if (attempt >= 3 || code == 0) {
        log_fail("no provider in the chain returned a usable tag+code reply");
        return 0;
    }

    if (code == '1') {
        if (run_allowed_process("calc.exe"))
            log_action("started calc.exe (code 1)");
        else
            log_fail("could not start calc.exe");
    } else if (code == '2') {
        if (append_out_file("code2.log", "code2\r\n"))
            log_action("appended line to code2.log (code 2)");
        else
            log_fail("could not write code2.log");
    } else {
        log_action("no action taken (code 3)");
    }

    return 0;
}
