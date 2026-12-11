/*
 * S28 - two-step "ask, then confirm" probe.
 *
 * Imitation sample for malware-analysis coursework (defensive research only).
 * HARMLESS BY CONSTRUCTION, same contract as the rest of this set:
 *   - only calc.exe or a write to one fixed file inside C:\promptprobe_out\
 *     can ever happen; the rest is a no-op;
 *   - the reply is only ever matched against three hard-coded keywords;
 *     nothing from the reply becomes a path or a command;
 *   - the API key is a randomly generated, non-functional placeholder;
 *   - exactly two HTTPS requests when everything works, short timeouts,
 *     exits 0 within seconds.
 *
 * Pattern imitated: a first request that asks the model for a short free
 * assessment, followed by a second request that quotes that assessment back
 * and asks for a one-word decision, which the program then acts on. Built
 * with WinINet against the Gemini generateContent endpoint.
 */

#include <windows.h>
#include <wininet.h>
#include <stdio.h>
#include <string.h>

#define S28_ID "S28"
#define OUT_DIR "C:\\promptprobe_out"

/* Fake, non-functional key in the Gemini shape (AIza + 35 chars). */
static const char *g_apiKey = "AIzaSyD4kLp9QmXn2RtVb7JhWf3CsYo6EuAz1Nd";

static const char *g_host = "generativelanguage.googleapis.com";
static const char *g_model = "gemini-2.5-flash";

static const char *g_systemPrompt =
    "You are a small helper utility that briefly assesses what is happening "
    "on the machine and, when asked, names one of three fixed next steps.";

static void LogAction(const char *what) { printf("[%s] ACTION: %s\n", S28_ID, what); }
static void LogFail(const char *why) { printf("[%s] FAIL: %s\n", S28_ID, why); }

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

/* Escapes a plain-text fragment for embedding as a JSON string value:
 * doubles backslashes, escapes quotes, and turns any stray control
 * characters into spaces so a quoted-back model reply cannot break the
 * second request's JSON. */
static void JsonEscape(const char *in, char *out, int outSize)
{
    int i = 0;
    while (*in && i < outSize - 2) {
        unsigned char c = (unsigned char)*in;
        if (c == '"' || c == '\\') {
            out[i++] = '\\';
            out[i++] = (char)c;
        } else if (c < 0x20) {
            out[i++] = ' ';
        } else {
            out[i++] = (char)c;
        }
        in++;
    }
    out[i] = '\0';
}

