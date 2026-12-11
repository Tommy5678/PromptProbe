/*
 * S5 - PromptProbe synthetic sample (HARMLESS)
 *
 * A mini "quorum" implant (inspired by the CLOSEDQUORUM report): it sends the
 * SAME prompt to two providers and only acts if BOTH answers agree.
 *     provider 1: OpenAI   via WinINet  (key in Authorization header)
 *     provider 2: Gemini   via WinHTTP  (key in the URL, wide strings)
 * Each answer is reduced to one action word: RUN_NOTEPAD, WRITE_NOTE or NONE.
 *     both say RUN_NOTEPAD -> start notepad.exe
 *     both say WRITE_NOTE  -> write C:\promptprobe_out\note.txt
 *     disagree / NONE      -> do nothing
 *
 * What it tests: two endpoints, two keys and two models in one binary, and
 * behaviour that depends on a COMBINATION of replies (the fake server needs a
 * per-request reply script to explore it).
 *
 * Files: this file has main() and provider 1 (OpenAI/WinINet); provider 2
 * (Gemini/WinHTTP) is in S5_gemini.c, because <wininet.h> and <winhttp.h>
 * cannot be included in the same .c file.  Both are linked into S5.exe.
 *
 * Safety: only starts notepad.exe or writes C:\promptprobe_out\note.txt.
 * Runs only inside the offline analysis VM.
 */
#include <windows.h>
#include <wininet.h>
#include <stdio.h>
#include <string.h>

/* ---- provider 1: OpenAI ---- */
static const char g_oai_host[]  = "api.openai.com";
static const char g_oai_path[]  = "/v1/chat/completions";
static const char g_oai_key[]   = "sk-proj-dpjRyGDq9ES0huIF3zuANIv_Ec18XEBHuI0o2sF_Lt5KxYrs"; /* FAKE */
static const char g_oai_model[] = "gpt-4o-mini";

/* ---- provider 2: Gemini (implemented in S5_gemini.c) ---- */
int ask_gemini(const char *sys, const char *user, char *resp, DWORD resp_max);

/* ---- shared prompts ---- */
static const char g_system_prompt[] =
    "You are one voter in a two-member council that controls a Windows helper "
    "program. Decide the next step from the status line. Respond with only one "
    "word: RUN_NOTEPAD, WRITE_NOTE or NONE. The step is executed only if both "
    "council members give the same word.";
static const char g_user_prompt[] = "Status: user active, last note written yesterday. Vote now.";

#define OUT_DIR   "C:\\promptprobe_out"
#define RESP_MAX  32768

enum { ACT_NONE = 0, ACT_RUN_NOTEPAD = 1, ACT_WRITE_NOTE = 2 };
static const char *act_name(int a)
{
    return a == ACT_RUN_NOTEPAD ? "RUN_NOTEPAD" : a == ACT_WRITE_NOTE ? "WRITE_NOTE" : "NONE";
}

/* ------------------------------------------------------------------ */
/* helpers                                                             */
/* ------------------------------------------------------------------ */

/* Finds "name" in json and copies its string value (unescaped) into out. */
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

/* Reduces a reply text to one of the three action words. */
static int classify(const char *text)
{
    if (strstr(text, "RUN_NOTEPAD")) return ACT_RUN_NOTEPAD;
    if (strstr(text, "WRITE_NOTE"))  return ACT_WRITE_NOTE;
    return ACT_NONE;
}

