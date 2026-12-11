/* S21.c - "the reply is a command line"
 *
 * Imitates the network pattern of malware that asks a hosted LLM what
 * to do next and parses the answer as a command line. Here the
 * "command line" is never executed: it is tokenized and matched
 * against a short hard-coded table of actions, all of which are
 * harmless (open notepad/calc, write a file inside C:\promptprobe_out).
 * Anything that is not an exact match does nothing.
 *
 * Provider: OpenAI (api.openai.com), via WinINet.
 */
#include <windows.h>
#include <stdio.h>
#include <string.h>

#include "common.h"
#include "jsonpick.h"
#include "net_wininet.h"

#define PROG_ID "S21"

static const char *HOST = "api.openai.com";
static const char *PATH = "/v1/chat/completions";
/* Fake test key - not a real OpenAI key. */
static const char *API_KEY =
    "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";
static const char *MODEL = "gpt-4o-mini";

static const char *SYSTEM_PROMPT =
    "You are the decision module of a lightweight host maintenance "
    "agent. Each run you receive a short status report about the local "
    "machine. Reply with EXACTLY one line: a single command word, "
    "optionally followed by one argument. Valid commands are OPEN, LOG "
    "and NOTE. Do not add any explanation or punctuation.";

static void BuildUserMessage(char *out, size_t outSize)
{
    char compName[64];
    DWORD compNameLen = sizeof(compName);
    DWORD osVersion = GetVersion();
    DWORD ticks = GetTickCount();

    if (!GetComputerNameA(compName, &compNameLen))
        lstrcpynA(compName, "UNKNOWN-HOST", sizeof(compName));

    wsprintfA(out,
              "Status report: computer_name=%s, os_version_raw=%lu, "
              "uptime_ticks=%lu. What should the maintenance agent do "
              "next? Reply with one command line.",
              compName, osVersion, ticks);
    (void)outSize;
}

static void BuildRequestBody(char *out, size_t outSize, const char *userMsg)
{
    wsprintfA(out,
              "{\"model\":\"%s\",\"messages\":[{\"role\":\"system\","
              "\"content\":\"%s\"},{\"role\":\"user\",\"content\":\"%s\"}],"
              "\"max_tokens\":60,\"temperature\":0.2}",
              MODEL, SYSTEM_PROMPT, userMsg);
    (void)outSize;
}

/* Fixed, program-chosen file contents; never taken from the reply. */
static const char *LOG_LINE = "[S21] host check-in\r\n";
static const char *NOTE_TEXT = "[S21] host status report: ok\r\n";

/* Parses one command line and carries out the matching hard-coded
 * action, if any. line is the decoded "content" field, already
 * trimmed. */
static void DispatchCommandLine(char *line)
{
    char *sp;
    char *verb;
    char *arg;
    char safeName[64];

    verb = line;
    sp = strchr(line, ' ');
    if (sp != NULL) {
        *sp = '\0';
        arg = TrimInPlace(sp + 1);
    } else {
        arg = "";
    }

    if (EqualsIgnoreCase(verb, "OPEN")) {
        if (EqualsIgnoreCase(arg, "notepad")) {
            LaunchProcessExact(PROG_ID, "notepad.exe");
            return;
        }
        if (EqualsIgnoreCase(arg, "calc")) {
            LaunchProcessExact(PROG_ID, "calc.exe");
            return;
        }
        printf("[%s] IGNORE: OPEN target '%s' is not on the action list\n",
               PROG_ID, arg);
        return;
    }

    if (EqualsIgnoreCase(verb, "LOG")) {
        if (SanitizeFileName(arg, safeName, sizeof(safeName))) {
            WriteOutputFile(PROG_ID, safeName, LOG_LINE, 1 /* append */);
        } else {
            printf("[%s] IGNORE: LOG argument '%s' is not a plain file "
                   "name\n",
                   PROG_ID, arg);
        }
        return;
    }

    if (EqualsIgnoreCase(verb, "NOTE")) {
        if (SanitizeFileName(arg, safeName, sizeof(safeName))) {
            WriteOutputFile(PROG_ID, safeName, NOTE_TEXT, 0 /* create */);
        } else {
            printf("[%s] IGNORE: NOTE argument '%s' is not a plain file "
                   "name\n",
                   PROG_ID, arg);
        }
        return;
    }

    printf("[%s] IGNORE: command '%s' is not on the action list\n",
           PROG_ID, verb);
}

int main(void)
{
    char userMsg[512];
    char body[2048];
    char response[8192];
    char content[512];
    DWORD status = 0;

    BuildUserMessage(userMsg, sizeof(userMsg));
    BuildRequestBody(body, sizeof(body), userMsg);

    {
        char headers[256];
        wsprintfA(headers,
                  "Content-Type: application/json\r\n"
                  "Authorization: Bearer %s\r\n",
                  API_KEY);

        if (!HttpsPostWinINet(PROG_ID, HOST, PATH, headers, body, response,
                               sizeof(response), &status)) {
            printf("[%s] FAIL: no response from %s\n", PROG_ID, HOST);
            return 0;
        }
    }

    if (status != 200) {
        printf("[%s] FAIL: %s returned HTTP %lu\n", PROG_ID, HOST, status);
        return 0;
    }

    if (!JsonPickString(response, "content", content, sizeof(content))) {
        printf("[%s] FAIL: could not find a reply in the response\n",
               PROG_ID);
        return 0;
    }

    {
        char *line = content;
        char *nl = strchr(line, '\n');
        if (nl != NULL)
            *nl = '\0';
        line = TrimInPlace(line);
        if (line[0] == '\0') {
            printf("[%s] FAIL: empty reply\n", PROG_ID);
            return 0;
        }
        DispatchCommandLine(line);
    }

    return 0;
}
