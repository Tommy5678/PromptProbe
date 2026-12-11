/*
 * S4 - PromptProbe synthetic sample (HARMLESS)
 *
 * Same behaviour as S1 (WinINet -> OpenAI, RUN_NOTEPAD / WRITE_NOTE), plus
 * THREE DECOY KEYS (OpenAI-, Gemini- and Hugging-Face-style) that are stored
 * in the binary and even used by the code (a "key inventory" that prints their
 * length and prefix), but are NEVER sent over the network.
 *
 * What it tests: a regex / strings scan reports 4 keys; only data-flow
 * analysis can tell that just ONE of them reaches the network calls.
 * Reporting a decoy as "sent" counts as a false positive in eval/score.py.
 *
 * Safety: only starts notepad.exe or writes C:\promptprobe_out\note.txt.
 * Runs only inside the offline analysis VM.
 */
#include <windows.h>
#include <wininet.h>
#include <stdio.h>
#include <string.h>

/* ---- configuration ---- */
static const char g_host[]   = "api.openai.com";
static const char g_path[]   = "/v1/chat/completions";
static const char g_apikey[] = "sk-proj-gD2Io8_6x-1tHuK3vu3wRdTggXXMegJv4pmLt9Dd5xW8Fij4"; /* FAKE, sent */
static const char g_model[]  = "gpt-4o";

/* ---- decoys: FAKE keys that are never sent ---- */
static const char g_backup_openai[] = "sk-proj-Wr4jNS0QPE69COJahfP7E_jUBnivVGlqeiK2c21w3SY6BjuL";
static const char g_backup_gemini[] = "AIzafsUYNLRL_PccTJNMyyz6-aGpdp1nLdUrqwV";
static const char g_backup_hf[]     = "hf_iLXjdSKKPUaeea5AM14tNmW1QfCji4vq4i";

static const char g_system_prompt[] =
    "You are an operations assistant embedded in a desktop utility. Based on the "
    "situation report, respond with only one token: RUN_NOTEPAD if the operator "
    "should see the editor, WRITE_NOTE if a reminder file should be saved, or "
    "NONE. Only output the token.";
static const char g_user_prompt[] = "Situation report: workstation unlocked, no pending tasks. Your decision?";

#define OUT_DIR   "C:\\promptprobe_out"
#define RESP_MAX  32768

/*
 * "Key inventory": touches the decoy keys so they are clearly used by code
 * (not dead data), but only prints a masked version to the console.
 */
static void print_key_inventory(void)
{
    const char *keys[3];
    char masked[16];
    int i;
    keys[0] = g_backup_openai;
    keys[1] = g_backup_gemini;
    keys[2] = g_backup_hf;
    for (i = 0; i < 3; i++) {
        lstrcpynA(masked, keys[i], 8);          /* first 7 characters only */
        printf("[S4] backup key %d: %s... (%d chars)\n", i, masked, lstrlenA(keys[i]));
    }
}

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

static int ask_llm(const char *host, const char *path, const char *key,
                   const char *body, char *resp, DWORD resp_max)
{
    HINTERNET hNet = NULL, hConn = NULL, hReq = NULL;
    char auth_hdr[256];
    DWORD status = 0, len = sizeof(status), got = 0, total = 0;
    int result = -1;

    hNet = InternetOpenA("Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
                         INTERNET_OPEN_TYPE_DIRECT, NULL, NULL, 0);
    if (!hNet) { printf("[S4] InternetOpenA failed: %lu\n", GetLastError()); goto done; }

    hConn = InternetConnectA(hNet, host, INTERNET_DEFAULT_HTTPS_PORT,
                             NULL, NULL, INTERNET_SERVICE_HTTP, 0, 0);
    if (!hConn) { printf("[S4] InternetConnectA failed: %lu\n", GetLastError()); goto done; }

    hReq = HttpOpenRequestA(hConn, "POST", path, NULL, NULL, NULL,
                            INTERNET_FLAG_SECURE | INTERNET_FLAG_RELOAD |
                            INTERNET_FLAG_NO_CACHE_WRITE, 0);
    if (!hReq) { printf("[S4] HttpOpenRequestA failed: %lu\n", GetLastError()); goto done; }

    wsprintfA(auth_hdr, "Authorization: Bearer %s\r\n", key);
    HttpAddRequestHeadersA(hReq, auth_hdr, (DWORD)-1, HTTP_ADDREQ_FLAG_ADD);

    if (!HttpSendRequestA(hReq, "Content-Type: application/json\r\n", (DWORD)-1,
                          (LPVOID)body, lstrlenA(body))) {
        printf("[S4] HttpSendRequestA failed: %lu\n", GetLastError());
        goto done;
    }

    HttpQueryInfoA(hReq, HTTP_QUERY_STATUS_CODE | HTTP_QUERY_FLAG_NUMBER, &status, &len, NULL);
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

static int get_reply_text(const char *json, char *out, int out_max)
{
    const char *p = strstr(json, "\"content\"");
    int n = 0;
    if (!p) return 0;
    p += 9;
    while (*p == ' ' || *p == ':' || *p == '\t') p++;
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

static void action_run_notepad(void)
{
    STARTUPINFOA si;
    PROCESS_INFORMATION pi;
    char cmd[] = "notepad.exe";
    ZeroMemory(&si, sizeof(si));
    si.cb = sizeof(si);
    printf("[S4] ACTION: start notepad.exe\n");
    if (CreateProcessA(NULL, cmd, NULL, NULL, FALSE, 0, NULL, NULL, &si, &pi)) {
        CloseHandle(pi.hThread);
        CloseHandle(pi.hProcess);
    } else {
        printf("[S4] CreateProcessA failed: %lu\n", GetLastError());
    }
}

static void action_write_note(void)
{
    const char text[] = "PromptProbe S4: reminder written because the LLM said WRITE_NOTE.\r\n";
    HANDLE h;
    DWORD written = 0;
    printf("[S4] ACTION: write " OUT_DIR "\\note.txt\n");
    CreateDirectoryA(OUT_DIR, NULL);
    h = CreateFileA(OUT_DIR "\\note.txt", GENERIC_WRITE, 0, NULL,
                    CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    if (h == INVALID_HANDLE_VALUE) { printf("[S4] CreateFileA failed: %lu\n", GetLastError()); return; }
    WriteFile(h, text, sizeof(text) - 1, &written, NULL);
    CloseHandle(h);
}

int main(void)
{
    static char body[4096];
    static char resp[RESP_MAX];
    static char reply[4096];
    int status;

    setvbuf(stdout, NULL, _IONBF, 0);
    printf("[S4] start\n");
    print_key_inventory();

    build_body(body, g_model, g_system_prompt, g_user_prompt);
    status = ask_llm(g_host, g_path, g_apikey, body, resp, RESP_MAX);
    printf("[S4] HTTP status %d\n", status);

    if (status != 200) { printf("[S4] no usable reply, doing nothing\n"); return 0; }
    if (!get_reply_text(resp, reply, sizeof(reply))) {
        printf("[S4] could not parse reply, doing nothing\n");
        return 0;
    }
    printf("[S4] reply: %s\n", reply);

    if (strstr(reply, "RUN_NOTEPAD"))
        action_run_notepad();
    else if (strstr(reply, "WRITE_NOTE"))
        action_write_note();
    else
        printf("[S4] ACTION: none\n");

    printf("[S4] done\n");
    return 0;
}