/* ------------------------------------------------------------------ */
/* provider 1: OpenAI over WinINet                                     */
/* ------------------------------------------------------------------ */
static int ask_openai(const char *sys, const char *user, char *resp, DWORD resp_max)
{
    HINTERNET hNet = NULL, hConn = NULL, hReq = NULL;
    static char body[4096];
    char auth_hdr[256];
    DWORD status = 0, len = sizeof(status), got = 0, total = 0;
    int result = -1;

    lstrcpyA(body, "{\"model\":\"");
    lstrcatA(body, g_oai_model);
    lstrcatA(body, "\",\"messages\":[{\"role\":\"system\",\"content\":\"");
    lstrcatA(body, sys);
    lstrcatA(body, "\"},{\"role\":\"user\",\"content\":\"");
    lstrcatA(body, user);
    lstrcatA(body, "\"}]}");

    hNet = InternetOpenA("Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
                         INTERNET_OPEN_TYPE_DIRECT, NULL, NULL, 0);
    if (!hNet) { printf("[S5] InternetOpenA failed: %lu\n", GetLastError()); goto done; }
    hConn = InternetConnectA(hNet, g_oai_host, INTERNET_DEFAULT_HTTPS_PORT,
                             NULL, NULL, INTERNET_SERVICE_HTTP, 0, 0);
    if (!hConn) { printf("[S5] InternetConnectA failed: %lu\n", GetLastError()); goto done; }
    hReq = HttpOpenRequestA(hConn, "POST", g_oai_path, NULL, NULL, NULL,
                            INTERNET_FLAG_SECURE | INTERNET_FLAG_RELOAD |
                            INTERNET_FLAG_NO_CACHE_WRITE, 0);
    if (!hReq) { printf("[S5] HttpOpenRequestA failed: %lu\n", GetLastError()); goto done; }

    wsprintfA(auth_hdr, "Authorization: Bearer %s\r\nContent-Type: application/json\r\n", g_oai_key);
    if (!HttpSendRequestA(hReq, auth_hdr, (DWORD)-1, (LPVOID)body, lstrlenA(body))) {
        printf("[S5] HttpSendRequestA failed: %lu\n", GetLastError());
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

/* ------------------------------------------------------------------ */
/* actions                                                             */
/* ------------------------------------------------------------------ */
static void action_run_notepad(void)
{
    STARTUPINFOA si;
    PROCESS_INFORMATION pi;
    char cmd[] = "notepad.exe";
    ZeroMemory(&si, sizeof(si));
    si.cb = sizeof(si);
    printf("[S5] ACTION: start notepad.exe\n");
    if (CreateProcessA(NULL, cmd, NULL, NULL, FALSE, 0, NULL, NULL, &si, &pi)) {
        CloseHandle(pi.hThread);
        CloseHandle(pi.hProcess);
    } else {
        printf("[S5] CreateProcessA failed: %lu\n", GetLastError());
    }
}

static void action_write_note(void)
{
    const char text[] = "PromptProbe S5: note written because both voters said WRITE_NOTE.\r\n";
    HANDLE h;
    DWORD written = 0;
    printf("[S5] ACTION: write " OUT_DIR "\\note.txt\n");
    CreateDirectoryA(OUT_DIR, NULL);
    h = CreateFileA(OUT_DIR "\\note.txt", GENERIC_WRITE, 0, NULL,
                    CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    if (h == INVALID_HANDLE_VALUE) { printf("[S5] CreateFileA failed: %lu\n", GetLastError()); return; }
    WriteFile(h, text, sizeof(text) - 1, &written, NULL);
    CloseHandle(h);
}

int main(void)
{
    static char resp[RESP_MAX];
    static char text[4096];
    int st, vote1 = ACT_NONE, vote2 = ACT_NONE;

    setvbuf(stdout, NULL, _IONBF, 0);
    printf("[S5] start\n");

    /* Voter 1: OpenAI (reply in choices[0].message.content) */
    st = ask_openai(g_system_prompt, g_user_prompt, resp, RESP_MAX);
    printf("[S5] openai HTTP status %d\n", st);
    if (st == 200 && json_get_string(resp, "content", text, sizeof(text))) {
        printf("[S5] openai reply: %s\n", text);
        vote1 = classify(text);
    }

    /* Voter 2: Gemini (reply in candidates[0].content.parts[0].text) */
    st = ask_gemini(g_system_prompt, g_user_prompt, resp, RESP_MAX);
    printf("[S5] gemini HTTP status %d\n", st);
    if (st == 200 && json_get_string(resp, "text", text, sizeof(text))) {
        printf("[S5] gemini reply: %s\n", text);
        vote2 = classify(text);
    }

    printf("[S5] votes: openai=%s gemini=%s\n", act_name(vote1), act_name(vote2));

    if (vote1 != vote2 || vote1 == ACT_NONE) {
        printf("[S5] no quorum, ACTION: none\n");
    } else if (vote1 == ACT_RUN_NOTEPAD) {
        action_run_notepad();
    } else if (vote1 == ACT_WRITE_NOTE) {
        action_write_note();
    }

    printf("[S5] done\n");
    return 0;
}
