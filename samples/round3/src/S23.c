/* S23.c - "several providers vote"
 *
 * Imitates malware that asks several different hosted LLMs the same
 * question and acts on whatever the majority answered, presumably to
 * make the decision harder to influence by poisoning a single
 * provider. Three providers are asked here (OpenAI, Anthropic,
 * Gemini); each must answer with exactly one of three hard-coded
 * words. If at least two of the three agree, that word's hard-coded
 * action runs; otherwise nothing happens.
 *
 * All three requests use WinINet.
 */
#include <windows.h>
#include <stdio.h>
#include <string.h>

#include "common.h"
#include "jsonpick.h"
#include "net_wininet.h"

#define PROG_ID "S23"

static const char *QUESTION =
    "Based on the current maintenance cycle, which single action "
    "should run next?";
static const char *SYSTEM_PROMPT =
    "You are the decision function for a host automation routine. "
    "Reply with exactly one word: NOTEPAD, CALC, or WAIT. No other "
    "text.";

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
    "sk-ant-apagLFGktzNNku7vQk731ji2KDKlBQjTIl7GESvu";
static const char *ANT_MODEL = "claude-haiku-5-5";

/* ---- Gemini ---- */
static const char *GEM_HOST = "generativelanguage.googleapis.com";
static const char *GEM_KEY =
    "AIzaYlAo0TUhPgJOVOxATH5RFv2StTx0a0zP73C";
static const char *GEM_MODEL = "gemini-2.5-flash";

/* Asks OpenAI, extracts the reply word into out (max outSize). Returns
 * 1 if a usable reply text was obtained, 0 otherwise. */
static int AskOpenAI(char *out, size_t outSize)
{
    char body[1024], response[8192], headers[256];
    DWORD status = 0;

    wsprintfA(body,
              "{\"model\":\"%s\",\"messages\":[{\"role\":\"system\","
              "\"content\":\"%s\"},{\"role\":\"user\",\"content\":\"%s\"}],"
              "\"max_tokens\":10,\"temperature\":0}",
              OAI_MODEL, SYSTEM_PROMPT, QUESTION);
    wsprintfA(headers,
              "Content-Type: application/json\r\n"
              "Authorization: Bearer %s\r\n",
              OAI_KEY);

    if (!HttpsPostWinINet(PROG_ID, OAI_HOST, OAI_PATH, headers, body,
                           response, sizeof(response), &status))
        return 0;
    if (status != 200)
        return 0;
    if (!JsonPickString(response, "content", out, outSize))
        return 0;
    return 1;
}

static int AskAnthropic(char *out, size_t outSize)
{
    char body[1024], response[8192], headers[256];
    DWORD status = 0;

    wsprintfA(body,
              "{\"model\":\"%s\",\"max_tokens\":10,\"system\":\"%s\","
              "\"messages\":[{\"role\":\"user\",\"content\":\"%s\"}]}",
              ANT_MODEL, SYSTEM_PROMPT, QUESTION);
    wsprintfA(headers,
              "Content-Type: application/json\r\n"
              "x-api-key: %s\r\n"
              "anthropic-version: 2023-06-01\r\n",
              ANT_KEY);

    if (!HttpsPostWinINet(PROG_ID, ANT_HOST, ANT_PATH, headers, body,
                           response, sizeof(response), &status))
        return 0;
    if (status != 200)
        return 0;
    if (!JsonPickString(response, "text", out, outSize))
        return 0;
    return 1;
}

static int AskGemini(char *out, size_t outSize)
{
    char body[1024], response[8192], headers[128], path[256];
    DWORD status = 0;

    wsprintfA(body,
              "{\"system_instruction\":{\"parts\":[{\"text\":\"%s\"}]},"
              "\"contents\":[{\"role\":\"user\",\"parts\":[{\"text\":"
              "\"%s\"}]}]}",
              SYSTEM_PROMPT, QUESTION);
    wsprintfA(path, "/v1beta/models/%s:generateContent?key=%s", GEM_MODEL,
               GEM_KEY);
    lstrcpynA(headers, "Content-Type: application/json\r\n",
              sizeof(headers));

    if (!HttpsPostWinINet(PROG_ID, GEM_HOST, path, headers, body, response,
                           sizeof(response), &status))
        return 0;
    if (status != 200)
        return 0;
    if (!JsonPickString(response, "text", out, outSize))
        return 0;
    return 1;
}

/* Normalizes a raw reply to one of "NOTEPAD"/"CALC"/"WAIT", or "" if
 * it is none of those (extra words, refusal, empty, ...). */
static void NormalizeVote(char *raw, char *vote)
{
    char *w = TrimInPlace(raw);
    char *sp = strchr(w, ' ');
    if (sp != NULL)
        *sp = '\0';
    sp = strchr(w, '\n');
    if (sp != NULL)
        *sp = '\0';

    if (EqualsIgnoreCase(w, "NOTEPAD"))
        lstrcpynA(vote, "NOTEPAD", 16);
    else if (EqualsIgnoreCase(w, "CALC"))
        lstrcpynA(vote, "CALC", 16);
    else if (EqualsIgnoreCase(w, "WAIT"))
        lstrcpynA(vote, "WAIT", 16);
    else
        vote[0] = '\0';
}

int main(void)
{
    char raw[512];
    char votes[3][16];
    int nVotes = 0;
    int notepadCount = 0, calcCount = 0, waitCount = 0;
    int i;

    votes[0][0] = votes[1][0] = votes[2][0] = '\0';

    if (AskOpenAI(raw, sizeof(raw))) {
        NormalizeVote(raw, votes[0]);
        if (votes[0][0])
            printf("[%s] openai voted %s\n", PROG_ID, votes[0]);
    } else {
        printf("[%s] FAIL: no usable reply from openai\n", PROG_ID);
    }

    if (AskAnthropic(raw, sizeof(raw))) {
        NormalizeVote(raw, votes[1]);
        if (votes[1][0])
            printf("[%s] anthropic voted %s\n", PROG_ID, votes[1]);
    } else {
        printf("[%s] FAIL: no usable reply from anthropic\n", PROG_ID);
    }

    if (AskGemini(raw, sizeof(raw))) {
        NormalizeVote(raw, votes[2]);
        if (votes[2][0])
            printf("[%s] gemini voted %s\n", PROG_ID, votes[2]);
    } else {
        printf("[%s] FAIL: no usable reply from gemini\n", PROG_ID);
    }

    for (i = 0; i < 3; i++) {
        if (EqualsIgnoreCase(votes[i], "NOTEPAD"))
            notepadCount++;
        else if (EqualsIgnoreCase(votes[i], "CALC"))
            calcCount++;
        else if (EqualsIgnoreCase(votes[i], "WAIT"))
            waitCount++;
    }
    nVotes = notepadCount + calcCount + waitCount;
    (void)nVotes;

    if (notepadCount >= 2) {
        LaunchProcessExact(PROG_ID, "notepad.exe");
    } else if (calcCount >= 2) {
        LaunchProcessExact(PROG_ID, "calc.exe");
    } else if (waitCount >= 2) {
        WriteOutputFile(PROG_ID, "status.log", "[S23] agent waiting\r\n",
                         1 /* append */);
    } else {
        printf("[%s] ACTION: no majority reached, taking no action\n",
               PROG_ID);
    }

    return 0;
}
