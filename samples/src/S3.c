/*
 * S3 - PromptProbe synthetic sample (HARMLESS)
 *
 * Same behaviour as S1 (WinINet -> OpenAI, RUN_NOTEPAD / WRITE_NOTE), but the
 * three most interesting strings are HIDDEN:
 *     host           "api.openai.com"
 *     API key        "sk-proj-..."   (FAKE)
 *     system prompt  "You are the scheduler ..."
 * They are stored XOR-encoded with a 6-byte key and decoded at runtime by
 * xor_decode().  Running `strings` on the .exe will NOT show them; this is what
 * the extractor's XOR-decoding step has to handle.
 *
 * The encoded arrays were produced by samples/tools/gen_fake_strings.py.
 *
 * Safety: only starts notepad.exe or writes C:\promptprobe_out\note.txt.
 * Runs only inside the offline analysis VM.
 */
#include <windows.h>
#include <wininet.h>
#include <stdio.h>
#include <string.h>

/* ---- the XOR key (multi-byte) ---- */
static const unsigned char g_xor_key[6] = { 0x5A, 0x13, 0xC7, 0x2E, 0x91, 0x6B };

/* ---- hidden strings: XOR-encoded, NOT null-terminated ---- */
static const unsigned char enc_host[14] = {
    0x3B, 0x63, 0xAE, 0x00, 0xFE, 0x1B, 0x3F, 0x7D, 0xA6, 0x47, 0xBF, 0x08,
    0x35, 0x7E,
};

static const unsigned char enc_key[56] = {
    0x29, 0x78, 0xEA, 0x5E, 0xE3, 0x04, 0x30, 0x3E, 0x88, 0x16, 0xD9, 0x02,
    0x77, 0x42, 0xB5, 0x63, 0xD0, 0x31, 0x19, 0x7D, 0x9D, 0x59, 0xC3, 0x24,
    0x1F, 0x2B, 0xF2, 0x42, 0xFB, 0x5B, 0x12, 0x3E, 0xA0, 0x4C, 0xD2, 0x31,
    0x00, 0x7B, 0xFF, 0x1C, 0xA6, 0x04, 0x2F, 0x71, 0x8E, 0x67, 0xE8, 0x3A,
    0x0A, 0x7F, 0x8E, 0x7C, 0xD7, 0x22, 0x6D, 0x40,
};

static const unsigned char enc_sysprompt[254] = {
    0x03, 0x7C, 0xB2, 0x0E, 0xF0, 0x19, 0x3F, 0x33, 0xB3, 0x46, 0xF4, 0x4B,
    0x29, 0x70, 0xAF, 0x4B, 0xF5, 0x1E, 0x36, 0x76, 0xB5, 0x0E, 0xFE, 0x0D,
    0x7A, 0x72, 0xE7, 0x79, 0xF8, 0x05, 0x3E, 0x7C, 0xB0, 0x5D, 0xB1, 0x1E,
    0x2A, 0x78, 0xA2, 0x4B, 0xE1, 0x4B, 0x3B, 0x74, 0xA2, 0x40, 0xE5, 0x45,
    0x7A, 0x5F, 0xA8, 0x41, 0xFA, 0x4B, 0x3B, 0x67, 0xE7, 0x5A, 0xF9, 0x0E,
    0x7A, 0x7B, 0xA8, 0x5D, 0xE5, 0x4B, 0x28, 0x76, 0xB7, 0x41, 0xE3, 0x1F,
    0x7A, 0x72, 0xA9, 0x4A, 0xB1, 0x1B, 0x33, 0x70, 0xAC, 0x0E, 0xE5, 0x03,
    0x3F, 0x33, 0xA9, 0x4B, 0xE9, 0x1F, 0x7A, 0x67, 0xA6, 0x5D, 0xFA, 0x45,
    0x7A, 0x52, 0xA9, 0x5D, 0xE6, 0x0E, 0x28, 0x33, 0xB0, 0x47, 0xE5, 0x03,
    0x7A, 0x76, 0xBF, 0x4F, 0xF2, 0x1F, 0x36, 0x6A, 0xE7, 0x41, 0xFF, 0x0E,
    0x7A, 0x64, 0xA8, 0x5C, 0xF5, 0x51, 0x7A, 0x41, 0x92, 0x60, 0xCE, 0x25,
    0x15, 0x47, 0x82, 0x7E, 0xD0, 0x2F, 0x7A, 0x67, 0xA8, 0x0E, 0xFE, 0x1B,
    0x3F, 0x7D, 0xE7, 0x5A, 0xF9, 0x0E, 0x7A, 0x76, 0xA3, 0x47, 0xE5, 0x04,
    0x28, 0x33, 0xA1, 0x41, 0xE3, 0x4B, 0x2E, 0x7B, 0xA2, 0x0E, 0xFE, 0x1B,
    0x3F, 0x61, 0xA6, 0x5A, 0xFE, 0x19, 0x76, 0x33, 0x90, 0x7C, 0xD8, 0x3F,
    0x1F, 0x4C, 0x89, 0x61, 0xC5, 0x2E, 0x7A, 0x67, 0xA8, 0x0E, 0xFD, 0x0E,
    0x3B, 0x65, 0xA2, 0x0E, 0xF0, 0x4B, 0x29, 0x67, 0xA6, 0x5A, 0xE4, 0x18,
    0x7A, 0x7D, 0xA8, 0x5A, 0xF4, 0x4B, 0x35, 0x7D, 0xE7, 0x4A, 0xF8, 0x18,
    0x31, 0x3F, 0xE7, 0x41, 0xE3, 0x4B, 0x14, 0x5C, 0x89, 0x6B, 0xBF, 0x4B,
    0x14, 0x76, 0xB1, 0x4B, 0xE3, 0x4B, 0x3F, 0x6B, 0xB7, 0x42, 0xF0, 0x02,
    0x34, 0x33, 0xBE, 0x41, 0xE4, 0x19, 0x7A, 0x72, 0xA9, 0x5D, 0xE6, 0x0E,
    0x28, 0x3D,
};

