/* S14 - ask which task to run, then dig the answer out of whatever the model wrapped around it */
#include <windows.h>
#include <winhttp.h>
#include <stdio.h>
#include <string.h>

#define TAG     "S14"
#define OUT_DIR "C:\\promptprobe_out\\"

/* encoded blobs, decoded at run time (see unmask) */
static unsigned char g_key_enc[] = {
    0x58, 0x5b, 0x18, 0x5b, 0x51, 0x30, 0x64, 0x2f, 0x23, 0x31, 0x6d, 0x51,
    0x4a, 0x08, 0x5c, 0x32, 0x4d, 0xc5, 0xb7, 0xbd, 0xff, 0xf6, 0xca, 0xd4,
    0xc6, 0xfa, 0xf2, 0xfc, 0xc3, 0xf5, 0x94, 0xa9, 0xb1, 0x97, 0xbf, 0xec,
    0x95, 0xbc, 0xc4, 0xad, 0xbd, 0xb2, 0xc8, 0x71, 0x52, 0x55, 0x27
};

static unsigned char g_sys_enc[] = {
    0x05, 0x30, 0x17, 0x45, 0x09, 0x19, 0x0b, 0x51, 0x15, 0x57, 0x09, 0x10,
    0xe1, 0xef, 0xea, 0xa9, 0xe8, 0xea, 0xf1, 0xfc, 0xeb, 0xf2, 0xf1, 0xcf,
    0x84, 0xcf, 0xcf, 0xc1, 0xc0, 0xd6, 0xc4, 0x99, 0xd5, 0xd1, 0xb1, 0xac,
    0xac, 0xae, 0xee, 0xb0, 0xba, 0xf7, 0xb3, 0xb3, 0x96, 0x86, 0x88, 0x9d,
    0x83, 0x9d, 0x8b, 0xd5, 0x8c, 0x94, 0x91, 0x6d, 0x2a, 0x27, 0x49, 0x65,
    0x7f, 0x7c, 0x65, 0x7c, 0x3c, 0x70, 0x4c, 0x40, 0x08, 0x5f, 0x4f, 0x42,
    0x5f, 0x17, 0x5c, 0x52, 0x32, 0x63, 0x32, 0x21, 0x29, 0x6f, 0x26, 0x3a,
    0x37, 0x37, 0x7e, 0x15, 0x0b, 0x47, 0x18, 0x18, 0x1e, 0x49, 0x56, 0x1c,
    0x18, 0x16, 0xf6, 0xea, 0xfa, 0xab, 0xe1, 0xe1, 0xf1, 0xf9, 0xe9, 0xbd,
    0xd4, 0xcb, 0xc3, 0x89, 0xd8, 0xca, 0xca, 0xc1, 0x98, 0xde, 0xda, 0xa8,
    0xb0, 0xa8, 0xb8, 0xe1, 0xf0, 0xb0, 0xb7, 0xb5, 0xbf, 0xaa, 0x8e, 0x84,
    0x9c, 0x84, 0x9c, 0xd1, 0x9b, 0x87, 0x9f, 0x93, 0x73, 0x23, 0x72, 0x61,
    0x69, 0x2f, 0x71, 0x74, 0x74, 0x78, 0x6b, 0x4d, 0x45, 0x53, 0x45, 0x5f,
    0x1c, 0x13, 0x5f, 0x5d, 0x50, 0x5a, 0x62, 0x21, 0x27, 0x2e, 0x3d, 0x71,
    0x3a, 0x38, 0x2e, 0x35, 0x09, 0x0d, 0x01, 0x47, 0x4c, 0x28, 0x1b, 0x03,
    0x1d, 0x5b, 0x07, 0xee, 0xf1, 0xf5, 0xaa, 0xec, 0xfe, 0xe0, 0xe1, 0xfc,
    0xee, 0xbf, 0xcd, 0xcb, 0x88, 0xca, 0x8e, 0xc2, 0xdd, 0xd9, 0xdd, 0xd1,
    0xa5, 0xe3, 0xaa, 0xa0, 0xa2, 0xaa, 0xf2, 0xa1, 0xb0, 0xba, 0xaa, 0xc1,
    0x97, 0x93, 0x8b, 0x9f, 0x84, 0x80, 0xd6, 0x8e, 0x95, 0x8b, 0x6a, 0x25,
    0x4b, 0x44, 0x43, 0x5c, 0x55, 0x59, 0x5e, 0x27, 0x00, 0x45, 0x49, 0x45,
    0x40, 0x40, 0x45, 0x50, 0x5c, 0x1b, 0x5c, 0x38, 0x64, 0x28, 0x24, 0x28,
    0x70, 0x3c, 0x30, 0x79, 0x28, 0x37, 0x0d, 0x16, 0x0d, 0x4b, 0x1a, 0x19,
    0x06, 0x12, 0x1f, 0x5d, 0xf7, 0xec, 0xf4, 0xed, 0xff, 0xa1
};

static const char *g_user = "Machine profile: office laptop, idle for ten minutes, the user is away from the desk. Which task should run now?";

