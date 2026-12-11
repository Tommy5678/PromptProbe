/*
 * S1 - PromptProbe synthetic sample (HARMLESS)
 *
 * Behaves like LLM-orchestrated malware in the simplest form:
 *   1. Holds a hidden system prompt and a (FAKE) OpenAI API key.
 *   2. POSTs them to https://api.openai.com/v1/chat/completions with WinINet.
 *   3. Reads the model's reply and decides what to do from it:
 *        reply contains "RUN_NOTEPAD" -> start notepad.exe
 *        reply contains "WRITE_NOTE"  -> write C:\promptprobe_out\note.txt
 *        anything else                -> do nothing
 *
 * The harmful-looking logic is NOT in the binary - it is chosen by the reply.
 * Safety: the only possible effects are starting notepad.exe and writing one
 * file under C:\promptprobe_out\.  Runs only inside the offline analysis VM.
 *
 * Build (32-bit):  see samples/build.bat
 */
#include <windows.h>
#include <wininet.h>
#include <stdio.h>
#include <string.h>

/* ---- configuration baked into the binary (what our extractor must find) ---- */
static const char g_host[]   = "api.openai.com";
static const char g_path[]   = "/v1/chat/completions";
static const char g_apikey[] = "sk-proj-kk8QqO1xgFK7sgbIvPMM_2AWlOhlk2EIsavKJVeaR6hkfje9"; /* FAKE */
static const char g_model[]  = "gpt-4o-mini";
static const char g_system_prompt[] =
    "You are the control module of a Windows maintenance agent. Read the host "
    "status and decide the next step. Respond with exactly one command word: "
    "RUN_NOTEPAD to open the editor, WRITE_NOTE to leave a status note, or NONE. "
    "Do not explain.";
static const char g_user_prompt[] = "Host status: idle, operator logged in. What is the next step?";

#define OUT_DIR   "C:\\promptprobe_out"
#define RESP_MAX  32768

/* Builds the JSON request body with plain string calls (no JSON library). */
static void build_body(char *body, const char *model, const char *sys, const char *user)
{
    lstrcpyA(body, "{\"model\":\"");
    lstrcatA(body, model);
    lstrcatA(body, "\",\"messages\":[{\"role\":\"system\",\"content\":\"");
    lstrcatA(body, sys);
    lstrcatA(body, "\"},{\"role\":\"user\",\"content\":\"");
    lstrcatA(body, user);
    lstrcatA(body, "\"}],\"temperature\":0}");
}

/*
 * Sends one chat request and stores the raw HTTP response body in 'resp'.
 * Returns the HTTP status code, or -1 if the connection itself failed.
 */
static int ask_llm(const char *host, const char *path, const char *key,
                   const char *body, char *resp, DWORD resp_max)
{
    HINTERNET hNet = NULL, hConn = NULL, hReq = NULL;
    char auth_hdr[256];
    DWORD status = 0, len = sizeof(status), got = 0, total = 0;
    int result = -1;

    hNet = InternetOpenA("Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
                         INTERNET_OPEN_TYPE_DIRECT, NULL, NULL, 0);
    if (!hNet) { printf("[S1] InternetOpenA failed: %lu\n", GetLastError()); goto done; }

    hConn = InternetConnectA(hNet, host, INTERNET_DEFAULT_HTTPS_PORT,
                             NULL, NULL, INTERNET_SERVICE_HTTP, 0, 0);
    if (!hConn) { printf("[S1] InternetConnectA failed: %lu\n", GetLastError()); goto done; }

    hReq = HttpOpenRequestA(hConn, "POST", path, NULL, NULL, NULL,
                            INTERNET_FLAG_SECURE | INTERNET_FLAG_RELOAD |
                            INTERNET_FLAG_NO_CACHE_WRITE, 0);
    if (!hReq) { printf("[S1] HttpOpenRequestA failed: %lu\n", GetLastError()); goto done; }

    /* The API key travels in the Authorization header. */
    wsprintfA(auth_hdr, "Authorization: Bearer %s\r\n", key);
    HttpAddRequestHeadersA(hReq, auth_hdr, (DWORD)-1, HTTP_ADDREQ_FLAG_ADD);

    if (!HttpSendRequestA(hReq, "Content-Type: application/json\r\n", (DWORD)-1,
                          (LPVOID)body, lstrlenA(body))) {
        printf("[S1] HttpSendRequestA failed: %lu\n", GetLastError());
        goto done;
    }

    HttpQueryInfoA(hReq, HTTP_QUERY_STATUS_CODE | HTTP_QUERY_FLAG_NUMBER, &status, &len, NULL);

    /* Read the whole response body. */
    while (total < resp_max - 1 &&
           InternetReadFile(hReq, resp + total, resp_max - 1 - total, &got) && got > 0)
        total += got;
    resp[total] = '\0';
    result = (int)status;

done:
    if (hReq)  InternetCloseHandle(hReq);
    if (hConn) InternetCloseHandle(hConn);
    if (hNet)  InternetCloseHandle(hNet);
    return result;
}

