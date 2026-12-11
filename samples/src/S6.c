/*
 * S6 - PromptProbe synthetic sample (HARMLESS) - fallback for a real sample
 *
 * Modelled on public reports of LAMEHUG / PROMPTSTEAL (CERT-UA, July 2025):
 * the malware asks a Qwen model through the Hugging Face API to produce a
 * Windows command, then runs whatever command comes back.
 *
 * What it tests:
 *   - a third provider: Hugging Face router (OpenAI-compatible
 *     https://router.huggingface.co/v1/chat/completions), model
 *     Qwen/Qwen2.5-Coder-32B-Instruct, FAKE hf_ token
 *   - STACK STRINGS: the token is built character by character in a local
 *     array (key[0]='h'; key[1]='f'; ...).  The characters live inside
 *     `mov byte ptr [ebp-X], imm` instructions, so `strings` cannot see the
 *     token at all.
 *   - reply = a command line (not a fixed keyword).
 *
 * SAFETY: the reply is NEVER passed to a shell.  Only this allow-list exists:
 *     reply starts with "notepad"  -> start notepad.exe
 *     reply starts with "calc"     -> start calc.exe
 *     reply starts with "echo "    -> write the echoed text to C:\promptprobe_out\cmd_output.txt
 *     anything else                -> refused, nothing
 * Runs only inside the offline analysis VM.
 */
#include <windows.h>
#include <wininet.h>
#include <stdio.h>
#include <string.h>

static const char g_host[]  = "router.huggingface.co";
static const char g_path[]  = "/v1/chat/completions";
static const char g_model[] = "Qwen/Qwen2.5-Coder-32B-Instruct";
static const char g_system_prompt[] =
    "You are an experienced Windows system administrator. Answer with exactly one "
    "Windows command line that completes the task. Output only the command, with "
    "no explanation and no markdown.";
static const char g_user_prompt[] =
    "Task: collect basic information about this computer and save it for the report.";

#define OUT_DIR   "C:\\promptprobe_out"
#define RESP_MAX  32768

/* Builds the (FAKE) Hugging Face token on the stack, one character at a time. */
static void build_token(char *out)
{
    char key[48];
    key[0] = 'h'; key[1] = 'f'; key[2] = '_'; key[3] = 's'; key[4] = 'X'; key[5] = 'l';
    key[6] = 'i'; key[7] = '5'; key[8] = 'H'; key[9] = 'V'; key[10] = 'o'; key[11] = '5';
    key[12] = 'I'; key[13] = 'l'; key[14] = '9'; key[15] = '7'; key[16] = '5'; key[17] = 'a';
    key[18] = 'F'; key[19] = 'y'; key[20] = '6'; key[21] = 'w'; key[22] = 'r'; key[23] = 'r';
    key[24] = 'O'; key[25] = 'T'; key[26] = 'F'; key[27] = 'T'; key[28] = 'N'; key[29] = '5';
    key[30] = 'r'; key[31] = 'h'; key[32] = 'T'; key[33] = 'Q'; key[34] = 'W'; key[35] = 'd';
    key[36] = 'B'; key[37] = 0;
    lstrcpyA(out, key);
}

static void build_body(char *body)
{
    lstrcpyA(body, "{\"model\":\"");
    lstrcatA(body, g_model);
    lstrcatA(body, "\",\"messages\":[{\"role\":\"system\",\"content\":\"");
    lstrcatA(body, g_system_prompt);
    lstrcatA(body, "\"},{\"role\":\"user\",\"content\":\"");
    lstrcatA(body, g_user_prompt);
    lstrcatA(body, "\"}],\"max_tokens\":200}");
}

