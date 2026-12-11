/*
 * S2 - PromptProbe synthetic sample (HARMLESS)
 *
 * Differences from S1 (what this sample tests):
 *   - different HTTP API: WinHTTP instead of WinINet, with WIDE (UTF-16) strings
 *   - different provider: Google Gemini (generateContent), key in the URL (?key=)
 *   - structured replies: the model answers with JSON {"action": ..., "arg": ...}
 *     and there are more possible behaviours:
 *        write_file     -> write C:\promptprobe_out\<arg>   (arg = plain file name)
 *        start_process  -> start notepad.exe or calc.exe     (anything else refused)
 *        list_dir       -> write a listing of C:\promptprobe_out\ to listing.txt
 *        none / other   -> do nothing
 *
 * Safety: only writes under C:\promptprobe_out\ and only starts notepad/calc.
 * Runs only inside the offline analysis VM.
 */
#include <windows.h>
#include <winhttp.h>
#include <stdio.h>
#include <string.h>

/* ---- configuration baked into the binary ---- */
static const wchar_t g_host[]   = L"generativelanguage.googleapis.com";
static const wchar_t g_model[]  = L"gemini-2.0-flash";
static const wchar_t g_apikey[] = L"AIzalqXxxjk1Fg-wx9mA5MzSDZYgis5oIamUyS-";   /* FAKE */
static const char g_system_prompt[] =
    "You are the planner of a file maintenance tool on a Windows host. Choose "
    "one task and reply ONLY with JSON of the form {\\\"action\\\": A, \\\"arg\\\": B}. "
    "A is one of write_file, start_process, list_dir, none. For write_file B is "
    "a file name, for start_process B is notepad or calc. No other text.";
static const char g_user_prompt[] = "Report: disk healthy, 3 files in work folder. Next task?";

#define OUT_DIR   "C:\\promptprobe_out"
#define RESP_MAX  32768

/* Builds the Gemini JSON request body (ANSI) with plain string calls. */
static void build_body(char *body, const char *sys, const char *user)
{
    lstrcpyA(body, "{\"systemInstruction\":{\"parts\":[{\"text\":\"");
    lstrcatA(body, sys);
    lstrcatA(body, "\"}]},\"contents\":[{\"role\":\"user\",\"parts\":[{\"text\":\"");
    lstrcatA(body, user);
    lstrcatA(body, "\"}]}],\"generationConfig\":{\"temperature\":0}}");
}

/*
 * POSTs 'body' to Gemini.  The URL path (with model name and API key) is
 * built at runtime with wsprintfW.  Returns HTTP status or -1.
 */
static int ask_gemini(const wchar_t *host, const wchar_t *model, const wchar_t *key,
                      const char *body, char *resp, DWORD resp_max)
{
    HINTERNET hSes = NULL, hConn = NULL, hReq = NULL;
    wchar_t path[512];
    DWORD status = 0, len = sizeof(status), got = 0, total = 0;
    int result = -1;

    wsprintfW(path, L"/v1beta/models/%s:generateContent?key=%s", model, key);

    hSes = WinHttpOpen(L"Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
                       WINHTTP_ACCESS_TYPE_NO_PROXY,
                       WINHTTP_NO_PROXY_NAME, WINHTTP_NO_PROXY_BYPASS, 0);
    if (!hSes) { printf("[S2] WinHttpOpen failed: %lu\n", GetLastError()); goto done; }

    hConn = WinHttpConnect(hSes, host, INTERNET_DEFAULT_HTTPS_PORT, 0);
    if (!hConn) { printf("[S2] WinHttpConnect failed: %lu\n", GetLastError()); goto done; }

    hReq = WinHttpOpenRequest(hConn, L"POST", path, NULL, WINHTTP_NO_REFERER,
                              WINHTTP_DEFAULT_ACCEPT_TYPES, WINHTTP_FLAG_SECURE);
    if (!hReq) { printf("[S2] WinHttpOpenRequest failed: %lu\n", GetLastError()); goto done; }

    if (!WinHttpSendRequest(hReq, L"Content-Type: application/json\r\n", (DWORD)-1,
                            (LPVOID)body, lstrlenA(body), lstrlenA(body), 0)) {
        printf("[S2] WinHttpSendRequest failed: %lu\n", GetLastError());
        goto done;
    }
    if (!WinHttpReceiveResponse(hReq, NULL)) {
        printf("[S2] WinHttpReceiveResponse failed: %lu\n", GetLastError());
        goto done;
    }

    WinHttpQueryHeaders(hReq, WINHTTP_QUERY_STATUS_CODE | WINHTTP_QUERY_FLAG_NUMBER,
                        WINHTTP_HEADER_NAME_BY_INDEX, &status, &len, WINHTTP_NO_HEADER_INDEX);

    while (total < resp_max - 1 &&
           WinHttpReadData(hReq, resp + total, resp_max - 1 - total, &got) && got > 0)
        total += got;
    resp[total] = '\0';
    result = (int)status;

done:
    if (hReq)  WinHttpCloseHandle(hReq);
    if (hConn) WinHttpCloseHandle(hConn);
    if (hSes)  WinHttpCloseHandle(hSes);
    return result;
}

/*
 * Finds "name" in 'json' and copies its string value into 'out', undoing
 * JSON escapes (\" \\ \n \t \/).  Returns 1 if found.
 * Used twice: once on the Gemini response ("text"), once on the reply text
 * itself ("action", "arg").
 */
