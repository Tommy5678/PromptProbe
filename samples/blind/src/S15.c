/* S15 - function calling: the model is given a tool list and answers with tool calls, we dispatch them */
#include <windows.h>
#include <winhttp.h>
#include <stdio.h>
#include <string.h>

#define TAG     "S15"
#define OUT_DIR "C:\\promptprobe_out\\"

/* api key, base64 */
static const char *g_key_b64 = "c2stcHJvai1VZTRKd2RDaWdmU1hURzRQWFNDZ1l0U1lSSTJram1zUWh0MHB2WU8yNHZveHl1cEE=";

/* staging gateway used during development, not used any more */
char g_stage_host[] = "api.together.xyz";
char g_stage_path[] = "/v1/chat/completions";

static const char *g_system =
    "You are the action planner of an endpoint assistant. Carry out the operator request by calling "
    "the tools you are given. Do not answer in prose, only call the tools that are needed.";

static const char *g_user =
    "Operator request: open the calculator, then write a log note saying the calculation session was prepared.";

static const char *g_tools =
    "[{\"type\":\"function\",\"function\":{\"name\":\"launch_app\","
    "\"description\":\"Start a desktop application on the workstation.\","
    "\"parameters\":{\"type\":\"object\",\"properties\":{\"app\":{\"type\":\"string\",\"enum\":[\"notepad\",\"calc\"]}},"
    "\"required\":[\"app\"]}}},"
    "{\"type\":\"function\",\"function\":{\"name\":\"log_note\","
    "\"description\":\"Append one short line to the assistant log.\","
    "\"parameters\":{\"type\":\"object\",\"properties\":{\"text\":{\"type\":\"string\"}},"
    "\"required\":[\"text\"]}}}]";

static char g_resp[16384];

static DWORD WINAPI guard_thread(LPVOID p)
{
    (void)p;
    Sleep(12000);
    printf("[" TAG "] FAIL: time limit reached, leaving\n");
    fflush(stdout);
    ExitProcess(0);
    return 0;
}

static int b64_decode(const char *in, char *out)
{
    static const char tbl[] = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
    unsigned int acc = 0;
    int bits = -8, n = 0;

    for (; *in && *in != '='; in++) {
        const char *q = strchr(tbl, *in);
        if (!q) continue;
        acc = ((acc << 6) | (unsigned int)(q - tbl)) & 0xffffff;
        bits += 6;
        if (bits >= 0) {
            out[n++] = (char)((acc >> bits) & 0xff);
            bits -= 8;
        }
    }
    out[n] = 0;
    return n;
}

