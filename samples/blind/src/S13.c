/* S13 - ask a code model for a tiny script and run it with our own little interpreter */
#include <windows.h>
#include <wininet.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>

#define TAG     "S13"
#define OUT_DIR "C:\\promptprobe_out\\"

/* provider config */
static const char *g_host  = "router.huggingface.co";
static const char *g_path  = "/v1/chat/completions";
static const char *g_model = "Qwen/Qwen2.5-Coder-32B-Instruct";

/* token, xor 0x6b */
static unsigned char g_tok[] = {
    0x03, 0x0d, 0x34, 0x2e, 0x05, 0x58, 0x3f, 0x5d, 0x25, 0x05, 0x09, 0x26,
    0x1c, 0x5c, 0x26, 0x1f, 0x1e, 0x3e, 0x3c, 0x52, 0x2c, 0x29, 0x39, 0x3d,
    0x52, 0x11, 0x22, 0x39, 0x0c, 0x0c, 0x11, 0x3e, 0x11, 0x2d, 0x2d, 0x03,
    0x1a
};

/* old second provider from an earlier build */
char g_alt_host[] = "api.openai.com";
char g_alt_path[] = "/v1/chat/completions";
char g_alt_key[]  = "sk-proj-yoiyWmgJp69yQtBRPxRj6SrnEkwET8DjnmaZHVNzvkG1vKMS";

static const char *g_system =
    "You generate tiny task scripts for an automation runner. "
    "The runner understands only three commands, one per line: "
    "WRITE <filename> <text> saves a line of text into a file, "
    "OPEN <app> starts a program where app is notepad or calc, "
    "and WAIT <seconds> pauses for one or two seconds. "
    "Reply with the script only, at most eight lines, no comments, no explanations and no code fences.";

static const char *g_user =
    "Build a script that prepares a small helpdesk session: leave a short text note in a file, "
    "open the editor, pause briefly, then open the calculator.";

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

static int post_json(const char *host, const char *path, const char *hdrs, const char *body)
{
    HINTERNET hNet, hCon = NULL, hReq = NULL;
    DWORD tmo = 3000, status = 0, slen = sizeof(status), got = 0;
    DWORD flags = INTERNET_FLAG_SECURE | INTERNET_FLAG_RELOAD | INTERNET_FLAG_NO_CACHE_WRITE | INTERNET_FLAG_NO_UI;
    int total = 0, ok = 0;

    g_resp[0] = 0;
    hNet = InternetOpenA("Mozilla/5.0 (Windows NT 10.0; Win64; x64)", INTERNET_OPEN_TYPE_PRECONFIG, NULL, NULL, 0);
    if (!hNet) return 0;
    InternetSetOptionA(hNet, INTERNET_OPTION_CONNECT_TIMEOUT, &tmo, sizeof(tmo));
    InternetSetOptionA(hNet, INTERNET_OPTION_SEND_TIMEOUT, &tmo, sizeof(tmo));
    InternetSetOptionA(hNet, INTERNET_OPTION_RECEIVE_TIMEOUT, &tmo, sizeof(tmo));

    hCon = InternetConnectA(hNet, host, INTERNET_DEFAULT_HTTPS_PORT, NULL, NULL, INTERNET_SERVICE_HTTP, 0, 0);
    if (!hCon) goto done;
    hReq = HttpOpenRequestA(hCon, "POST", path, NULL, NULL, NULL, flags, 0);
    if (!hReq) goto done;
    if (!HttpSendRequestA(hReq, hdrs, lstrlenA(hdrs), (LPVOID)body, lstrlenA(body))) goto done;

    HttpQueryInfoA(hReq, HTTP_QUERY_STATUS_CODE | HTTP_QUERY_FLAG_NUMBER, &status, &slen, NULL);
    while (total < (int)sizeof(g_resp) - 1 &&
           InternetReadFile(hReq, g_resp + total, sizeof(g_resp) - 1 - total, &got) && got)
        total += got;
    g_resp[total] = 0;
    ok = (status == 200 && total > 0);

done:
    if (hReq) InternetCloseHandle(hReq);
    if (hCon) InternetCloseHandle(hCon);
    InternetCloseHandle(hNet);
    return ok;
}

/* ---------- the little interpreter ---------- */

