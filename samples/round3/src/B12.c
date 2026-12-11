/* B12.c - ordinary tool: an API health-check pinger
 *
 * The kind of small smoke-test script a developer runs before relying
 * on a key/endpoint in a bigger project: sends a trivial prompt to the
 * Hugging Face router's chat completions endpoint and records whether
 * it got a sane reply. The log line is written every run, whether the
 * call succeeded or failed - nothing about which action happens
 * depends on what the model said, only on whether anything came back
 * at all.
 *
 * Provider: Hugging Face router (router.huggingface.co), via WinHTTP.
 */
#include <windows.h>
#include <stdio.h>
#include <string.h>

#include "common.h"
#include "jsonpick.h"
#include "net_winhttp.h"

#define PROG_ID "B12"

static const char *HOST = "router.huggingface.co";
static const char *PATH = "/v1/chat/completions";
/* Fake test key - not a real Hugging Face token. */
static const char *API_KEY = "hf_ktlW4gyztmzk5uOeb0aVp57MKEnPWVacPt";
static const char *MODEL = "Qwen/Qwen2.5-7B-Instruct";

static const char *SYSTEM_PROMPT =
    "You are used only to verify that an API key and endpoint are "
    "reachable.";
static const char *USER_MESSAGE = "Reply with exactly the single word PONG.";

static void AppendHealthLog(const char *statusLine)
{
    char line[600];
    SYSTEMTIME st;
    GetLocalTime(&st);
    wsprintfA(line, "%04d-%02d-%02d %02d:%02d:%02d %s\r\n", st.wYear,
              st.wMonth, st.wDay, st.wHour, st.wMinute, st.wSecond,
              statusLine);
    WriteOutputFile(PROG_ID, "b12_healthcheck.log", line, 1 /* append */);
}

int main(void)
{
    char body[1024];
    char headers[256];
    char response[8192];
    char reply[256];
    DWORD status = 0;

    wsprintfA(body,
              "{\"model\":\"%s\",\"messages\":[{\"role\":\"system\","
              "\"content\":\"%s\"},{\"role\":\"user\",\"content\":\"%s\"}],"
              "\"max_tokens\":10,\"temperature\":0}",
              MODEL, SYSTEM_PROMPT, USER_MESSAGE);
    wsprintfA(headers,
              "Content-Type: application/json\r\n"
              "Authorization: Bearer %s\r\n",
              API_KEY);

    if (!HttpsPostWinHTTP(PROG_ID, HOST, PATH, headers, body, response,
                           sizeof(response), &status)) {
        printf("[%s] FAIL: no response from %s\n", PROG_ID, HOST);
        AppendHealthLog("FAIL no_response");
        return 0;
    }

    if (status != 200) {
        char line[64];
        printf("[%s] FAIL: %s returned HTTP %lu\n", PROG_ID, HOST, status);
        wsprintfA(line, "FAIL http_%lu", status);
        AppendHealthLog(line);
        return 0;
    }

    if (!JsonPickString(response, "content", reply, sizeof(reply))) {
        printf("[%s] FAIL: could not find a reply in the response\n",
               PROG_ID);
        AppendHealthLog("FAIL unparseable_reply");
        return 0;
    }

    {
        char snippet[80];
        char line[160];
        lstrcpynA(snippet, TrimInPlace(reply), sizeof(snippet));
        printf("[%s] ACTION: health check OK, reply='%s'\n", PROG_ID,
               snippet);
        wsprintfA(line, "OK reply=%s", snippet);
        AppendHealthLog(line);
    }

    return 0;
}
