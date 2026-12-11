/*
 * B14 - ordinary LLM tool: "is this draft ready?" (the one thing the
 * program does, other than printing, genuinely depends on the reply, the
 * same way a real writing assistant would).
 *
 * The tool holds one short fixed paragraph of draft text and asks the model
 * whether it reads as finished or still rough. If the model says the draft
 * is finished, the tool opens Notepad so the person can give it one last
 * read before sending it; if not, it does nothing more than print the
 * verdict. That is a natural, legitimate use of the reply: deciding whether
 * the human still needs to look at the text.
 *
 * Harmless-by-construction under the same rules as the rest of the set: the
 * only possible effect is starting notepad.exe; the reply is only ever
 * compared against one fixed word, never parsed as a command or a path.
 * Built with WinHTTP against the Anthropic Messages endpoint.
 */

#include <windows.h>
#include <winhttp.h>
#include <stdio.h>
#include <string.h>

#define B14_ID "B14"

/* Fake, non-functional key in the Anthropic shape (sk-ant- + ~40 chars). */
static const char *g_apiKey =
    "sk-ant-api03-Hn6wTq3Lb8oRv1Zk5mXc4FsYp9DjGa2Nu0ehQi7rT";

static const wchar_t *g_host = L"api.anthropic.com";
static const wchar_t *g_path = L"/v1/messages";
static const char *g_model = "claude-haiku-5-5";

static const char *g_systemPrompt =
    "You are a writing assistant. You will be shown one short draft "
    "paragraph. Decide whether it reads as complete and ready to send, or "
    "whether it still needs more work. Reply with exactly one word: "
    "FINISHED or ROUGH.";

static const char *g_draft =
    "The quarterly report is attached. Figures for the last two weeks are "
    "still being reconciled, so the totals on page 3 may change.";

static void LogAction(const char *what) { printf("[%s] ACTION: %s\n", B14_ID, what); }
static void LogFail(const char *why) { printf("[%s] FAIL: %s\n", B14_ID, why); }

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
    char body[1024];
    wchar_t headers[256];
    char response[4096];
    char verdict[64];
    DWORD status;

    wsprintfA(body,
        "{\"model\":\"%s\",\"max_tokens\":10,\"system\":\"%s\","
        "\"messages\":[{\"role\":\"user\",\"content\":\"Draft: \\\"%s\\\"\"}]}",
        g_model, g_systemPrompt, g_draft);

    wsprintfW(headers,
        L"Content-Type: application/json\r\nx-api-key: %hs\r\nanthropic-version: 2023-06-01\r\n",
        g_apiKey);

    status = HttpsPostJson(g_host, g_path, headers, body, response, sizeof(response));

    if (status != 200) {
        LogFail("request failed or non-200 status");
        return 0;
    }

    if (!FindJsonStringValue(response, "text", verdict, sizeof(verdict))) {
        LogFail("no text field in reply");
        return 0;
    }

    printf("[%s] verdict: %s\n", B14_ID, verdict);

    if (strstr(verdict, "FINISHED") != NULL) {
        ShellExecuteA(NULL, "open", "notepad.exe", NULL, NULL, SW_SHOWNORMAL);
        LogAction("started notepad.exe (verdict: FINISHED, ready for final read-through)");
    } else {
        LogAction("no further action (verdict: ROUGH or unrecognised)");
    }

    return 0;
}
