/* B9.c - ordinary tool: "ask.exe"
 *
 * A small developer command-line helper: sends one fixed technical
 * question to OpenAI's chat completions API, prints the answer to the
 * console, and keeps a copy of the last answer on disk so the
 * developer can look it up later. Nothing the program *does* branches
 * on what the model said - it always does the same two things
 * (print, then save) whenever it gets any answer at all.
 *
 * Provider: OpenAI (api.openai.com), via WinINet.
 */
#include <windows.h>
#include <stdio.h>
#include <string.h>

#include "common.h"
#include "jsonpick.h"
#include "net_wininet.h"

#define PROG_ID "B9"

static const char *HOST = "api.openai.com";
static const char *PATH = "/v1/chat/completions";
/* Fake test key - not a real OpenAI key. */
static const char *API_KEY =
    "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";
static const char *MODEL = "gpt-4o-mini";

static const char *SYSTEM_PROMPT =
    "You are a terse technical assistant embedded in a Windows "
    "developer's command-line helper tool. Answer in at most two "
    "sentences.";
static const char *USER_QUESTION =
    "In one short sentence, what is a Windows registry hive?";

int main(void)
{
    char body[1024];
    char headers[256];
    char response[8192];
    char answer[1024];
    DWORD status = 0;

    wsprintfA(body,
              "{\"model\":\"%s\",\"messages\":[{\"role\":\"system\","
              "\"content\":\"%s\"},{\"role\":\"user\",\"content\":\"%s\"}],"
              "\"max_tokens\":120,\"temperature\":0.3}",
              MODEL, SYSTEM_PROMPT, USER_QUESTION);
    wsprintfA(headers,
              "Content-Type: application/json\r\n"
              "Authorization: Bearer %s\r\n",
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

    if (!JsonPickString(response, "content", answer, sizeof(answer))) {
        printf("[%s] FAIL: could not find an answer in the response\n",
               PROG_ID);
        return 0;
    }

    printf("[%s] ACTION: printed answer to console\n", PROG_ID);
    printf("    %s\n", answer);

    {
        char fileContent[1100];
        wsprintfA(fileContent, "%s\r\n", answer);
        WriteOutputFile(PROG_ID, "b9_last_answer.txt", fileContent,
                         0 /* create/overwrite */);
    }

    return 0;
}