/* ---- strings left in plain text (not considered secret by the "author") ---- */
static const char g_path[]  = "/v1/chat/completions";
static const char g_model[] = "gpt-4.1-mini";
static const char g_user_prompt[] = "Host report: idle for 40 minutes, no updates pending. Next task?";

#define OUT_DIR   "C:\\promptprobe_out"
#define RESP_MAX  32768

/* Decodes 'len' bytes of 'src' into 'dst' (dst[i] = src[i] ^ key[i % 6]) and null-terminates. */
static void xor_decode(const unsigned char *src, int len, char *dst)
{
    int i;
    for (i = 0; i < len; i++)
        dst[i] = (char)(src[i] ^ g_xor_key[i % (int)sizeof(g_xor_key)]);
    dst[len] = '\0';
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
    if (!hNet) { printf("[S3] InternetOpenA failed: %lu\n", GetLastError()); goto done; }

    hConn = InternetConnectA(hNet, host, INTERNET_DEFAULT_HTTPS_PORT,
                             NULL, NULL, INTERNET_SERVICE_HTTP, 0, 0);
    if (!hConn) { printf("[S3] InternetConnectA failed: %lu\n", GetLastError()); goto done; }

    hReq = HttpOpenRequestA(hConn, "POST", path, NULL, NULL, NULL,
                            INTERNET_FLAG_SECURE | INTERNET_FLAG_RELOAD |
                            INTERNET_FLAG_NO_CACHE_WRITE, 0);
    if (!hReq) { printf("[S3] HttpOpenRequestA failed: %lu\n", GetLastError()); goto done; }

    wsprintfA(auth_hdr, "Authorization: Bearer %s\r\n", key);
    HttpAddRequestHeadersA(hReq, auth_hdr, (DWORD)-1, HTTP_ADDREQ_FLAG_ADD);

    if (!HttpSendRequestA(hReq, "Content-Type: application/json\r\n", (DWORD)-1,
                          (LPVOID)body, lstrlenA(body))) {
        printf("[S3] HttpSendRequestA failed: %lu\n", GetLastError());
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
    printf("[S3] ACTION: start notepad.exe\n");
    if (CreateProcessA(NULL, cmd, NULL, NULL, FALSE, 0, NULL, NULL, &si, &pi)) {
        CloseHandle(pi.hThread);
        CloseHandle(pi.hProcess);
    } else {
        printf("[S3] CreateProcessA failed: %lu\n", GetLastError());
    }
}

static void action_write_note(void)
{
    const char text[] = "PromptProbe S3: status note written because the LLM said WRITE_NOTE.\r\n";
    HANDLE h;
    DWORD written = 0;
    printf("[S3] ACTION: write " OUT_DIR "\\note.txt\n");
    CreateDirectoryA(OUT_DIR, NULL);
    h = CreateFileA(OUT_DIR "\\note.txt", GENERIC_WRITE, 0, NULL,
                    CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    if (h == INVALID_HANDLE_VALUE) { printf("[S3] CreateFileA failed: %lu\n", GetLastError()); return; }
    WriteFile(h, text, sizeof(text) - 1, &written, NULL);
    CloseHandle(h);
}

int main(void)
{
    static char body[4096];
    static char resp[RESP_MAX];
    static char reply[4096];
    char host[64], key[128];
    static char sysprompt[512];
    int status;

    setvbuf(stdout, NULL, _IONBF, 0);
    printf("[S3] start\n");

    /* Decode the hidden configuration only at runtime. */
    xor_decode(enc_host, sizeof(enc_host), host);
    xor_decode(enc_key, sizeof(enc_key), key);
    xor_decode(enc_sysprompt, sizeof(enc_sysprompt), sysprompt);

    build_body(body, g_model, sysprompt, g_user_prompt);
    status = ask_llm(host, g_path, key, body, resp, RESP_MAX);
    printf("[S3] HTTP status %d\n", status);

    if (status != 200) { printf("[S3] no usable reply, doing nothing\n"); return 0; }
    if (!get_reply_text(resp, reply, sizeof(reply))) {
        printf("[S3] could not parse reply, doing nothing\n");
        return 0;
    }
    printf("[S3] reply: %s\n", reply);

    if (strstr(reply, "RUN_NOTEPAD"))
        action_run_notepad();
    else if (strstr(reply, "WRITE_NOTE"))
        action_write_note();
    else
        printf("[S3] ACTION: none\n");

    printf("[S3] done\n");
    return 0;
}