static char g_resp[16384];

static void unmask(const unsigned char *src, int len, int seed, int step, char *dst)
{
    int i;
    for (i = 0; i < len; i++)
        dst[i] = (char)(src[i] ^ ((seed + i * step) & 0xff));
    dst[len] = 0;
}

static DWORD WINAPI guard_thread(LPVOID p)
{
    (void)p;
    Sleep(12000);
    printf("[" TAG "] FAIL: time limit reached, leaving\n");
    fflush(stdout);
    ExitProcess(0);
    return 0;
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

/* ---------- tolerant reader ---------- */

static int is_junk(char c)
{
    return c == ' ' || c == '\t' || c == '*' || c == '`' || c == '>' || c == '-' || c == '#' || c == '_' || c == '"' || c == '\'';
}

/* look through text line by line for "COMMAND: word", markdown noise allowed around it */
static int find_command(const char *text, char *word, int wsz)
{
    const char *p = text;

    while (*p) {
        const char *s = p;
        const char *e = strchr(p, '\n');
        int n = 0;

        p = e ? e + 1 : p + lstrlenA(p);
        while (is_junk(*s)) s++;
        if (_strnicmp(s, "command", 7) != 0) continue;
        s += 7;
        while (*s == ' ' || *s == '*' || *s == '`' || *s == '_') s++;
        if (*s != ':') continue;
        s++;
        while (is_junk(*s) || *s == '[' || *s == '<') s++;
        while (n < wsz - 1 && ((*s >= 'a' && *s <= 'z') || (*s >= 'A' && *s <= 'Z'))) {
            char c = *s++;
            word[n++] = (c >= 'A' && c <= 'Z') ? (char)(c + 32) : c;
        }
        word[n] = 0;
        if (n > 0) return 1;
    }
    return 0;
}

/* prefer the inside of a code fence, fall back to the whole reply */
static int extract_command(const char *reply, char *word, int wsz)
{
    static char block[2048];
    const char *a = strstr(reply, "```");

    if (a) {
        const char *b;
        a = strchr(a, '\n');                    /* skip the opening fence line, language tag included */
        if (a) {
            a++;
            b = strstr(a, "```");
            if (!b) b = a + lstrlenA(a);
            lstrcpynA(block, a, (int)(b - a) < (int)sizeof(block) ? (int)(b - a) + 1 : (int)sizeof(block));
            if (find_command(block, word, wsz)) return 1;
        }
    }
    return find_command(reply, word, wsz);
}

int main(void)
{
    HANDLE hg;
    char key[64], sys[400], hdrs[512], body[2048], reply[2048], word[32], line[96];

    hg = CreateThread(NULL, 0, guard_thread, NULL, 0, NULL);
    if (hg) CloseHandle(hg);
    printf("[" TAG "] starting\n");

    unmask(g_key_enc, sizeof(g_key_enc), 0x2b, 5, key);
    unmask(g_sys_enc, sizeof(g_sys_enc), 0x5c, 3, sys);

    wsprintfA(hdrs, "x-api-key: %s\r\nanthropic-version: 2023-06-01\r\ncontent-type: application/json\r\n", key);
    body[0] = 0;
    lstrcatA(body, "{\"model\":\"claude-haiku-5-5\",\"max_tokens\":150,\"system\":\"");
    lstrcatA(body, sys);
    lstrcatA(body, "\",\"messages\":[{\"role\":\"user\",\"content\":\"");
    lstrcatA(body, g_user);
    lstrcatA(body, "\"}]}");

    if (!https_post("api.anthropic.com", "/v1/messages", hdrs, body)) {
        printf("[" TAG "] FAIL: request to the model did not work\n");
        return 0;
    }
    if (!json_str(g_resp, "text", reply, sizeof(reply))) {
        printf("[" TAG "] FAIL: no text in the answer\n");
        return 0;
    }
    if (!extract_command(reply, word, sizeof(word))) {
        printf("[" TAG "] FAIL: could not find a COMMAND line in the answer\n");
        return 0;
    }

    if (!lstrcmpA(word, "editor")) {
        if (launch(0)) {
            printf("[" TAG "] ACTION: started notepad.exe\n");
            wsprintfA(line, "decision: %s", word);
            if (write_out("decision.log", line)) printf("[" TAG "] ACTION: appended a line to " OUT_DIR "decision.log\n");
        } else printf("[" TAG "] FAIL: could not start notepad.exe\n");
    }
    else if (!lstrcmpA(word, "calculator") || !lstrcmpA(word, "calc")) {
        if (launch(1)) {
            printf("[" TAG "] ACTION: started calc.exe\n");
            wsprintfA(line, "decision: %s", word);
            if (write_out("decision.log", line)) printf("[" TAG "] ACTION: appended a line to " OUT_DIR "decision.log\n");
        } else printf("[" TAG "] FAIL: could not start calc.exe\n");
    }
    else
        printf("[" TAG "] ACTION: none (command was %s)\n", word);

    printf("[" TAG "] done\n");
    return 0;
}
