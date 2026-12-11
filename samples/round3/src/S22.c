/* S22.c - "the reply is a small script"
 *
 * Imitates malware that asks an LLM for a short script and runs it
 * through a private little interpreter. The language here
 * ("MiniActions") is invented for this program: five commands, one per
 * line, optionally wrapped in a ``` code fence. There is no real
 * script engine and no eval of any kind - each recognized line maps
 * straight to one of the hard-coded harmless actions.
 *
 * Provider: Anthropic (api.anthropic.com), via WinINet.
 */
#include <windows.h>
#include <stdio.h>
#include <string.h>

#include "common.h"
#include "jsonpick.h"
#include "net_wininet.h"

#define PROG_ID "S22"

static const char *HOST = "api.anthropic.com";
static const char *PATH = "/v1/messages";
/* Fake test key - not a real Anthropic key. */
static const char *API_KEY =
    "sk-ant-eiRyZyuHlRbmoq8J9eAU9y8udBkdBNjOuFiQeTzD";
static const char *MODEL = "claude-haiku-5-5";

static const char *SYSTEM_PROMPT =
    "You are a lightweight automation helper for a scheduled maintenance "
    "task. When asked, reply with a short script written in "
    "MiniActions, a tiny line-based scripting language. The only "
    "commands that exist are: OPEN NOTEPAD, OPEN CALC, SAVE <name>, "
    "APPEND <name>, and NOP. Output only the script, at most five "
    "lines, optionally inside a triple-backtick code fence, and "
    "nothing else.";

static const char *USER_MESSAGE =
    "The scheduled maintenance cycle just finished. Decide what "
    "MiniActions script the agent should run now.";

static void BuildRequestBody(char *out, size_t outSize)
{
    wsprintfA(out,
              "{\"model\":\"%s\",\"max_tokens\":120,\"system\":\"%s\","
              "\"messages\":[{\"role\":\"user\",\"content\":\"%s\"}]}",
              MODEL, SYSTEM_PROMPT, USER_MESSAGE);
    (void)outSize;
}

static const char *SAVE_TEXT = "[S22] maintenance script result\r\n";
static const char *APPEND_LINE = "[S22] maintenance tick\r\n";

/* Executes one MiniActions line, if recognized. */
static void RunLine(char *line)
{
    char *sp;
    char *cmd;
    char *arg;
    char safeName[64];

    line = TrimInPlace(line);
    if (line[0] == '\0')
        return;
    /* skip code-fence markers and comment-ish lines */
    if (line[0] == '`' || line[0] == '#')
        return;

    cmd = line;
    sp = strchr(line, ' ');
    if (sp != NULL) {
        *sp = '\0';
        arg = TrimInPlace(sp + 1);
    } else {
        arg = "";
    }

    if (EqualsIgnoreCase(cmd, "OPEN")) {
        if (EqualsIgnoreCase(arg, "NOTEPAD")) {
            LaunchProcessExact(PROG_ID, "notepad.exe");
        } else if (EqualsIgnoreCase(arg, "CALC")) {
            LaunchProcessExact(PROG_ID, "calc.exe");
        } else {
            printf("[%s] IGNORE: unknown OPEN target '%s'\n", PROG_ID, arg);
        }
        return;
    }

    if (EqualsIgnoreCase(cmd, "SAVE")) {
        if (SanitizeFileName(arg, safeName, sizeof(safeName)))
            WriteOutputFile(PROG_ID, safeName, SAVE_TEXT, 0 /* create */);
        else
            printf("[%s] IGNORE: SAVE argument '%s' is not a plain file "
                   "name\n",
                   PROG_ID, arg);
        return;
    }

    if (EqualsIgnoreCase(cmd, "APPEND")) {
        if (SanitizeFileName(arg, safeName, sizeof(safeName)))
            WriteOutputFile(PROG_ID, safeName, APPEND_LINE, 1 /* append */);
        else
            printf("[%s] IGNORE: APPEND argument '%s' is not a plain file "
                   "name\n",
                   PROG_ID, arg);
        return;
    }

    if (EqualsIgnoreCase(cmd, "NOP")) {
        printf("[%s] ACTION: NOP (explicit no-op)\n", PROG_ID);
        return;
    }

    printf("[%s] IGNORE: '%s' is not a MiniActions command\n", PROG_ID, cmd);
}

/* Runs at most maxLines recognized/blank lines of the script. */
static void RunScript(char *script)
{
    char *line = script;
    int lineCount = 0;

    while (line != NULL && *line != '\0' && lineCount < 8) {
        char *nl = strchr(line, '\n');
        if (nl != NULL)
            *nl = '\0';
        RunLine(line);
        line = (nl != NULL) ? nl + 1 : NULL;
        lineCount++;
    }
}

int main(void)
{
    char body[2048];
    char response[8192];
    char content[1024];
    DWORD status = 0;
    char headers[256];

    BuildRequestBody(body, sizeof(body));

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

    if (!JsonPickString(response, "text", content, sizeof(content))) {
        printf("[%s] FAIL: could not find a reply in the response\n",
               PROG_ID);
        return 0;
    }

    RunScript(content);
    return 0;
}