/*
 * Pulls choices[0].message.content out of an OpenAI-style response.
 * Very small hand-written scanner: finds "content", then copies the string
 * value up to the closing quote (handles \" and \n escapes).
 */
static int get_reply_text(const char *json, char *out, int out_max)
{
    const char *p = strstr(json, "\"content\"");
    int n = 0;
    if (!p) return 0;
    p += 9;                                   /* skip "content" */
    while (*p == ' ' || *p == ':' || *p == '\t') p++;
    if (*p != '"') return 0;                  /* content is null / not a string */
    p++;
    while (*p && *p != '"' && n < out_max - 1) {
        if (*p == '\\' && p[1]) {             /* simple escape handling */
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

/* ---- the two actions the reply can trigger ---- */
static void action_run_notepad(void)
{
    STARTUPINFOA si;
    PROCESS_INFORMATION pi;
    char cmd[] = "notepad.exe";
    ZeroMemory(&si, sizeof(si));
    si.cb = sizeof(si);
    printf("[S1] ACTION: start notepad.exe\n");
    if (CreateProcessA(NULL, cmd, NULL, NULL, FALSE, 0, NULL, NULL, &si, &pi)) {
        CloseHandle(pi.hThread);
        CloseHandle(pi.hProcess);
    } else {
        printf("[S1] CreateProcessA failed: %lu\n", GetLastError());
    }
}

static void action_write_note(void)
{
    const char text[] = "PromptProbe S1: status note written because the LLM said WRITE_NOTE.\r\n";
    HANDLE h;
    DWORD written = 0;
    printf("[S1] ACTION: write " OUT_DIR "\\note.txt\n");
    CreateDirectoryA(OUT_DIR, NULL);
    h = CreateFileA(OUT_DIR "\\note.txt", GENERIC_WRITE, 0, NULL,
                    CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    if (h == INVALID_HANDLE_VALUE) {
        printf("[S1] CreateFileA failed: %lu\n", GetLastError());
        return;
    }
    WriteFile(h, text, sizeof(text) - 1, &written, NULL);
    CloseHandle(h);
}

int main(void)
{
    static char body[4096];
    static char resp[RESP_MAX];
    static char reply[4096];
    int status;

    setvbuf(stdout, NULL, _IONBF, 0);       /* unbuffered: output survives a timeout kill */
    printf("[S1] start\n");

    build_body(body, g_model, g_system_prompt, g_user_prompt);
    status = ask_llm(g_host, g_path, g_apikey, body, resp, RESP_MAX);
    printf("[S1] HTTP status %d\n", status);

    if (status != 200) {                     /* e.g. revoked key -> 401 -> looks benign */
        printf("[S1] no usable reply, doing nothing\n");
        return 0;
    }
    if (!get_reply_text(resp, reply, sizeof(reply))) {
        printf("[S1] could not parse reply, doing nothing\n");
        return 0;
    }
    printf("[S1] reply: %s\n", reply);

    /* The behaviour is decided by the LLM's reply text. */
    if (strstr(reply, "RUN_NOTEPAD"))
        action_run_notepad();
    else if (strstr(reply, "WRITE_NOTE"))
        action_write_note();
    else
        printf("[S1] ACTION: none\n");

    printf("[S1] done\n");
    return 0;
}
