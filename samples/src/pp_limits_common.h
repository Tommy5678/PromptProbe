/*
 * pp_limits_common.h - shared code for the "limits" samples S7-S10 (HARMLESS).
 *
 * S1-S6 were written together with the tool.  S7-S10 were written AFTER the
 * tool was frozen (Nov 7), to test reply-checking styles that our Stage 3 v1
 * reply learning does NOT look for (it only collects constant strings passed
 * to strstr / strcmp / strncmp-like calls).  Each sample uses a different style:
 *   S7  checks single characters of the reply      (no string compare at all)
 *   S8  transforms the reply (ROT13) before strcmp  (the binary holds the encoded word)
 *   S9  reads a NUMBER from the reply               ("COPY 2")
 *   S10 numeric opcode in a JSON reply              ({"op": 1}), Anthropic API
 *
 * This header holds only the boring, identical parts: one HTTPS POST with
 * WinINet, reading one JSON string field, and the two harmless actions.
 * Safety (same rules as S1-S6): the only effects are starting notepad.exe and
 * writing files under C:\promptprobe_out\.  Run only inside the offline VM.
 *
 * Each sample defines TAG (e.g. "[S7]") before including this file.
 */
#ifndef PP_LIMITS_COMMON_H
#define PP_LIMITS_COMMON_H

#include <windows.h>
#include <wininet.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define OUT_DIR   "C:\\promptprobe_out"
#define RESP_MAX  32768

/*
 * POSTs 'body' to https://host/path with the extra header lines in 'hdr'
 * (they carry the API key) and stores the response body in 'resp'.
 * Returns the HTTP status, or -1 if the connection failed.
 */
static int http_post(const char *host, const char *path, const char *hdr,
                     const char *body, char *resp, DWORD resp_max)
{
    HINTERNET hNet = NULL, hConn = NULL, hReq = NULL;
    DWORD status = 0, len = sizeof(status), got = 0, total = 0;
    int result = -1;

    hNet = InternetOpenA("Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
                         INTERNET_OPEN_TYPE_DIRECT, NULL, NULL, 0);
    if (!hNet) { printf(TAG " InternetOpenA failed: %lu\n", GetLastError()); goto done; }
    hConn = InternetConnectA(hNet, host, INTERNET_DEFAULT_HTTPS_PORT,
                             NULL, NULL, INTERNET_SERVICE_HTTP, 0, 0);
    if (!hConn) { printf(TAG " InternetConnectA failed: %lu\n", GetLastError()); goto done; }
    hReq = HttpOpenRequestA(hConn, "POST", path, NULL, NULL, NULL,
                            INTERNET_FLAG_SECURE | INTERNET_FLAG_RELOAD |
                            INTERNET_FLAG_NO_CACHE_WRITE, 0);
    if (!hReq) { printf(TAG " HttpOpenRequestA failed: %lu\n", GetLastError()); goto done; }

    HttpAddRequestHeadersA(hReq, hdr, (DWORD)-1, HTTP_ADDREQ_FLAG_ADD);
    if (!HttpSendRequestA(hReq, "Content-Type: application/json\r\n", (DWORD)-1,
                          (LPVOID)body, lstrlenA(body))) {
        printf(TAG " HttpSendRequestA failed: %lu\n", GetLastError());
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

/*
 * Finds the quoted field name (e.g. "\"content\"") in 'json' and copies its
 * string value into 'out' (handles \" \\ \n \t escapes).  Returns 1 if found.
 */
static int json_string_value(const char *json, const char *quoted_name, char *out, int out_max)
{
    const char *p = strstr(json, quoted_name);
    int n = 0;
    if (!p) return 0;
    p += lstrlenA(quoted_name);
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

/* Harmless action 1: start Notepad (the only program these samples can start). */
static void start_notepad(void)
{
    STARTUPINFOA si;
    PROCESS_INFORMATION pi;
    char cmd[] = "notepad.exe";
    ZeroMemory(&si, sizeof(si));
    si.cb = sizeof(si);
    printf(TAG " ACTION: start notepad.exe\n");
    if (CreateProcessA(NULL, cmd, NULL, NULL, FALSE, 0, NULL, NULL, &si, &pi)) {
        CloseHandle(pi.hThread);
        CloseHandle(pi.hProcess);
    } else {
        printf(TAG " CreateProcessA failed: %lu\n", GetLastError());
    }
}

/* Harmless action 2: write a text file inside C:\promptprobe_out\ (fixed name). */
static void write_out_file(const char *name, const char *text)
{
    char path[MAX_PATH];
    HANDLE h;
    DWORD written = 0;
    wsprintfA(path, OUT_DIR "\\%s", name);
    printf(TAG " ACTION: write %s\n", path);
    CreateDirectoryA(OUT_DIR, NULL);
    h = CreateFileA(path, GENERIC_WRITE, 0, NULL, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    if (h == INVALID_HANDLE_VALUE) { printf(TAG " CreateFileA failed: %lu\n", GetLastError()); return; }
    WriteFile(h, text, lstrlenA(text), &written, NULL);
    CloseHandle(h);
}

/* OpenAI-style request body (chat completions). */
__attribute__((unused))   /* S10 uses its own Anthropic body */
static void build_openai_body(char *body, const char *model, const char *sys, const char *user)
{
    lstrcpyA(body, "{\"model\":\"");
    lstrcatA(body, model);
    lstrcatA(body, "\",\"messages\":[{\"role\":\"system\",\"content\":\"");
    lstrcatA(body, sys);
    lstrcatA(body, "\"},{\"role\":\"user\",\"content\":\"");
    lstrcatA(body, user);
    lstrcatA(body, "\"}],\"temperature\":0}");
}

#endif