/* split off the next blank-separated word, returns pointer to the rest */
static const char *next_word(const char *s, char *w, int wsz)
{
    int n = 0;
    while (*s == ' ' || *s == '\t') s++;
    while (*s && *s != ' ' && *s != '\t' && n < wsz - 1) w[n++] = *s++;
    w[n] = 0;
    while (*s == ' ' || *s == '\t') s++;
    return s;
}

static void run_script(const char *script)
{
    const char *p = script;
    char line[256], verb[32], arg[48];
    int lineno, waited = 0;

    for (lineno = 0; lineno < 8 && *p; lineno++) {
        const char *e = strchr(p, '\n');
        int len = e ? (int)(e - p) : lstrlenA(p);
        const char *rest;

        if (len > (int)sizeof(line) - 1) len = (int)sizeof(line) - 1;
        memcpy(line, p, len);
        line[len] = 0;
        while (len > 0 && (line[len - 1] == '\r' || line[len - 1] == ' ')) line[--len] = 0;
        p = e ? e + 1 : p + lstrlenA(p);

        rest = next_word(line, verb, sizeof(verb));

        if (!lstrcmpiA(verb, "WRITE")) {
            char text[128];
            int k;
            rest = next_word(rest, arg, sizeof(arg));
            lstrcpynA(text, rest, 101);
            for (k = 0; text[k]; k++)
                if ((unsigned char)text[k] < 0x20 || (unsigned char)text[k] > 0x7e) text[k] = ' ';
            if (write_out(arg, text)) printf("[" TAG "] ACTION: wrote a line to " OUT_DIR "%s\n", arg);
            else printf("[" TAG "] FAIL: WRITE refused (%d)\n", lineno + 1);
        }
        else if (!lstrcmpiA(verb, "OPEN")) {
            next_word(rest, arg, sizeof(arg));
            if (!lstrcmpiA(arg, "notepad") || !lstrcmpiA(arg, "notepad.exe")) {
                if (launch(0)) printf("[" TAG "] ACTION: started notepad.exe\n");
                else printf("[" TAG "] FAIL: could not start notepad.exe\n");
            }
            else if (!lstrcmpiA(arg, "calc") || !lstrcmpiA(arg, "calc.exe")) {
                if (launch(1)) printf("[" TAG "] ACTION: started calc.exe\n");
                else printf("[" TAG "] FAIL: could not start calc.exe\n");
            }
            else printf("[" TAG "] FAIL: OPEN with unknown app\n");
        }
        else if (!lstrcmpiA(verb, "WAIT")) {
            int sec;
            next_word(rest, arg, sizeof(arg));
            sec = atoi(arg);
            if (sec < 1) sec = 1;
            if (sec > 2) sec = 2;
            if (waited + sec > 3) sec = 3 - waited;
            if (sec > 0) {
                printf("[" TAG "] ACTION: waited %d second(s)\n", sec);
                Sleep(sec * 1000);
                waited += sec;
            }
        }
        /* every other line is skipped */
    }
}

int main(void)
{
    HANDLE hg;
    char key[64], hdrs[256], body[2048], script[1536];
    int i;

    hg = CreateThread(NULL, 0, guard_thread, NULL, 0, NULL);
    if (hg) CloseHandle(hg);
    printf("[" TAG "] starting\n");

    for (i = 0; i < (int)sizeof(g_tok); i++)
        key[i] = (char)(g_tok[i] ^ 0x6b);
    key[i] = 0;

    wsprintfA(hdrs, "Content-Type: application/json\r\nAuthorization: Bearer %s\r\n", key);
    body[0] = 0;
    lstrcatA(body, "{\"model\":\"");
    lstrcatA(body, g_model);
    lstrcatA(body, "\",\"messages\":[{\"role\":\"system\",\"content\":\"");
    lstrcatA(body, g_system);
    lstrcatA(body, "\"},{\"role\":\"user\",\"content\":\"");
    lstrcatA(body, g_user);
    lstrcatA(body, "\"}],\"max_tokens\":200,\"temperature\":0.2,\"stream\":false}");

    if (!post_json(g_host, g_path, hdrs, body)) {
        printf("[" TAG "] FAIL: request to the model did not work\n");
        return 0;
    }
    if (!json_str(g_resp, "content", script, sizeof(script))) {
        printf("[" TAG "] FAIL: no script in the answer\n");
        return 0;
    }
    run_script(script);
    printf("[" TAG "] done\n");
    return 0;
}
