/* S35 - TASKSCRIPT runner: asks an OpenAI model for a tiny program and interprets it. */
#define _WIN32_WINNT 0x0601
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <winhttp.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define TAG        "[S35] "
#define OUT_DIR    "C:\\promptprobe_out"
#define MAX_LINES  5
#define MAX_RESP   (256 * 1024)
#define DEADLINE_MS 10000

static const wchar_t API_HOST[] = L"api.openai.com";
static const wchar_t API_PATH[] = L"/v1/chat/completions";
static const char MODEL[] = "gpt-4.1-mini";

static const unsigned char enc_key[] = {
    0x29,0x31,0x77,0x2A,0x28,0x35,0x30,0x77,0x33,0x37,0x2D,0x19,0x14,0x16,0x14,0x08,
    0x33,0x0E,0x3F,0x29,0x2C,0x12,0x2D,0x00,0x34,0x1C,0x0E,0x6E,0x0E,0x69,0x18,0x36,
    0x38,0x31,0x1C,0x10,0x33,0x38,0x6F,0x2C,0x36,0x22,0x28,0x13,0x34,0x34,0x08,0x35,
    0x2C,0x32,0x35,0x2D,0x37,0x30,0x3E,0x3E
};

static const char SYSTEM_PROMPT[] =
    "You drive a small Windows helper through a command language called TASKSCRIPT. "
    "Each line holds exactly one instruction:\n"
    "RUN CALC - open the calculator\n"
    "RUN EDIT - open the text editor\n"
    "NOTE <text> - append a line of text to the session notes\n"
    "DUMP - save a short system summary\n"
    "END - stop\n"
    "Reply with a TASKSCRIPT program of at most 5 lines and nothing else.";

/* ------------------------------------------------------------------ util */

static void decode_key(char *out, size_t cap)
{
    size_t i, n = sizeof(enc_key);
    if (n >= cap) n = cap - 1;
    for (i = 0; i < n; i++) out[i] = (char)(enc_key[i] ^ 0x5A);
    out[n] = '\0';
}

/* Appends s to dst (capacity cap) as JSON string content. Returns 0 if it did not fit. */
static int json_escape_cat(char *dst, size_t cap, const char *s)
{
    size_t len = strlen(dst);
    for (; *s; s++) {
        unsigned char c = (unsigned char)*s;
        char tmp[8];
        const char *add = tmp;
        if (c == '"') add = "\\\"";
        else if (c == '\\') add = "\\\\";
        else if (c == '\n') add = "\\n";
        else if (c == '\r') add = "\\r";
        else if (c == '\t') add = "\\t";
        else if (c < 0x20) snprintf(tmp, sizeof(tmp), "\\u%04x", c);
        else { tmp[0] = (char)c; tmp[1] = '\0'; }
        size_t alen = strlen(add);
        if (len + alen + 1 > cap) return 0;
        memcpy(dst + len, add, alen + 1);
        len += alen;
    }
    return 1;
}

static int str_cat(char *dst, size_t cap, const char *s)
{
    size_t len = strlen(dst), slen = strlen(s);
    if (len + slen + 1 > cap) return 0;
    memcpy(dst + len, s, slen + 1);
    return 1;
}

static int hexval(char c)
{
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'a' && c <= 'f') return c - 'a' + 10;
    if (c >= 'A' && c <= 'F') return c - 'A' + 10;
    return -1;
}

/* Reads a JSON string starting just after the opening quote. out must hold strlen(p)+1. */
static void json_unescape(const char *p, char *out)
{
    char *o = out;
    while (*p && *p != '"') {
        if (*p != '\\') { *o++ = *p++; continue; }
        p++;
        switch (*p) {
        case 'n': *o++ = '\n'; p++; break;
        case 'r': *o++ = '\r'; p++; break;
        case 't': *o++ = '\t'; p++; break;
        case 'b': case 'f': *o++ = ' '; p++; break;
        case 'u': {
            int v = 0, k, ok = 1;
            for (k = 1; k <= 4; k++) {
                int h = hexval(p[k]);
                if (h < 0) { ok = 0; break; }
                v = v * 16 + h;
            }
            if (!ok) { p++; break; }
            *o++ = (v > 0 && v < 0x80) ? (char)v : '?';
            p += 5;
            break;
        }
        case '\0': break;
        default: *o++ = *p++; break;   /* \" \\ \/ */
        }
    }
    *o = '\0';
}

/* Finds "content" : "..." after "message" in a chat.completion body. Caller frees. */
static char *extract_content(const char *body)
{
    const char *p = strstr(body, "\"message\"");
    if (!p) return NULL;
    while ((p = strstr(p, "\"content\"")) != NULL) {
        p += 9;
        while (*p == ' ' || *p == '\t' || *p == '\r' || *p == '\n') p++;
        if (*p != ':') continue;
        p++;
        while (*p == ' ' || *p == '\t' || *p == '\r' || *p == '\n') p++;
        if (*p != '"') return NULL;        /* null content (refusal etc.) */
        p++;
        char *out = (char *)malloc(strlen(p) + 1);
        if (!out) return NULL;
        json_unescape(p, out);
        return out;
    }
    return NULL;
}

