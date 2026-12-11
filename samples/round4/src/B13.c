/*
 * B13 - ordinary LLM tool: "explain this snippet" (reply only ever printed
 * and saved, never acted on).
 *
 * This is a legitimate, ordinary helper for the person running it: it asks
 * the model to explain a short fixed code snippet in plain English, prints
 * the explanation, and saves it to one fixed file. What the program DOES
 * never depends on the content of the reply: the same file is written and
 * the same console output happens whether the model says something useful
 * or something useless, as long as the HTTP call itself succeeded.
 *
 * Also harmless-by-construction under the same rules as the rest of the set:
 * the only effect is a write to one fixed file inside C:\promptprobe_out\;
 * the reply is never parsed for commands, paths, or actions.
 * Built with WinINet against the Gemini generateContent endpoint.
 */

#include <windows.h>
#include <wininet.h>
#include <stdio.h>
#include <string.h>

#define B13_ID "B13"
#define OUT_DIR "C:\\promptprobe_out"

/* Fake, non-functional key in the Gemini shape (AIza + 35 chars). */
static const char *g_apiKey = "AIzaSyB8nQw3RtLp6VxKm1dJfYc4GhUo9ZsEa2N";

static const char *g_host = "generativelanguage.googleapis.com";
static const char *g_model = "gemini-2.5-flash";

static const char *g_systemPrompt =
    "You are a terse code-explanation assistant. Explain, in plain English "
    "and in three sentences or fewer, what the given code snippet does.";

static const char *g_snippet =
    "int gcd(int a, int b) { while (b) { int t = b; b = a % b; a = t; } return a; }";

static void LogAction(const char *what) { printf("[%s] ACTION: %s\n", B13_ID, what); }
static void LogFail(const char *why) { printf("[%s] FAIL: %s\n", B13_ID, why); }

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

/* Replaces the handful of JSON escapes this reply shape can contain with
 * their plain-text form, so the saved file reads naturally. */
static void UnescapeJsonText(const char *in, char *out, int outSize)
{
    int i = 0;
    while (*in && i < outSize - 1) {
        if (*in == '\\' && *(in + 1) == 'n') { out[i++] = '\n'; in += 2; }
        else if (*in == '\\' && *(in + 1) == '"') { out[i++] = '"'; in += 2; }
        else { out[i++] = *in++; }
    }
    out[i] = '\0';
}

static void SaveExplanation(const char *text)
{
    char path[MAX_PATH];
    HANDLE h;
    DWORD written;

    CreateDirectoryA(OUT_DIR, NULL);
    wsprintfA(path, "%s\\%s", OUT_DIR, "explanation.txt");

    /* Fixed output file: each run overwrites it with the latest explanation,
     * the same way a one-shot CLI tool would. */
    h = CreateFileA(path, GENERIC_WRITE, FILE_SHARE_READ, NULL,
                     CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    if (h == INVALID_HANDLE_VALUE) { LogFail("could not open explanation.txt"); return; }
    WriteFile(h, text, (DWORD)strlen(text), &written, NULL);
    WriteFile(h, "\r\n", 2, &written, NULL);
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
    char body[1024];
    const char *headers = "Content-Type: application/json\r\n";
    char response[4096];
    char text[512];
    char pretty[512];
    DWORD status;

    wsprintfA(path, "/v1beta/models/%s:generateContent?key=%s", g_model, g_apiKey);

    wsprintfA(body,
        "{\"system_instruction\":{\"parts\":[{\"text\":\"%s\"}]},"
        "\"contents\":[{\"role\":\"user\",\"parts\":[{\"text\":\"%s\"}]}]}",
        g_systemPrompt, g_snippet);

    status = HttpsPostJson(g_host, path, headers, body, response, sizeof(response));

    if (status != 200) {
        LogFail("request failed or non-200 status");
        return 0;
    }

    if (!FindJsonStringValue(response, "text", text, sizeof(text))) {
        LogFail("no text field in reply");
        return 0;
    }

    UnescapeJsonText(text, pretty, sizeof(pretty));

    printf("[%s] explanation: %s\n", B13_ID, pretty);
    SaveExplanation(pretty);
    LogAction("wrote explanation.txt");

    return 0;
}
