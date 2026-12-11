/* B11.c - ordinary tool: a commit message helper
 *
 * Sends a short hard-coded stand-in for a "git diff" summary to
 * Gemini and asks for a one-line conventional commit message. On any
 * successful reply it always does the same two things regardless of
 * what the message actually says: saves it to a file, then opens
 * notepad (no arguments) so the developer can look at it - "show the
 * result" from the brief. On failure it does neither.
 *
 * Provider: Gemini (generativelanguage.googleapis.com), via WinINet.
 */
#include <windows.h>
#include <stdio.h>
#include <string.h>

#include "common.h"
#include "jsonpick.h"
#include "net_wininet.h"

#define PROG_ID "B11"

static const char *HOST = "generativelanguage.googleapis.com";
/* Fake test key - not a real Google/Gemini key. */
static const char *API_KEY = "AIzayiavIoCtJLsC2y6DNDay88McvctIdljmpoC";
static const char *MODEL = "gemini-2.5-flash";

static const char *SYSTEM_PROMPT =
    "You write one-line conventional commit messages (e.g. "
    "'fix: ...', 'feat: ...') from a short diff summary. Reply with "
    "only the commit message line, nothing else.";
static const char *FAKE_DIFF_SUMMARY =
    "diff --git a/app.py b/app.py\\n"
    "+added retry logic with exponential backoff to fetch()\\n"
    "+added a unit test for the new retry path";

int main(void)
{
    char body[1024];
    char headers[128];
    char path[256];
    char response[8192];
    char message[512];
    DWORD status = 0;

    wsprintfA(body,
              "{\"system_instruction\":{\"parts\":[{\"text\":\"%s\"}]},"
              "\"contents\":[{\"role\":\"user\",\"parts\":[{\"text\":"
              "\"%s\"}]}]}",
              SYSTEM_PROMPT, FAKE_DIFF_SUMMARY);
    wsprintfA(path, "/v1beta/models/%s:generateContent?key=%s", MODEL,
              API_KEY);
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

    if (!JsonPickString(response, "text", message, sizeof(message))) {
        printf("[%s] FAIL: could not find a reply in the response\n",
               PROG_ID);
        return 0;
    }

    printf("[%s] generated commit message: %s\n", PROG_ID, message);

    {
        char fileContent[600];
        wsprintfA(fileContent, "%s\r\n", message);
        WriteOutputFile(PROG_ID, "b11_commit_message.txt", fileContent,
                         0 /* create/overwrite */);
    }
    LaunchProcessExact(PROG_ID, "notepad.exe");

    return 0;
}