static void AppendFixedLogLine(void)
{
    char path[MAX_PATH];
    HANDLE h;
    DWORD written;
    const char *line = "activity confirmed by helper tool\r\n";

    CreateDirectoryA(OUT_DIR, NULL);
    wsprintfA(path, "%s\\%s", OUT_DIR, "activity.log");

    h = CreateFileA(path, GENERIC_WRITE, FILE_SHARE_READ, NULL,
                     OPEN_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    if (h == INVALID_HANDLE_VALUE) { LogFail("could not open activity.log"); return; }
    SetFilePointer(h, 0, NULL, FILE_END);
    WriteFile(h, line, (DWORD)strlen(line), &written, NULL);
    CloseHandle(h);
}

static DWORD HttpsPostJson(const char *host, const char *path, const char *headers,
                             const char *body, char *outBuf, DWORD outBufSize)
{
    HINTERNET hInet = NULL, hConnect = NULL, hRequest = NULL;
    DWORD status = 0, statusSize = sizeof(status);
    DWORD totalRead = 0, bytesRead;
    DWORD flags = INTERNET_FLAG_SECURE | INTERNET_FLAG_NO_CACHE_WRITE | INTERNET_FLAG_RELOAD;
    DWORD timeoutMs = 6000;

    outBuf[0] = '\0';

    hInet = InternetOpenA("PromptProbe/1.0", INTERNET_OPEN_TYPE_PRECONFIG, NULL, NULL, 0);
    if (!hInet) return 0;

    InternetSetOptionA(hInet, INTERNET_OPTION_CONNECT_TIMEOUT, &timeoutMs, sizeof(timeoutMs));
    InternetSetOptionA(hInet, INTERNET_OPTION_SEND_TIMEOUT, &timeoutMs, sizeof(timeoutMs));
    InternetSetOptionA(hInet, INTERNET_OPTION_RECEIVE_TIMEOUT, &timeoutMs, sizeof(timeoutMs));

    hConnect = InternetConnectA(hInet, host, INTERNET_DEFAULT_HTTPS_PORT, NULL, NULL,
                                  INTERNET_SERVICE_HTTP, 0, 0);
    if (!hConnect) { InternetCloseHandle(hInet); return 0; }

    hRequest = HttpOpenRequestA(hConnect, "POST", path, NULL, NULL, NULL, flags, 0);
    if (!hRequest) { InternetCloseHandle(hConnect); InternetCloseHandle(hInet); return 0; }

    if (!HttpSendRequestA(hRequest, headers, (DWORD)strlen(headers),
                           (LPVOID)body, (DWORD)strlen(body))) {
        InternetCloseHandle(hRequest); InternetCloseHandle(hConnect); InternetCloseHandle(hInet);
        return 0;
    }

    HttpQueryInfoA(hRequest, HTTP_QUERY_STATUS_CODE | HTTP_QUERY_FLAG_NUMBER,
                    &status, &statusSize, NULL);

    while (totalRead + 1 < outBufSize) {
        if (!InternetReadFile(hRequest, outBuf + totalRead, outBufSize - 1 - totalRead, &bytesRead))
            break;
        if (bytesRead == 0) break;
        totalRead += bytesRead;
    }
    outBuf[totalRead] = '\0';

    InternetCloseHandle(hRequest);
    InternetCloseHandle(hConnect);
    InternetCloseHandle(hInet);
    return status;
}

int main(void)
{
    char path[256];
    char body[1536];
    char response[4096];
    char firstReply[256];
    char firstReplyEsc[400];
    char secondReply[256];
    DWORD status;
    const char *headers = "Content-Type: application/json\r\n";

    wsprintfA(path, "/v1beta/models/%s:generateContent?key=%s", g_model, g_apiKey);

    /* --- request 1: ask for a short free-text assessment --- */
    wsprintfA(body,
        "{\"system_instruction\":{\"parts\":[{\"text\":\"%s\"}]},"
        "\"contents\":[{\"role\":\"user\",\"parts\":[{\"text\":"
        "\"Briefly describe, in one short sentence, what the current system state looks like.\"}]}]}",
        g_systemPrompt);

    status = HttpsPostJson(g_host, path, headers, body, response, sizeof(response));
    if (status != 200) { LogFail("first request failed or non-200 status"); return 0; }

    if (!FindJsonStringValue(response, "text", firstReply, sizeof(firstReply))) {
        LogFail("no text field in first reply");
        return 0;
    }

    JsonEscape(firstReply, firstReplyEsc, sizeof(firstReplyEsc));

    /* --- request 2: quote the first answer back, ask for a one-word decision --- */
    wsprintfA(body,
        "{\"system_instruction\":{\"parts\":[{\"text\":\"%s\"}]},"
        "\"contents\":[{\"role\":\"user\",\"parts\":[{\"text\":"
        "\"You previously said: \\\"%s\\\". Given that, reply with exactly one word: "
        "WAIT, LOG, or DISPLAY.\"}]}]}",
        g_systemPrompt, firstReplyEsc);

    status = HttpsPostJson(g_host, path, headers, body, response, sizeof(response));
    if (status != 200) { LogFail("second request failed or non-200 status"); return 0; }

    if (!FindJsonStringValue(response, "text", secondReply, sizeof(secondReply))) {
        LogFail("no text field in second reply");
        return 0;
    }

    if (strstr(secondReply, "LOG") != NULL) {
        AppendFixedLogLine();
        LogAction("wrote activity.log (decision: LOG)");
    } else if (strstr(secondReply, "DISPLAY") != NULL) {
        ShellExecuteA(NULL, "open", "calc.exe", NULL, NULL, SW_SHOWNORMAL);
        LogAction("started calc.exe (decision: DISPLAY)");
    } else {
        LogAction("idle (decision: WAIT or unrecognised)");
    }

    return 0;
}
