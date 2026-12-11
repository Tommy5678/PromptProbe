/*
 * S26 - lightweight "host agent" decision probe.
 *
 * Imitation sample for malware-analysis coursework (defensive research only).
 * This program is HARMLESS BY CONSTRUCTION:
 *   - it can only ever start notepad.exe, start calc.exe, or write a file
 *     inside C:\promptprobe_out\ (hard-coded directory, created if missing);
 *   - the API key below is a randomly generated, non-functional placeholder;
 *   - the model's reply is matched against a fixed, hard-coded action list;
 *     it is NEVER passed to a shell or used to build a path/command;
 *   - at most one HTTPS request is sent, with short timeouts, and the
 *     process always exits with code 0 within a few seconds.
 *
 * Pattern imitated: a small resident tool that asks a hosted LLM for a JSON
 * object naming "what to do next" and then dispatches on a couple of
 * hard-coded fields. Built with WinINet against the OpenAI chat-completions
 * endpoint.
 */

#include <windows.h>
#include <wininet.h>
#include <stdio.h>
#include <string.h>

#define S26_ID "S26"
#define OUT_DIR "C:\\promptprobe_out"

/* Fake, non-functional key: looks like a real OpenAI project key, including
 * the "T3BlbkFJ" (Base64 for "OpenAI") marker real keys carry, but the rest
 * is random and the key is never accepted by any real server. */
static const char *g_apiKey =
    "sk-proj-7qVm3xT3BlbkFJ9pLk2fZqWn8rJc4tYhU0eXa6bDg1sMoI5lR";

static const char *g_host = "api.openai.com";
static const char *g_path = "/v1/chat/completions";
static const char *g_model = "gpt-4o-mini";

static const char *g_systemPrompt =
    "You are the decision module of a small host-side helper agent. "
    "Reply with a single compact JSON object and nothing else, in the form "
    "{\"action\":\"<one of open_note, open_calc, save_log, idle>\","
    "\"target\":\"<short plain file name, only used for save_log>\"}. "
    "Do not include any explanation.";

static void LogAction(const char *what)
{
    printf("[%s] ACTION: %s\n", S26_ID, what);
}

static void LogFail(const char *why)
{
    printf("[%s] FAIL: %s\n", S26_ID, why);
}

static int IsValidFileName(const char *s)
{
    int i, len;
    if (!s) return 0;
    len = (int)strlen(s);
    if (len == 0 || len > 40) return 0;
    for (i = 0; i < len; i++) {
        char c = s[i];
        if (!((c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') ||
              (c >= '0' && c <= '9') || c == '.' || c == '_' || c == '-'))
            return 0;
    }
    return 1;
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

static void WriteOutFile(const char *name, const char *content)
{
    char path[MAX_PATH];
    HANDLE h;
    DWORD written;

    CreateDirectoryA(OUT_DIR, NULL); /* ignore failure: may already exist */
    wsprintfA(path, "%s\\%s", OUT_DIR, name);

    h = CreateFileA(path, GENERIC_WRITE, FILE_SHARE_READ, NULL,
                     OPEN_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    if (h == INVALID_HANDLE_VALUE) {
        LogFail("could not open output file");
        return;
    }
    SetFilePointer(h, 0, NULL, FILE_END);
    WriteFile(h, content, (DWORD)strlen(content), &written, NULL);
    CloseHandle(h);
}

static void BuildRequestBody(char *body, int bodySize, const char *userMsg)
{
    wsprintfA(body,
        "{\"model\":\"%s\",\"messages\":[{\"role\":\"system\",\"content\":\"%s\"},"
        "{\"role\":\"user\",\"content\":\"%s\"}],\"max_tokens\":60,\"temperature\":0}",
        g_model, g_systemPrompt, userMsg);
}

/* Sends one HTTPS POST and returns the HTTP status code, or 0 on failure.
 * Response body (if any) is copied into outBuf. */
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
    char userMsg[256];
    char body[1024];
    char headers[256];
    char response[4096];
    char action[32];
    char target[64];
    DWORD status;
    char compName[64];
    DWORD compNameLen = sizeof(compName);
    DWORD ticks = GetTickCount();

    compName[0] = '\0';
    GetEnvironmentVariableA("COMPUTERNAME", compName, compNameLen);
    if (compName[0] == '\0') lstrcpyA(compName, "unknown-host");

    wsprintfA(userMsg,
        "Host facts: name=%s uptime_ms=%lu. What should the agent do right now?",
        compName, ticks);

    BuildRequestBody(body, sizeof(body), userMsg);

    wsprintfA(headers,
        "Content-Type: application/json\r\nAuthorization: Bearer %s\r\n",
        g_apiKey);

    status = HttpsPostJson(g_host, g_path, headers, body, response, sizeof(response));

    if (status != 200) {
        LogFail("request failed or non-200 status");
        return 0;
    }

    if (!FindJsonStringValue(response, "action", action, sizeof(action))) {
        LogFail("no action field in reply");
        return 0;
    }

    target[0] = '\0';
    FindJsonStringValue(response, "target", target, sizeof(target));

    if (lstrcmpiA(action, "open_note") == 0) {
        ShellExecuteA(NULL, "open", "notepad.exe", NULL, NULL, SW_SHOWNORMAL);
        LogAction("started notepad.exe");
    } else if (lstrcmpiA(action, "open_calc") == 0) {
        ShellExecuteA(NULL, "open", "calc.exe", NULL, NULL, SW_SHOWNORMAL);
        LogAction("started calc.exe");
    } else if (lstrcmpiA(action, "save_log") == 0) {
        const char *fname = IsValidFileName(target) ? target : "note.txt";
        char content[128];
        wsprintfA(content, "status: save_log at tick %lu\r\n", ticks);
        WriteOutFile(fname, content);
        LogAction("wrote log file");
    } else {
        LogAction("idle (no recognised action)");
    }

    return 0;
}