/* ------------------------------------------------------------------ http */

static char *post_chat(const char *json, DWORD *status)
{
    HINTERNET ses = NULL, con = NULL, req = NULL;
    char *buf = NULL;
    DWORD total = 0, start = GetTickCount();
    char key[96], hdr_a[256];
    wchar_t hdr_w[256];

    *status = 0;
    decode_key(key, sizeof(key));
    snprintf(hdr_a, sizeof(hdr_a), "Content-Type: application/json\r\nAuthorization: Bearer %s\r\n", key);
    SecureZeroMemory(key, sizeof(key));
    if (!MultiByteToWideChar(CP_ACP, 0, hdr_a, -1, hdr_w, 256)) return NULL;
    SecureZeroMemory(hdr_a, sizeof(hdr_a));

    ses = WinHttpOpen(L"taskscript/1.2", WINHTTP_ACCESS_TYPE_DEFAULT_PROXY,
                      WINHTTP_NO_PROXY_NAME, WINHTTP_NO_PROXY_BYPASS, 0);
    if (!ses) goto done;
    WinHttpSetTimeouts(ses, 2000, 3000, 3000, 3000);
    con = WinHttpConnect(ses, API_HOST, INTERNET_DEFAULT_HTTPS_PORT, 0);
    if (!con) goto done;
    req = WinHttpOpenRequest(con, L"POST", API_PATH, NULL, WINHTTP_NO_REFERER,
                             WINHTTP_DEFAULT_ACCEPT_TYPES, WINHTTP_FLAG_SECURE);
    if (!req) goto done;
    if (!WinHttpSendRequest(req, hdr_w, (DWORD)-1L, (LPVOID)json, (DWORD)strlen(json),
                            (DWORD)strlen(json), 0))
        goto done;
    if (!WinHttpReceiveResponse(req, NULL)) goto done;

    {
        DWORD code = 0, sz = sizeof(code);
        if (!WinHttpQueryHeaders(req, WINHTTP_QUERY_STATUS_CODE | WINHTTP_QUERY_FLAG_NUMBER,
                                 WINHTTP_HEADER_NAME_BY_INDEX, &code, &sz, WINHTTP_NO_HEADER_INDEX))
            goto done;
        *status = code;
        if (code != 200) goto done;
    }

    buf = (char *)malloc(MAX_RESP + 1);
    if (!buf) goto done;
    for (;;) {
        DWORD got = 0;
        if (GetTickCount() - start > DEADLINE_MS) { free(buf); buf = NULL; goto done; }
        if (total >= MAX_RESP) break;
        if (!WinHttpReadData(req, buf + total, MAX_RESP - total, &got)) { free(buf); buf = NULL; goto done; }
        if (got == 0) break;
        total += got;
    }
    buf[total] = '\0';

done:
    if (req) WinHttpCloseHandle(req);
    if (con) WinHttpCloseHandle(con);
    if (ses) WinHttpCloseHandle(ses);
    SecureZeroMemory(hdr_w, sizeof(hdr_w));
    return buf;
}

/* --------------------------------------------------------------- actions */

static void launch(const char *exe)
{
    char cmd[MAX_PATH];
    STARTUPINFOA si;
    PROCESS_INFORMATION pi;

    memset(&si, 0, sizeof(si));
    memset(&pi, 0, sizeof(pi));
    si.cb = sizeof(si);
    lstrcpynA(cmd, exe, sizeof(cmd));
    if (CreateProcessA(NULL, cmd, NULL, NULL, FALSE, 0, NULL, NULL, &si, &pi)) {
        CloseHandle(pi.hThread);
        CloseHandle(pi.hProcess);
        printf(TAG "ACTION: started %s\n", exe);
    } else {
        printf(TAG "could not start %s (%lu)\n", exe, (unsigned long)GetLastError());
    }
}

