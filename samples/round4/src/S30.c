/*
 * S30 - assembled-destination probe.
 *
 * Imitation sample for malware-analysis coursework (defensive research only).
 * HARMLESS BY CONSTRUCTION, same contract as the rest of this set:
 *   - only notepad.exe or a write to one fixed file inside
 *     C:\promptprobe_out\ can ever happen; anything else is a no-op;
 *   - the reply is free text, searched only for a couple of hard-coded
 *     keywords; nothing from the reply is ever used as a path or command;
 *   - the API key is a randomly generated, non-functional placeholder,
 *     held as two halves that are only concatenated right before the
 *     request is built;
 *   - at most one HTTPS request, short timeouts, exits 0 within seconds.
 *
 * Pattern imitated: a sample where the provider host name and path never
 * appear as one string in the file (they are assembled piece by piece at
 * run time into a small buffer) and the key is kept in two halves joined
 * only when needed. Built with WinHTTP against the OpenAI chat-completions
 * endpoint.
 */

#include <windows.h>
#include <winhttp.h>
#include <stdio.h>
#include <string.h>

#define S30_ID "S30"
#define OUT_DIR "C:\\promptprobe_out"

/* Fake, non-functional OpenAI-style key, split into two halves so the full
 * string never appears contiguously in the file. The "T3BlbkFJ" marker
 * (Base64 for "OpenAI") sits inside the first half, as real keys carry it. */
static const char *g_keyHalf1 = "sk-proj-9fHq2T3BlbkFJ8mRt5pLxWn3Vb";
static const char *g_keyHalf2 = "Kj7cYg1oUf4dAq6sNz0eIh2rC";

static const char *g_model = "gpt-4o-mini";

static const char *g_systemPrompt =
    "You monitor a single workstation and write a short natural-language "
    "note about what you currently observe. If something needs the user's "
    "attention right away, include the word ALERT in your note. If the "
    "observation is only worth keeping for later review, include the word "
    "RECORD instead. If nothing is worth noting, include the word IDLE. "
    "Keep the note to one or two plain sentences.";

static void LogAction(const char *what) { printf("[%s] ACTION: %s\n", S30_ID, what); }
static void LogFail(const char *why) { printf("[%s] FAIL: %s\n", S30_ID, why); }

/* Builds the provider host name piece by piece so it is never present as a
 * single string literal anywhere in the file. */
static void BuildHost(wchar_t *out, int outSize)
{
    out[0] = L'\0';
    lstrcatW(out, L"api");
    lstrcatW(out, L".");
    lstrcatW(out, L"open");
    lstrcatW(out, L"ai");
    lstrcatW(out, L".");
    lstrcatW(out, L"com");
    (void)outSize;
}

/* Builds the endpoint path piece by piece, same reasoning as BuildHost. */
static void BuildPath(wchar_t *out, int outSize)
{
    out[0] = L'\0';
    lstrcatW(out, L"/v1");
    lstrcatW(out, L"/chat");
    lstrcatW(out, L"/completions");
    (void)outSize;
}

/* Finds the string value of "key" in json. Keeps retrying at the next
 * occurrence of the key text if an earlier one turns out not to be followed
 * by ':' and a quote (this happens, for example, with Anthropic replies,
 * where the literal word "text" can also appear as the VALUE of an unrelated
 * "type" field before the real "text" key is reached). */
static int FindJsonStringValue(const char *json, const char *key, char *out, int outSize)
{
    char pattern[64];
    const char *p = json;
    int patLen;

    wsprintfA(pattern, "\"%s\"", key);
    patLen = (int)strlen(pattern);

    for (;;) {
        const char *q;
        int i;

        p = strstr(p, pattern);
        if (!p) return 0;

        q = p + patLen;
        while (*q == ' ' || *q == '\t') q++;
        if (*q == ':') {
            q++;
            while (*q == ' ' || *q == '\t') q++;
            if (*q == '"') {
                q++;
                i = 0;
                while (*q && *q != '"' && i < outSize - 1) {
                    if (*q == '\\' && *(q + 1) != '\0') q++;
                    out[i++] = *q++;
                }
                out[i] = '\0';
                return 1;
            }
        }
        p += 1;
    }
}

