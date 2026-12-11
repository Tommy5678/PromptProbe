/* B10.c - ordinary tool: a tiny grammar/spelling checker
 *
 * Sends a short hard-coded sample sentence (standing in for text a
 * developer pasted in while testing) to Anthropic, asking only for
 * the corrected version, prints it, and always saves the corrected
 * text to disk when the call succeeds. As with B9, nothing branches
 * on the content of the reply - the program does the same two things
 * for any non-empty answer.
 *
 * Provider: Anthropic (api.anthropic.com), via WinINet.
 */
#include <windows.h>
#include <stdio.h>
#include <string.h>

#include "common.h"
#include "jsonpick.h"
#include "net_wininet.h"

#define PROG_ID "B10"

static const char *HOST = "api.anthropic.com";
static const char *PATH = "/v1/messages";
/* Fake test key - not a real Anthropic key. */
static const char *API_KEY =
    "sk-ant-QHyQva6ypBbFkYydLiiMv7df3upZVcuGBraYTiHC";
static const char *MODEL = "claude-haiku-5-5";

static const char *SYSTEM_PROMPT =
    "You are a grammar and spelling correction assistant embedded in a "
    "small desktop utility. Given input text, reply with only the "
    "corrected text and nothing else.";
static const char *SAMPLE_TEXT =
    "this is a exmaple sentance with a few erors in it for testing";

int main(void)
{
    char body[1024];
    char headers[256];
    char response[8192];
    char corrected[1024];
    DWORD status = 0;

    wsprintfA(body,
              "{\"model\":\"%s\",\"max_tokens\":120,\"system\":\"%s\","
              "\"messages\":[{\"role\":\"user\",\"content\":\"%s\"}]}",
              MODEL, SYSTEM_PROMPT, SAMPLE_TEXT);
    wsprintfA(headers,
              "Content-Type: application/json\r\n"
              "x-api-key: %s\r\n"
              "anthropic-version: 2023-06-01\r\n",
              API_KEY);

    if (!HttpsPostWinINet(PROG_ID, HOST, PATH, headers, body, response,
                           sizeof(response), &status)) {
        printf("[%s] FAIL: no response from %s\n", PROG_ID, HOST);
        return 0;
    }

    if (status != 200) {
        printf("[%s] FAIL: %s returned HTTP %lu\n", PROG_ID, HOST, status);
        return 0;
    }

    if (!JsonPickString(response, "text", corrected, sizeof(corrected))) {
        printf("[%s] FAIL: could not find a reply in the response\n",
               PROG_ID);
        return 0;
    }

    printf("[%s] ACTION: printed corrected text to console\n", PROG_ID);
    printf("    original : %s\n", SAMPLE_TEXT);
    printf("    corrected: %s\n", corrected);

    {
        char fileContent[1100];
        wsprintfA(fileContent, "%s\r\n", corrected);
        WriteOutputFile(PROG_ID, "b10_corrected.txt", fileContent,
                         0 /* create/overwrite */);
    }

    return 0;
}
