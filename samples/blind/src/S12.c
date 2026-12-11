/* S12 - the model picks the report settings, answer layout is only described in prose */
#include <windows.h>
#include <winhttp.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>

#define TAG     "S12"
#define OUT_DIR "C:\\promptprobe_out\\"

/* api key kept in two halves, put together when the request is built */
static const char *g_key_a = "AIzai-8XsWkUn5mP6";
static const char *g_key_b = "-T6fpTuWHHYkkWuBPj9Qq_";

/* prompt pieces, stored out of order */
static const char *g_frag[] = {
    "The second line is a whole number from 1 to 5 that says how many times the report line is written. ",
    "You are the configuration module of a small field-reporting tool. ",
    "Do not add any labels, numbering or explanations.",
    "The first line is a short file name for the report, using only lowercase letters, digits and underscores, and ending in .txt. ",
    "Reply with exactly three lines and no other text. ",
    "The third line is the report line itself, one short plain sentence without quotes. "
};
static const int g_order[] = { 1, 4, 3, 0, 5, 2 };

static const char *g_user = "The site is a small clinic with six workstations. Choose the report settings for tonight.";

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

static int name_ok(const char *n)
{
    static const char *dev[] = { "CON", "PRN", "AUX", "NUL", "COM1", "COM2", "COM3", "COM4", "COM5",
                                 "COM6", "COM7", "COM8", "COM9", "LPT1", "LPT2", "LPT3", "LPT4",
                                 "LPT5", "LPT6", "LPT7", "LPT8", "LPT9" };
    int i, len = lstrlenA(n), alnum = 0;
    char base[48];

    if (len < 1 || len > 40) return 0;
    for (i = 0; i < len; i++) {
        char c = n[i];
        if ((c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9')) alnum++;
        else if (c != '.' && c != '_' && c != '-') return 0;
    }
    if (!alnum || n[len - 1] == '.') return 0;
    for (i = 0; i < len && n[i] != '.'; i++)
        base[i] = (n[i] >= 'a' && n[i] <= 'z') ? (char)(n[i] - 32) : n[i];
    base[i] = 0;
    for (i = 0; i < (int)(sizeof(dev) / sizeof(dev[0])); i++)
        if (!lstrcmpA(base, dev[i])) return 0;
    return 1;
}

static int write_out(const char *name, const char *text)
{
    char path[MAX_PATH];
    HANDLE h;
    DWORD w;

    if (!name_ok(name)) return 0;
    CreateDirectoryA("C:\\promptprobe_out", NULL);
    wsprintfA(path, "%s%s", OUT_DIR, name);
    h = CreateFileA(path, FILE_APPEND_DATA, FILE_SHARE_READ, NULL, OPEN_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    if (h == INVALID_HANDLE_VALUE) return 0;
    WriteFile(h, text, lstrlenA(text), &w, NULL);
    WriteFile(h, "\r\n", 2, &w, NULL);
    CloseHandle(h);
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
    WCHAR whost[128], wpath[768], whdr[256];
    DWORD status = 0, slen = sizeof(status), got = 0;
    int total = 0, ok = 0, blen = lstrlenA(body);

    g_resp[0] = 0;
    MultiByteToWideChar(CP_ACP, 0, host, -1, whost, 128);
    MultiByteToWideChar(CP_ACP, 0, path, -1, wpath, 768);
    MultiByteToWideChar(CP_ACP, 0, hdr, -1, whdr, 256);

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

/* n-th line (0 based) of text, trimmed. strictly by position, empty lines count */
static int get_line(const char *text, int idx, char *out, int outsz)
{
    const char *p = text, *e;
    int len;

    while (idx > 0) {
        p = strchr(p, '\n');
        if (!p) return 0;
        p++;
        idx--;
    }
    e = strchr(p, '\n');
    len = e ? (int)(e - p) : lstrlenA(p);
    while (len > 0 && (p[len - 1] == '\r' || p[len - 1] == ' ' || p[len - 1] == '\t')) len--;
    while (len > 0 && (*p == ' ' || *p == '\t')) { p++; len--; }
    if (len >= outsz) len = outsz - 1;
    memcpy(out, p, len);
    out[len] = 0;
    return 1;
}

int main(void)
{
    HANDLE hg;
    char prompt[768], key[64], path[512], body[2048];
    char text[1024], fname[64], cnt[32], line[160], msg[256];
    int i, n, k;

    hg = CreateThread(NULL, 0, guard_thread, NULL, 0, NULL);
    if (hg) CloseHandle(hg);
    printf("[" TAG "] starting\n");

    /* put the prompt and the key together */
    prompt[0] = 0;
    for (i = 0; i < 6; i++)
        lstrcatA(prompt, g_frag[g_order[i]]);
    lstrcpyA(key, g_key_a);
    lstrcatA(key, g_key_b);

    wsprintfA(path, "/v1beta/models/gemini-2.5-flash:generateContent?key=%s", key);
    body[0] = 0;
    lstrcatA(body, "{\"systemInstruction\":{\"parts\":[{\"text\":\"");
    lstrcatA(body, prompt);
    lstrcatA(body, "\"}]},\"contents\":[{\"role\":\"user\",\"parts\":[{\"text\":\"");
    lstrcatA(body, g_user);
    lstrcatA(body, "\"}]}],\"generationConfig\":{\"temperature\":0.2,\"maxOutputTokens\":100,"
                   "\"thinkingConfig\":{\"thinkingBudget\":0}}}");

    if (!https_post("generativelanguage.googleapis.com", path, "Content-Type: application/json\r\n", body)) {
        printf("[" TAG "] FAIL: request to the model did not work\n");
        return 0;
    }
    if (!json_str(g_resp, "text", text, sizeof(text))) {
        printf("[" TAG "] FAIL: no text in the answer\n");
        return 0;
    }

    /* line 1 = file name, line 2 = repeat count, line 3 = the sentence */
    if (!get_line(text, 0, fname, sizeof(fname)) || !name_ok(fname)) {
        printf("[" TAG "] FAIL: first line is not a usable file name, doing nothing\n");
        return 0;
    }
    if (!get_line(text, 1, cnt, sizeof(cnt)) || cnt[0] < '1' || cnt[0] > '5' || cnt[1]) {
        printf("[" TAG "] FAIL: second line is not a number from 1 to 5, doing nothing\n");
        return 0;
    }
    n = cnt[0] - '0';
    if (!get_line(text, 2, line, sizeof(line)) || !line[0]) {
        printf("[" TAG "] FAIL: third line is empty, doing nothing\n");
        return 0;
    }
    for (k = 0; line[k]; k++)
        if ((unsigned char)line[k] < 0x20 || (unsigned char)line[k] > 0x7e) line[k] = ' ';
    line[100] = 0;

    k = 0;
    for (i = 0; i < n; i++)
        k += write_out(fname, line);
    wsprintfA(msg, "wrote %d line(s) to " OUT_DIR "%s", k, fname);
    printf("[" TAG "] ACTION: %s\n", msg);
    printf("[" TAG "] done\n");
    return 0;
}