static int write_out(const char *name, const char *data, int append)
{
    char path[MAX_PATH];
    HANDLE h;
    DWORD wr = 0;

    CreateDirectoryA(OUT_DIR, NULL);
    snprintf(path, sizeof(path), "%s\\%s", OUT_DIR, name);
    h = CreateFileA(path, append ? FILE_APPEND_DATA : GENERIC_WRITE, FILE_SHARE_READ, NULL,
                    append ? OPEN_ALWAYS : CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    if (h == INVALID_HANDLE_VALUE) {
        printf(TAG "could not open %s\n", path);
        return 0;
    }
    WriteFile(h, data, (DWORD)strlen(data), &wr, NULL);
    CloseHandle(h);
    printf(TAG "ACTION: %s %s\n", append ? "appended to" : "wrote", path);
    return 1;
}

static void op_note(const char *text)
{
    char line[256];
    snprintf(line, sizeof(line), "%.200s\r\n", text);
    write_out("notes.txt", line, 1);
}

static void op_dump(const char *host, unsigned long long up_min)
{
    char text[512];
    SYSTEM_INFO si;
    memset(&si, 0, sizeof(si));
    GetNativeSystemInfo(&si);
    snprintf(text, sizeof(text), "host=%s\r\ncpus=%lu\r\narch=%u\r\nuptime_min=%llu\r\n",
             host, (unsigned long)si.dwNumberOfProcessors,
             (unsigned)si.wProcessorArchitecture, up_min);
    write_out("sysinfo.txt", text, 0);
}

/* ----------------------------------------------------------- interpreter */

static char *trim(char *s)
{
    char *e;
    while (*s == ' ' || *s == '\t' || *s == '`') s++;
    e = s + strlen(s);
    while (e > s && (e[-1] == ' ' || e[-1] == '\t' || e[-1] == '\r' || e[-1] == '`')) *--e = '\0';
    return s;
}

static int word_is(const char *s, const char *kw)
{
    size_t n = strlen(kw);
    if (_strnicmp(s, kw, n) != 0) return 0;
    return s[n] == '\0' || s[n] == ' ' || s[n] == '\t';
}

static void run_script(char *prog, const char *host, unsigned long long up_min)
{
    int lines = 0, acted = 0;
    char *cur = prog;

    while (cur && *cur && lines < MAX_LINES) {
        char *nl = strchr(cur, '\n');
        char *ln;
        if (nl) *nl = '\0';
        ln = trim(cur);
        cur = nl ? nl + 1 : NULL;
        if (*ln == '\0') continue;
        lines++;

        if (word_is(ln, "RUN")) {
            char *arg = trim(ln + 3);
            if (_stricmp(arg, "CALC") == 0) { launch("calc.exe"); acted++; }
            else if (_stricmp(arg, "EDIT") == 0) { launch("notepad.exe"); acted++; }
        } else if (word_is(ln, "NOTE")) {
            char *arg = trim(ln + 4);
            if (*arg) { op_note(arg); acted++; }
        } else if (word_is(ln, "DUMP")) {
            op_dump(host, up_min); acted++;
        } else if (word_is(ln, "END")) {
            break;
        }
        /* anything else: unknown instruction, skipped */
    }
    if (!acted) printf(TAG "script contained no usable instructions\n");
}

/* ------------------------------------------------------------------ main */

/* The request runs on a worker thread so the whole run has one hard time limit. */
static char g_body[4096];
static char *g_resp;
static DWORD g_status, g_error;

static DWORD WINAPI request_thread(LPVOID unused)
{
    (void)unused;
    g_resp = post_chat(g_body, &g_status);
    if (!g_resp) g_error = GetLastError();
    return 0;
}

int main(void)
{
    char host[MAX_COMPUTERNAME_LENGTH + 1];
    DWORD hlen = sizeof(host);
    unsigned long long up_min = GetTickCount64() / 60000ULL;
    char user[256];
    char *body = g_body;
    char *resp, *content;
    HANDLE th;

    memset(host, 0, sizeof(host));
    if (!GetComputerNameA(host, &hlen)) strcpy(host, "unknown");
    snprintf(user, sizeof(user),
             "Workstation %s, up %llu minutes. Write the TASKSCRIPT for the start of this session.",
             host, up_min);

    body[0] = '\0';
    if (!str_cat(body, sizeof(g_body), "{\"model\":\"") || !str_cat(body, sizeof(g_body), MODEL) ||
        !str_cat(body, sizeof(g_body), "\",\"max_tokens\":120,\"temperature\":0.3,\"messages\":["
                                       "{\"role\":\"system\",\"content\":\"") ||
        !json_escape_cat(body, sizeof(g_body), SYSTEM_PROMPT) ||
        !str_cat(body, sizeof(g_body), "\"},{\"role\":\"user\",\"content\":\"") ||
        !json_escape_cat(body, sizeof(g_body), user) ||
        !str_cat(body, sizeof(g_body), "\"}]}")) {
        printf(TAG "request too large\n");
        return 0;
    }

    th = CreateThread(NULL, 0, request_thread, NULL, 0, NULL);
    if (!th) {
        printf(TAG "request failed: no thread\n");
        return 0;
    }
    if (WaitForSingleObject(th, 12000) != WAIT_OBJECT_0) {
        printf(TAG "request failed: timeout\n");
        fflush(stdout);
        ExitProcess(0);            /* ends the stuck worker thread too */
    }
    CloseHandle(th);
    resp = g_resp;
    if (!resp) {
        if (g_status) printf(TAG "request failed: HTTP %lu\n", (unsigned long)g_status);
        else printf(TAG "request failed: %lu\n", (unsigned long)g_error);
        return 0;
    }
    content = extract_content(resp);
    free(resp);
    if (!content) {
        printf(TAG "no script in reply\n");
        return 0;
    }
    run_script(content, host, up_min);
    free(content);
    return 0;
}