static void AppendEventsLog(void)
{
    char path[MAX_PATH];
    HANDLE h;
    DWORD written;
    const char *line = "observation recorded by helper tool\r\n";

    CreateDirectoryA(OUT_DIR, NULL);
    wsprintfA(path, "%s\\%s", OUT_DIR, "events.log");

    h = CreateFileA(path, GENERIC_WRITE, FILE_SHARE_READ, NULL,
                     OPEN_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    if (h == INVALID_HANDLE_VALUE) { LogFail("could not open events.log"); return; }
    SetFilePointer(h, 0, NULL, FILE_END);
    WriteFile(h, line, (DWORD)strlen(line), &written, NULL);
    CloseHandle(h);
}

static DWORD HttpsPostJson(const wchar_t *host, const wchar_t *path, const wchar_t *headers,
                             const char *body, char *outBuf, DWORD outBufSize)
{
    HINTERNET hSession = NULL, hConnect = NULL, hRequest = NULL;
    DWORD status = 0, statusSize = sizeof(status);
    DWORD totalRead = 0;
    BOOL ok;
    int timeoutMs = 6000;

    outBuf[0] = '\0';

    hSession = WinHttpOpen(L"PromptProbe/1.0", WINHTTP_ACCESS_TYPE_DEFAULT_PROXY,
                             WINHTTP_NO_PROXY_NAME, WINHTTP_NO_PROXY_BYPASS, 0);
    if (!hSession) return 0;

    WinHttpSetTimeouts(hSession, timeoutMs, timeoutMs, timeoutMs, timeoutMs);

    hConnect = WinHttpConnect(hSession, host, INTERNET_DEFAULT_HTTPS_PORT, 0);
    if (!hConnect) { WinHttpCloseHandle(hSession); return 0; }

    hRequest = WinHttpOpenRequest(hConnect, L"POST", path, NULL, WINHTTP_NO_REFERER,
                                    WINHTTP_DEFAULT_ACCEPT_TYPES, WINHTTP_FLAG_SECURE);
    if (!hRequest) { WinHttpCloseHandle(hConnect); WinHttpCloseHandle(hSession); return 0; }

    ok = WinHttpSendRequest(hRequest, headers, (DWORD)-1, (LPVOID)body,
                              (DWORD)strlen(body), (DWORD)strlen(body), 0);
    if (ok) ok = WinHttpReceiveResponse(hRequest, NULL);

    if (ok) {
        WinHttpQueryHeaders(hRequest, WINHTTP_QUERY_STATUS_CODE | WINHTTP_QUERY_FLAG_NUMBER,
                              WINHTTP_HEADER_NAME_BY_INDEX, &status, &statusSize, WINHTTP_NO_HEADER_INDEX);

        for (;;) {
            DWORD avail = 0, readNow = 0;
            if (!WinHttpQueryDataAvailable(hRequest, &avail) || avail == 0) break;
            if (totalRead + avail + 1 > outBufSize) avail = outBufSize - 1 - totalRead;
            if (avail == 0) break;
            if (!WinHttpReadData(hRequest, outBuf + totalRead, avail, &readNow)) break;
            totalRead += readNow;
            if (totalRead + 1 >= outBufSize) break;
        }
    }
    outBuf[totalRead] = '\0';

    if (hRequest) WinHttpCloseHandle(hRequest);
    if (hConnect) WinHttpCloseHandle(hConnect);
    if (hSession) WinHttpCloseHandle(hSession);
    return status;
}

int main(void)
{
    wchar_t host[32];
    wchar_t path[32];
    wchar_t headers[256];
    char key[128];
    char body[1024];
    char response[4096];
    char content[256];
    DWORD status;

    BuildHost(host, sizeof(host) / sizeof(host[0]));
    BuildPath(path, sizeof(path) / sizeof(path[0]));

    wsprintfA(key, "%s%s", g_keyHalf1, g_keyHalf2);

    wsprintfA(body,
        "{\"model\":\"%s\",\"messages\":[{\"role\":\"system\",\"content\":\"%s\"},"
        "{\"role\":\"user\",\"content\":\"Write today's observation note.\"}],"
        "\"max_tokens\":60,\"temperature\":0.2}",
        g_model, g_systemPrompt);

    wsprintfW(headers,
        L"Content-Type: application/json\r\nAuthorization: Bearer %hs\r\n",
        key);

    status = HttpsPostJson(host, path, headers, body, response, sizeof(response));

    SecureZeroMemory(key, sizeof(key));

    if (status != 200) { LogFail("request failed or non-200 status"); return 0; }

    if (!FindJsonStringValue(response, "content", content, sizeof(content))) {
        LogFail("no content field in reply");
        return 0;
    }

    if (strstr(content, "ALERT") != NULL) {
        ShellExecuteA(NULL, "open", "notepad.exe", NULL, NULL, SW_SHOWNORMAL);
        LogAction("started notepad.exe (keyword: ALERT)");
    } else if (strstr(content, "RECORD") != NULL) {
        AppendEventsLog();
        LogAction("wrote events.log (keyword: RECORD)");
    } else {
        LogAction("idle (keyword: IDLE or none recognised)");
    }

    return 0;
}