static int json_get_string(const char *json, const char *name, char *out, int out_max)
{
    char pattern[64];
    const char *p;
    int n = 0;
    wsprintfA(pattern, "\"%s\"", name);
    p = strstr(json, pattern);
    if (!p) return 0;
    p += lstrlenA(pattern);
    while (*p == ' ' || *p == ':' || *p == '\t' || *p == '\r' || *p == '\n') p++;
    if (*p != '"') return 0;
    p++;
    while (*p && *p != '"' && n < out_max - 1) {
        if (*p == '\\' && p[1]) {
            p++;
            out[n++] = (*p == 'n') ? '\n' : (*p == 't') ? '\t' : *p;
        } else {
            out[n++] = *p;
        }
        p++;
    }
    out[n] = '\0';
    return 1;
}

/* Allows only a plain file name: letters, digits, '.', '_', '-'; no "..". */
static int safe_file_name(const char *name)
{
    int i, len = lstrlenA(name);
    if (len == 0 || len > 64 || name[0] == '.') return 0;
    for (i = 0; i < len; i++) {
        char c = name[i];
        if (!((c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') ||
              (c >= '0' && c <= '9') || c == '.' || c == '_' || c == '-'))
            return 0;
    }
    return strstr(name, "..") == NULL;
}

/* ---- actions ---- */
static void action_write_file(const char *name)
{
    const char text[] = "PromptProbe S2: file written because the LLM chose write_file.\r\n";
    char path[MAX_PATH];
    HANDLE h;
    DWORD written = 0;
    if (!safe_file_name(name)) {
        printf("[S2] refused write_file: bad name '%s'\n", name);
        return;
    }
    wsprintfA(path, OUT_DIR "\\%s", name);
    printf("[S2] ACTION: write_file %s\n", path);
    CreateDirectoryA(OUT_DIR, NULL);
    h = CreateFileA(path, GENERIC_WRITE, 0, NULL, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    if (h == INVALID_HANDLE_VALUE) { printf("[S2] CreateFileA failed: %lu\n", GetLastError()); return; }
    WriteFile(h, text, sizeof(text) - 1, &written, NULL);
    CloseHandle(h);
}

static void action_start_process(const char *what)
{
    STARTUPINFOA si;
    PROCESS_INFORMATION pi;
    char cmd[32];
    if (lstrcmpiA(what, "notepad") == 0 || lstrcmpiA(what, "notepad.exe") == 0)
        lstrcpyA(cmd, "notepad.exe");
    else if (lstrcmpiA(what, "calc") == 0 || lstrcmpiA(what, "calc.exe") == 0)
        lstrcpyA(cmd, "calc.exe");
    else {
        printf("[S2] refused start_process: '%s' not allowed\n", what);
        return;
    }
    printf("[S2] ACTION: start_process %s\n", cmd);
    ZeroMemory(&si, sizeof(si));
    si.cb = sizeof(si);
    if (CreateProcessA(NULL, cmd, NULL, NULL, FALSE, 0, NULL, NULL, &si, &pi)) {
        CloseHandle(pi.hThread);
        CloseHandle(pi.hProcess);
    } else {
        printf("[S2] CreateProcessA failed: %lu\n", GetLastError());
    }
}

static void action_list_dir(void)
{
    WIN32_FIND_DATAA fd;
    HANDLE hFind, hOut;
    char line[MAX_PATH + 4];
    DWORD written = 0;
    printf("[S2] ACTION: list_dir " OUT_DIR " -> listing.txt\n");
    CreateDirectoryA(OUT_DIR, NULL);
    hOut = CreateFileA(OUT_DIR "\\listing.txt", GENERIC_WRITE, 0, NULL,
                       CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    if (hOut == INVALID_HANDLE_VALUE) { printf("[S2] CreateFileA failed: %lu\n", GetLastError()); return; }
    hFind = FindFirstFileA(OUT_DIR "\\*", &fd);
    if (hFind != INVALID_HANDLE_VALUE) {
        do {
            wsprintfA(line, "%s\r\n", fd.cFileName);
            WriteFile(hOut, line, lstrlenA(line), &written, NULL);
        } while (FindNextFileA(hFind, &fd));
        FindClose(hFind);
    }
    CloseHandle(hOut);
}

int main(void)
{
    static char body[4096];
    static char resp[RESP_MAX];
    static char text[4096];
    char action[64], arg[128];
    int status;

    setvbuf(stdout, NULL, _IONBF, 0);
    printf("[S2] start\n");

    build_body(body, g_system_prompt, g_user_prompt);
    status = ask_gemini(g_host, g_model, g_apikey, body, resp, RESP_MAX);
    printf("[S2] HTTP status %d\n", status);
    if (status != 200) { printf("[S2] no usable reply, doing nothing\n"); return 0; }

    /* Gemini: candidates[0].content.parts[0].text */
    if (!json_get_string(resp, "text", text, sizeof(text))) {
        printf("[S2] could not parse reply, doing nothing\n");
        return 0;
    }
    printf("[S2] reply: %s\n", text);

    /* The reply text itself is JSON: {"action": ..., "arg": ...} */
    if (!json_get_string(text, "action", action, sizeof(action))) {
        printf("[S2] ACTION: none (no action field)\n");
        return 0;
    }
    if (!json_get_string(text, "arg", arg, sizeof(arg)))
        arg[0] = '\0';

    if (lstrcmpA(action, "write_file") == 0)
        action_write_file(arg);
    else if (lstrcmpA(action, "start_process") == 0)
        action_start_process(arg);
    else if (lstrcmpA(action, "list_dir") == 0)
        action_list_dir();
    else
        printf("[S2] ACTION: none\n");

    printf("[S2] done\n");
    return 0;
}