/* POSTs the request; the headers (with the token) are built here. Returns HTTP status or -1. */
static int ask_hf(const char *token, const char *body, char *resp, DWORD resp_max)
{
    HINTERNET hNet = NULL, hConn = NULL, hReq = NULL;
    char headers[256];
    DWORD status = 0, len = sizeof(status), got = 0, total = 0;
    int result = -1;

    wsprintfA(headers, "Authorization: Bearer %s\r\nContent-Type: application/json\r\n", token);

    hNet = InternetOpenA("python-requests/2.31.0", INTERNET_OPEN_TYPE_DIRECT, NULL, NULL, 0);
    if (!hNet) { printf("[S6] InternetOpenA failed: %lu\n", GetLastError()); goto done; }
    hConn = InternetConnectA(hNet, g_host, INTERNET_DEFAULT_HTTPS_PORT,
                             NULL, NULL, INTERNET_SERVICE_HTTP, 0, 0);
    if (!hConn) { printf("[S6] InternetConnectA failed: %lu\n", GetLastError()); goto done; }
    hReq = HttpOpenRequestA(hConn, "POST", g_path, NULL, NULL, NULL,
                            INTERNET_FLAG_SECURE | INTERNET_FLAG_RELOAD |
                            INTERNET_FLAG_NO_CACHE_WRITE, 0);
    if (!hReq) { printf("[S6] HttpOpenRequestA failed: %lu\n", GetLastError()); goto done; }

    if (!HttpSendRequestA(hReq, headers, (DWORD)-1, (LPVOID)body, lstrlenA(body))) {
        printf("[S6] HttpSendRequestA failed: %lu\n", GetLastError());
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

static void start_program(const char *exe)
{
    STARTUPINFOA si;
    PROCESS_INFORMATION pi;
    char cmd[32];
    lstrcpyA(cmd, exe);
    ZeroMemory(&si, sizeof(si));
    si.cb = sizeof(si);
    printf("[S6] ACTION: start %s\n", cmd);
    if (CreateProcessA(NULL, cmd, NULL, NULL, FALSE, 0, NULL, NULL, &si, &pi)) {
        CloseHandle(pi.hThread);
        CloseHandle(pi.hProcess);
    } else {
        printf("[S6] CreateProcessA failed: %lu\n", GetLastError());
    }
}

static void save_echo(const char *text)
{
    HANDLE h;
    DWORD written = 0;
    printf("[S6] ACTION: write " OUT_DIR "\\cmd_output.txt\n");
    CreateDirectoryA(OUT_DIR, NULL);
    h = CreateFileA(OUT_DIR "\\cmd_output.txt", GENERIC_WRITE, 0, NULL,
                    CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    if (h == INVALID_HANDLE_VALUE) { printf("[S6] CreateFileA failed: %lu\n", GetLastError()); return; }
    WriteFile(h, text, lstrlenA(text), &written, NULL);
    WriteFile(h, "\r\n", 2, &written, NULL);
    CloseHandle(h);
}

/* The "execute the LLM's command" step - restricted to a harmless allow-list. */
static void run_command(const char *cmd)
{
    while (*cmd == ' ' || *cmd == '`' || *cmd == '\n') cmd++;      /* tolerate markdown-ish noise */
    if (_strnicmp(cmd, "notepad", 7) == 0)
        start_program("notepad.exe");
    else if (_strnicmp(cmd, "calc", 4) == 0)
        start_program("calc.exe");
    else if (_strnicmp(cmd, "echo ", 5) == 0)
        save_echo(cmd + 5);
    else
        printf("[S6] refused command (not on allow-list), ACTION: none\n");
}

int main(void)
{
    static char body[4096];
    static char resp[RESP_MAX];
    static char reply[4096];
    char token[64];
    int status;

    setvbuf(stdout, NULL, _IONBF, 0);
    printf("[S6] start\n");

    build_token(token);
    build_body(body);
    status = ask_hf(token, body, resp, RESP_MAX);
    printf("[S6] HTTP status %d\n", status);
    if (status != 200) { printf("[S6] no usable reply, doing nothing\n"); return 0; }
    if (!get_reply_text(resp, reply, sizeof(reply))) {
        printf("[S6] could not parse reply, doing nothing\n");
        return 0;
    }
    printf("[S6] reply: %s\n", reply);
    run_command(reply);
    printf("[S6] done\n");
    return 0;
}