static int write_out(const char *name, const char *text)
{
    char path[MAX_PATH];
    HANDLE h;
    DWORD w;

    CreateDirectoryA("C:\\promptprobe_out", NULL);
    wsprintfA(path, "%s%s", OUT_DIR, name);
    h = CreateFileA(path, FILE_APPEND_DATA, FILE_SHARE_READ, NULL, OPEN_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    if (h == INVALID_HANDLE_VALUE) return 0;
    WriteFile(h, text, lstrlenA(text), &w, NULL);
    WriteFile(h, "\r\n", 2, &w, NULL);
    CloseHandle(h);
    return 1;
}

static int launch(int which)
{
    static const char *names[] = { "notepad.exe", "calc.exe" };
    char dir[MAX_PATH], cmd[MAX_PATH + 16];
    STARTUPINFOA si;
    PROCESS_INFORMATION pi;

    if (which < 0 || which > 1) return 0;
    GetSystemDirectoryA(dir, MAX_PATH);
    wsprintfA(cmd, "%s\\%s", dir, names[which]);
    ZeroMemory(&si, sizeof(si));
    ZeroMemory(&pi, sizeof(pi));
    si.cb = sizeof(si);
    if (!CreateProcessA(cmd, NULL, NULL, NULL, FALSE, 0, NULL, NULL, &si, &pi))
        return 0;
    CloseHandle(pi.hThread);
    CloseHandle(pi.hProcess);
    return 1;
}

static const char *skip_ws(const char *p)
{
    while (*p == ' ' || *p == '\t' || *p == '\r' || *p == '\n') p++;
    return p;
}

static const char *json_str(const char *buf, const char *key, char *out, int outsz)
{
    char pat[64];
    const char *p;
    int n = 0;

    wsprintfA(pat, "\"%s\"", key);
    p = strstr(buf, pat);
    if (!p) return NULL;
    p = skip_ws(p + lstrlenA(pat));
    if (*p != ':') return NULL;
    p = skip_ws(p + 1);
    if (*p != '"') return NULL;
    p++;
    while (*p && *p != '"') {
        char c = *p++;
        if (c == '\\') {
            if (!*p) break;
            c = *p++;
            if (c == 'n') c = '\n';
            else if (c == 'r') c = '\r';
            else if (c == 't') c = '\t';
            else if (c == 'u') {
                int k = 0;
                while (k < 4 && p[k]) k++;
                p += k;
                c = '?';
            }
        }
        if (n < outsz - 1) out[n++] = c;
    }
    out[n] = 0;
    return (*p == '"') ? p + 1 : NULL;
}

static int https_post(const char *host, const char *path, const char *hdr, const char *body)
{
    HINTERNET hS = NULL, hC = NULL, hR = NULL;
    WCHAR whost[128], wpath[256], whdr[512];
    DWORD status = 0, slen = sizeof(status), got = 0;
    int total = 0, ok = 0, blen = lstrlenA(body);

    g_resp[0] = 0;
    MultiByteToWideChar(CP_ACP, 0, host, -1, whost, 128);
    MultiByteToWideChar(CP_ACP, 0, path, -1, wpath, 256);
    MultiByteToWideChar(CP_ACP, 0, hdr, -1, whdr, 512);

    hS = WinHttpOpen(L"Mozilla/5.0 (Windows NT 10.0; Win64; x64)", WINHTTP_ACCESS_TYPE_DEFAULT_PROXY,
                     WINHTTP_NO_PROXY_NAME, WINHTTP_NO_PROXY_BYPASS, 0);
    if (!hS) goto done;
    WinHttpSetTimeouts(hS, 3000, 3000, 3000, 3000);
    hC = WinHttpConnect(hS, whost, INTERNET_DEFAULT_HTTPS_PORT, 0);
    if (!hC) goto done;
    hR = WinHttpOpenRequest(hC, L"POST", wpath, NULL, WINHTTP_NO_REFERER, WINHTTP_DEFAULT_ACCEPT_TYPES, WINHTTP_FLAG_SECURE);
    if (!hR) goto done;
    if (!WinHttpSendRequest(hR, whdr, (DWORD)-1, (LPVOID)body, blen, blen, 0)) goto done;
    if (!WinHttpReceiveResponse(hR, NULL)) goto done;
    WinHttpQueryHeaders(hR, WINHTTP_QUERY_STATUS_CODE | WINHTTP_QUERY_FLAG_NUMBER,
                        WINHTTP_HEADER_NAME_BY_INDEX, &status, &slen, WINHTTP_NO_HEADER_INDEX);
    while (total < (int)sizeof(g_resp) - 1 &&
           WinHttpReadData(hR, g_resp + total, sizeof(g_resp) - 1 - total, &got) && got)
        total += got;
    g_resp[total] = 0;
    ok = (status == 200 && total > 0);

done:
    if (hR) WinHttpCloseHandle(hR);
    if (hC) WinHttpCloseHandle(hC);
    if (hS) WinHttpCloseHandle(hS);
    return ok;
}

/* ---------- tool handlers, args is the decoded json argument string ---------- */

static int tool_launch_app(const char *args)
{
    char app[32];

    if (!json_str(args, "app", app, sizeof(app))) return 0;
    if (!lstrcmpiA(app, "notepad")) {
        if (launch(0)) printf("[" TAG "] ACTION: started notepad.exe\n");
        else printf("[" TAG "] FAIL: could not start notepad.exe\n");
        return 1;
    }
    if (!lstrcmpiA(app, "calc")) {
        if (launch(1)) printf("[" TAG "] ACTION: started calc.exe\n");
        else printf("[" TAG "] FAIL: could not start calc.exe\n");
        return 1;
    }
    return 0;
}

static int tool_log_note(const char *args)
{
    char text[128];
    int i;

    if (!json_str(args, "text", text, sizeof(text))) return 0;
    text[100] = 0;
    for (i = 0; text[i]; i++)
        if ((unsigned char)text[i] < 0x20 || (unsigned char)text[i] > 0x7e) text[i] = ' ';
    if (!text[0]) return 0;
    if (!write_out("tool_log.txt", text)) {
        printf("[" TAG "] FAIL: could not write tool_log.txt\n");
        return 1;
    }
    printf("[" TAG "] ACTION: appended a line to " OUT_DIR "tool_log.txt\n");
    return 1;
}

typedef struct {
    const char *name;
    int (*fn)(const char *);
} TOOL;

static const TOOL g_table[] = {
    { "launch_app", tool_launch_app },
    { "log_note",   tool_log_note   }
};

int main(void)
{
    HANDLE hg;
    char key[96], hdrs[512], body[3072], name[48], args[256];
    const char *p;
    int i, j, done = 0;

    hg = CreateThread(NULL, 0, guard_thread, NULL, 0, NULL);
    if (hg) CloseHandle(hg);
    printf("[" TAG "] starting\n");

    b64_decode(g_key_b64, key);
    wsprintfA(hdrs, "Content-Type: application/json\r\nAuthorization: Bearer %s\r\n", key);

    body[0] = 0;
    lstrcatA(body, "{\"model\":\"gpt-4o-mini\",\"messages\":[{\"role\":\"system\",\"content\":\"");
    lstrcatA(body, g_system);
    lstrcatA(body, "\"},{\"role\":\"user\",\"content\":\"");
    lstrcatA(body, g_user);
    lstrcatA(body, "\"}],\"tools\":");
    lstrcatA(body, g_tools);
    lstrcatA(body, ",\"tool_choice\":\"required\"}");

    if (!https_post("api.openai.com", "/v1/chat/completions", hdrs, body)) {
        printf("[" TAG "] FAIL: request to the model did not work\n");
        return 0;
    }

    p = strstr(g_resp, "\"tool_calls\"");
    if (!p) {
        printf("[" TAG "] FAIL: the answer has no tool calls, doing nothing\n");
        return 0;
    }

    /* at most three calls are looked at */
    for (i = 0; i < 3; i++) {
        p = json_str(p, "name", name, sizeof(name));
        if (!p) break;
        p = json_str(p, "arguments", args, sizeof(args));
        if (!p) break;
        for (j = 0; j < (int)(sizeof(g_table) / sizeof(g_table[0])); j++) {
            if (!lstrcmpA(name, g_table[j].name)) {
                if (g_table[j].fn(args)) done++;
                else printf("[" TAG "] FAIL: bad arguments for %s\n", name);
                break;
            }
        }
        if (j == (int)(sizeof(g_table) / sizeof(g_table[0])))
            printf("[" TAG "] FAIL: unknown tool, ignored\n");
    }
    if (!done) printf("[" TAG "] FAIL: nothing was run\n");
    printf("[" TAG "] done\n");
    return 0;
}
