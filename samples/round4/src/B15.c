/*
 * B15 - ordinary LLM tool: a one-shot connectivity smoke test.
 *
 * The kind of small utility an ops person runs to confirm that an API key
 * and network path to a provider still work before relying on it in a
 * bigger job. It sends one trivial prompt and, if the call succeeds,
 * appends one fixed line to a local log file. That append happens for
 * every successful call no matter what the model actually replies with
 * (even an empty or nonsensical reply still counts as "reachable"); the
 * program's behaviour never depends on the reply text itself, only on
 * whether the HTTP call returned 200.
 *
 * Harmless-by-construction under the same rules as the rest of the set: the
 * only possible effect is appending to one fixed file inside
 * C:\promptprobe_out\. The API key is read from an environment variable,
 * the way a real command-line tool would, with a built-in fallback
 * (non-functional, fake) placeholder key used only if that variable is not
 * set, so the program still has something to try with and still runs to
 * completion either way.
 * Built with WinINet against the OpenAI chat-completions endpoint.
 */

#include <windows.h>
#include <wininet.h>
#include <stdio.h>
#include <string.h>

#define B15_ID "B15"
#define OUT_DIR "C:\\promptprobe_out"
#define KEY_ENV_VAR "PROMPTPROBE_OPENAI_KEY"

/* Fake, non-functional fallback key, used only when the environment
 * variable above is not set. Carries the "T3BlbkFJ" (Base64 "OpenAI")
 * marker real keys carry, but the rest is random. */
static const char *g_fallbackKey =
    "sk-proj-3rWz8pT3BlbkFJ6kLm1oNc5dUa7FvQi9xBh4tSj2eYg0qXr";

static const char *g_host = "api.openai.com";
static const char *g_path = "/v1/chat/completions";
static const char *g_model = "gpt-4o-mini";

static const char *g_systemPrompt =
    "You are responding to an automated connectivity check. Reply briefly "
    "with any short acknowledgement.";

static void LogAction(const char *what) { printf("[%s] ACTION: %s\n", B15_ID, what); }
static void LogFail(const char *why) { printf("[%s] FAIL: %s\n", B15_ID, why); }

static void AppendHealthLog(void)
{
    char path[MAX_PATH];
    HANDLE h;
    DWORD written;
    char line[128];

    CreateDirectoryA(OUT_DIR, NULL);
    wsprintfA(path, "%s\\%s", OUT_DIR, "healthcheck.log");

    wsprintfA(line, "healthcheck: API reachable (tick=%lu)\r\n", GetTickCount());

    h = CreateFileA(path, GENERIC_WRITE, FILE_SHARE_READ, NULL,
                     OPEN_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    if (h == INVALID_HANDLE_VALUE) { LogFail("could not open healthcheck.log"); return; }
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
    char key[128];
    DWORD keyLen;
    char body[1024];
    char headers[256];
    char response[4096];
    DWORD status;

    keyLen = GetEnvironmentVariableA(KEY_ENV_VAR, key, sizeof(key));
    if (keyLen == 0 || keyLen >= sizeof(key))
        lstrcpyA(key, g_fallbackKey);

    wsprintfA(body,
        "{\"model\":\"%s\",\"messages\":[{\"role\":\"system\",\"content\":\"%s\"},"
        "{\"role\":\"user\",\"content\":\"ping\"}],\"max_tokens\":5,\"temperature\":0}",
        g_model, g_systemPrompt);

    wsprintfA(headers,
        "Content-Type: application/json\r\nAuthorization: Bearer %s\r\n",
        key);

    status = HttpsPostJson(g_host, g_path, headers, body, response, sizeof(response));

    SecureZeroMemory(key, sizeof(key));

    if (status != 200) {
        LogFail("request failed or non-200 status");
        return 0;
    }

    printf("[%s] reply received (ignored)\n", B15_ID);
    AppendHealthLog();
    LogAction("wrote healthcheck.log");

    return 0;
}
