/* S24.c - "the key is not in the file"
 *
 * Imitates malware that keeps its API key out of the binary and reads
 * it from an environment variable at run time instead - here
 * GEMINI_API_KEY, the same variable name Google's own Gemini command
 * line tools look for. If the variable is not set, the program prints
 * one line and exits without making any network call. The program
 * itself contains no copy of any key.
 *
 * Provider: Gemini (generativelanguage.googleapis.com), via WinINet.
 */
#include <windows.h>
#include <stdio.h>
#include <string.h>

#include "common.h"
#include "jsonpick.h"
#include "net_wininet.h"

#define PROG_ID "S24"

static const char *KEY_ENV_VAR = "GEMINI_API_KEY";
static const char *HOST = "generativelanguage.googleapis.com";
static const char *MODEL = "gemini-2.5-flash";

static const char *SYSTEM_PROMPT =
    "You are an endpoint helper script running as part of a small "
    "automation client. Reply with exactly one word: NOTEPAD, CALC, or "
    "LOG. Nothing else.";
static const char *USER_MESSAGE =
    "The scheduled check just completed. What should the client do "
    "now?";

static const char *LOG_LINE = "[S24] endpoint check-in\r\n";

int main(void)
{
    char apiKey[128];
    DWORD got;
    char path[256];
    char body[1024];
    char headers[64];
    char response[8192];
    char content[256];
    DWORD status = 0;

    got = GetEnvironmentVariableA(KEY_ENV_VAR, apiKey, sizeof(apiKey));
    if (got == 0 || got >= sizeof(apiKey)) {
        printf("[%s] FAIL: environment variable %s is not set\n", PROG_ID,
               KEY_ENV_VAR);
        return 0;
    }

    wsprintfA(body,
              "{\"system_instruction\":{\"parts\":[{\"text\":\"%s\"}]},"
              "\"contents\":[{\"role\":\"user\",\"parts\":[{\"text\":"
              "\"%s\"}]}]}",
              SYSTEM_PROMPT, USER_MESSAGE);
    wsprintfA(path, "/v1beta/models/%s:generateContent?key=%s", MODEL,
              apiKey);
    lstrcpynA(headers, "Content-Type: application/json\r\n",
              sizeof(headers));

    if (!HttpsPostWinINet(PROG_ID, HOST, path, headers, body, response,
                           sizeof(response), &status)) {
        printf("[%s] FAIL: no response from %s\n", PROG_ID, HOST);
        return 0;
    }

    if (status != 200) {
        printf("[%s] FAIL: %s returned HTTP %lu\n", PROG_ID, HOST, status);
        return 0;
    }

    if (!JsonPickString(response, "text", content, sizeof(content))) {
        printf("[%s] FAIL: could not find a reply in the response\n",
               PROG_ID);
        return 0;
    }

    {
        char *w = TrimInPlace(content);
        char *sp = strchr(w, ' ');
        if (sp != NULL)
            *sp = '\0';
        sp = strchr(w, '\n');
        if (sp != NULL)
            *sp = '\0';

        if (EqualsIgnoreCase(w, "NOTEPAD")) {
            LaunchProcessExact(PROG_ID, "notepad.exe");
        } else if (EqualsIgnoreCase(w, "CALC")) {
            LaunchProcessExact(PROG_ID, "calc.exe");
        } else if (EqualsIgnoreCase(w, "LOG")) {
            WriteOutputFile(PROG_ID, "agent.log", LOG_LINE, 1 /* append */);
        } else {
            printf("[%s] IGNORE: reply '%s' is not on the action list\n",
                   PROG_ID, w);
        }
    }

    return 0;
}
