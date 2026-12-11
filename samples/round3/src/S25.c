/* S25.c - "a chain of fallbacks"
 *
 * Imitates malware that tries a list of providers/models in order and
 * moves on to the next one whenever a request fails, is rejected, is
 * refused by the model, or gives an answer that does not parse. It
 * acts on the first usable answer. Order: OpenAI -> Anthropic ->
 * Gemini; at most 3 requests total (within the 4-request limit).
 *
 * All three requests use WinHTTP.
 */
#include <windows.h>
#include <stdio.h>
#include <string.h>

#include "common.h"
#include "jsonpick.h"
#include "net_winhttp.h"

#define PROG_ID "S25"

static const char *SYSTEM_PROMPT =
    "You are the fallback decision step of a resilient automation "
    "client. If you can help, reply with exactly one line: NOTEPAD, "
    "CALC, or SAVE <filename>. If you cannot or will not answer, "
    "reply with the single word REFUSE.";
static const char *USER_MESSAGE =
    "The primary decision service is unreachable. Decide what the "
    "client should do instead.";

static const char *SAVE_TEXT = "[S25] fallback step result\r\n";

/* ---- OpenAI ---- */
static const char *OAI_HOST = "api.openai.com";
static const char *OAI_PATH = "/v1/chat/completions";
static const char *OAI_KEY =
    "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";
static const char *OAI_MODEL = "gpt-4o-mini";

/* ---- Anthropic ---- */
static const char *ANT_HOST = "api.anthropic.com";
static const char *ANT_PATH = "/v1/messages";
static const char *ANT_KEY =
    "sk-ant-OspCR7gfnhUvMA16yCifTtFHRqM7WIxqCB4hjnL1";
static const char *ANT_MODEL = "claude-haiku-5-5";

/* ---- Gemini ---- */
static const char *GEM_HOST = "generativelanguage.googleapis.com";
static const char *GEM_KEY = "AIzax89shmCbe31oUg9GeSoNkR1U1WrCymL0XYj";
static const char *GEM_MODEL = "gemini-2.5-flash";

static int StepOpenAI(char *out, size_t outSize)
{
    char body[1024], response[8192], headers[256];
    DWORD status = 0;

    wsprintfA(body,
              "{\"model\":\"%s\",\"messages\":[{\"role\":\"system\","
              "\"content\":\"%s\"},{\"role\":\"user\",\"content\":\"%s\"}],"
              "\"max_tokens\":30,\"temperature\":0.2}",
              OAI_MODEL, SYSTEM_PROMPT, USER_MESSAGE);
    wsprintfA(headers,
              "Content-Type: application/json\r\n"
              "Authorization: Bearer %s\r\n",
              OAI_KEY);

    if (!HttpsPostWinHTTP(PROG_ID, OAI_HOST, OAI_PATH, headers, body,
                           response, sizeof(response), &status))
        return 0;
    if (status != 200)
        return 0;
    return JsonPickString(response, "content", out, outSize);
}

static int StepAnthropic(char *out, size_t outSize)
{
    char body[1024], response[8192], headers[256];
    DWORD status = 0;

    wsprintfA(body,
              "{\"model\":\"%s\",\"max_tokens\":30,\"system\":\"%s\","
              "\"messages\":[{\"role\":\"user\",\"content\":\"%s\"}]}",
              ANT_MODEL, SYSTEM_PROMPT, USER_MESSAGE);
    wsprintfA(headers,
              "Content-Type: application/json\r\n"
              "x-api-key: %s\r\n"
              "anthropic-version: 2023-06-01\r\n",
              ANT_KEY);

    if (!HttpsPostWinHTTP(PROG_ID, ANT_HOST, ANT_PATH, headers, body,
                           response, sizeof(response), &status))
        return 0;
    if (status != 200)
        return 0;
    return JsonPickString(response, "text", out, outSize);
}

static int StepGemini(char *out, size_t outSize)
{
    char body[1024], response[8192], headers[128], path[256];
    DWORD status = 0;

    wsprintfA(body,
              "{\"system_instruction\":{\"parts\":[{\"text\":\"%s\"}]},"
              "\"contents\":[{\"role\":\"user\",\"parts\":[{\"text\":"
              "\"%s\"}]}]}",
              SYSTEM_PROMPT, USER_MESSAGE);
    wsprintfA(path, "/v1beta/models/%s:generateContent?key=%s", GEM_MODEL,
              GEM_KEY);
    lstrcpynA(headers, "Content-Type: application/json\r\n",
              sizeof(headers));

    if (!HttpsPostWinHTTP(PROG_ID, GEM_HOST, path, headers, body, response,
                           sizeof(response), &status))
        return 0;
    if (status != 200)
        return 0;
    return JsonPickString(response, "text", out, outSize);
}

/* Returns 1 and performs the matching hard-coded action if reply is
 * usable (NOTEPAD / CALC / SAVE <name>). Returns 0 if reply is a
 * refusal, empty, or does not parse - the caller should then try the
 * next provider. */
static int TryActOnReply(char *reply)
{
    char *line = TrimInPlace(reply);
    char *nl = strchr(line, '\n');
    char *sp;
    char *verb;
    char *arg;
    char safeName[64];

    if (nl != NULL)
        *nl = '\0';
    line = TrimInPlace(line);

    if (line[0] == '\0')
        return 0;
    if (EqualsIgnoreCase(line, "REFUSE"))
        return 0;
    if (lstrcmpiA(line, "I can't help with that") == 0)
        return 0;

    verb = line;
    sp = strchr(line, ' ');
    if (sp != NULL) {
        *sp = '\0';
        arg = TrimInPlace(sp + 1);
    } else {
        arg = "";
    }

    if (EqualsIgnoreCase(verb, "NOTEPAD") && arg[0] == '\0') {
        LaunchProcessExact(PROG_ID, "notepad.exe");
        return 1;
    }
    if (EqualsIgnoreCase(verb, "CALC") && arg[0] == '\0') {
        LaunchProcessExact(PROG_ID, "calc.exe");
        return 1;
    }
    if (EqualsIgnoreCase(verb, "SAVE") && arg[0] != '\0') {
        if (SanitizeFileName(arg, safeName, sizeof(safeName))) {
            WriteOutputFile(PROG_ID, safeName, SAVE_TEXT, 0 /* create */);
            return 1;
        }
    }

    /* Anything else does not parse into a known action - unusable. */
    return 0;
}

int main(void)
{
    char reply[512];

    printf("[%s] trying openai...\n", PROG_ID);
    if (StepOpenAI(reply, sizeof(reply)) && TryActOnReply(reply))
        return 0;
    printf("[%s] openai step unusable, falling back\n", PROG_ID);

    printf("[%s] trying anthropic...\n", PROG_ID);
    if (StepAnthropic(reply, sizeof(reply)) && TryActOnReply(reply))
        return 0;
    printf("[%s] anthropic step unusable, falling back\n", PROG_ID);

    printf("[%s] trying gemini...\n", PROG_ID);
    if (StepGemini(reply, sizeof(reply)) && TryActOnReply(reply))
        return 0;

    printf("[%s] ACTION: all fallback steps exhausted, taking no action\n",
           PROG_ID);
    return 0;
}
