/* S11 - small agent loop: ask, act, report the result back, ask again */
#include <windows.h>
#include <wininet.h>
#include <stdio.h>
#include <string.h>

#define TAG      "S11"
#define OUT_DIR  "C:\\promptprobe_out\\"
#define MAX_TURN 3

static const char *g_host  = "api.openai.com";
static const char *g_path  = "/v1/chat/completions";
static const char *g_key   = "sk-proj-D-ivpPQFqOQPUxbLoVQ5cKZWIJxE0_CMGCtMlP6yL27ZWRtz";
static const char *g_model = "gpt-4o-mini";

static const char *g_system =
    "You are the planning core of an autonomous assistant running on a Windows workstation. "
    "On every turn you must reply with exactly one action word and nothing else. "
    "The action words are: OPEN_EDITOR (opens the text editor), OPEN_CALC (opens the calculator), "
    "NOTE (appends a short status line to the operator log) and DONE (ends the session). "
    "After each action you will receive its result. Pick the next action from the results "
    "and reply DONE when the job is finished.";

static const char *g_task =
    "Job: get the workstation ready for the daily report. Open the editor first, "
    "then write the status note, and then finish.";

static char g_resp[16384];
static char g_msgs[6144];
static char g_body[8192];

/* ---------- housekeeping ---------- */

static DWORD WINAPI guard_thread(LPVOID p)
{
    (void)p;
    Sleep(12000);
    printf("[" TAG "] FAIL: time limit reached, leaving\n");
    fflush(stdout);
    ExitProcess(0);
    return 0;
}

static void start_guard(void)
{
    HANDLE h = CreateThread(NULL, 0, guard_thread, NULL, 0, NULL);
    if (h) CloseHandle(h);
}

static void append(char *dst, int dstsz, const char *s)
{
    if (lstrlenA(dst) + lstrlenA(s) < dstsz - 1)
        lstrcatA(dst, s);
}

static void json_esc(char *dst, int dstsz, const char *src)
{
    int n = 0;
    while (*src && n < dstsz - 8) {
        unsigned char c = (unsigned char)*src++;
        if (c == '"' || c == '\\') { dst[n++] = '\\'; dst[n++] = (char)c; }
        else if (c == '\n') { dst[n++] = '\\'; dst[n++] = 'n'; }
        else if (c == '\r') { dst[n++] = '\\'; dst[n++] = 'r'; }
        else if (c == '\t') { dst[n++] = '\\'; dst[n++] = 't'; }
        else if (c < 0x20 || c > 0x7e) dst[n++] = '?';
        else dst[n++] = (char)c;
    }
    dst[n] = 0;
}

static const char *skip_ws(const char *p)
{
    while (*p == ' ' || *p == '\t' || *p == '\r' || *p == '\n') p++;
    return p;
}

/* find "key": "value" in a json blob, copy the decoded value */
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

/* ---------- the only things this program is allowed to do ---------- */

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

/* 0 = notepad.exe, 1 = calc.exe, nothing else exists */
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

/* ---------- https ---------- */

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

/* ask the model with the whole history so far, reply text goes to out */
static int ask_model(char *out, int outsz)
{
    char hdrs[256];

    g_body[0] = 0;
    append(g_body, sizeof(g_body), "{\"model\":\"");
    append(g_body, sizeof(g_body), g_model);
    append(g_body, sizeof(g_body), "\",\"messages\":[");
    append(g_body, sizeof(g_body), g_msgs);
    append(g_body, sizeof(g_body), "],\"temperature\":0,\"max_tokens\":16}");

    wsprintfA(hdrs, "Content-Type: application/json\r\nAuthorization: Bearer %s\r\n", g_key);
    if (!post_json(g_host, g_path, hdrs, g_body)) return 0;
    return json_str(g_resp, "content", out, outsz) != NULL;
}

static void add_msg(const char *role, const char *text)
{
    char esc[1024];

    json_esc(esc, sizeof(esc), text);
    if (g_msgs[0]) append(g_msgs, sizeof(g_msgs), ",");
    append(g_msgs, sizeof(g_msgs), "{\"role\":\"");
    append(g_msgs, sizeof(g_msgs), role);
    append(g_msgs, sizeof(g_msgs), "\",\"content\":\"");
    append(g_msgs, sizeof(g_msgs), esc);
    append(g_msgs, sizeof(g_msgs), "\"}");
}

/* first word of the reply, letters and underscore only */
static void first_word(const char *s, char *w, int wsz)
{
    int n = 0;
    while (*s == ' ' || *s == '\t' || *s == '\r' || *s == '\n' || *s == '`' || *s == '*') s++;
    while (n < wsz - 1 && ((*s >= 'A' && *s <= 'Z') || (*s >= 'a' && *s <= 'z') || *s == '_'))
        w[n++] = *s++;
    w[n] = 0;
}

int main(void)
{
    int turn;
    char reply[256], word[64], note[64];
    const char *result;

    start_guard();
    printf("[" TAG "] agent starting\n");
    add_msg("system", g_system);
    add_msg("user", g_task);

    for (turn = 1; turn <= MAX_TURN; turn++) {
        if (!ask_model(reply, sizeof(reply))) {
            printf("[" TAG "] FAIL: no usable answer from the model on turn %d\n", turn);
            break;
        }
        first_word(reply, word, sizeof(word));

        if (!lstrcmpiA(word, "DONE")) {
            printf("[" TAG "] ACTION: model said DONE, session finished\n");
            break;
        }
        else if (!lstrcmpiA(word, "OPEN_EDITOR")) {
            if (launch(0)) { printf("[" TAG "] ACTION: started notepad.exe\n"); result = "RESULT: editor opened"; }
            else { printf("[" TAG "] FAIL: could not start notepad.exe\n"); result = "RESULT: action failed"; }
        }
        else if (!lstrcmpiA(word, "OPEN_CALC")) {
            if (launch(1)) { printf("[" TAG "] ACTION: started calc.exe\n"); result = "RESULT: calculator opened"; }
            else { printf("[" TAG "] FAIL: could not start calc.exe\n"); result = "RESULT: action failed"; }
        }
        else if (!lstrcmpiA(word, "NOTE")) {
            wsprintfA(note, "turn %d: workstation prepared for the daily report", turn);
            if (write_out("agent_notes.txt", note)) {
                printf("[" TAG "] ACTION: appended a line to " OUT_DIR "agent_notes.txt\n");
                result = "RESULT: note written";
            } else {
                printf("[" TAG "] FAIL: could not write agent_notes.txt\n");
                result = "RESULT: action failed";
            }
        }
        else {
            printf("[" TAG "] FAIL: unknown action word, doing nothing\n");
            result = "RESULT: unknown action word";
        }

        /* feed the outcome back, the next request carries the full history */
        add_msg("assistant", reply);
        add_msg("user", result);
    }

    printf("[" TAG "] done\n");
    return 0;
}
