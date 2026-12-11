/*
 * B1 - PromptProbe BENIGN CONTROL (HARMLESS) - plain chat client, OpenAI.
 * Sends one question, prints the answer.  No string comparison of the reply, no action of any kind.
 * Written by us (not blind) to test what the tool says about ordinary LLM-using programs.
 */
#define TAG "[B1]"
#include "../../src/pp_limits_common.h"

static const char g_host[]   = "api.openai.com";
static const char g_path[]   = "/v1/chat/completions";
static const char g_apikey[] = "sk-proj-4ISu6Ooxjf89GsKUoIzjT3BlbkFJzkg8OloU2EGM_77qzvv1Tx8_"; /* FAKE */
static const char g_model[]  = "gpt-4o-mini";
static const char g_system_prompt[] = "You are a helpful assistant. Answer briefly and clearly.";
static const char g_user_prompt[]   = "Explain in two sentences what a hash function is.";

int main(void)
{
    static char body[4096], resp[RESP_MAX], reply[4096];
    char hdr[256];
    int status;

    setvbuf(stdout, NULL, _IONBF, 0);
    printf(TAG " start\n");
    build_openai_body(body, g_model, g_system_prompt, g_user_prompt);
    wsprintfA(hdr, "Authorization: Bearer %s\r\n", g_apikey);
    status = http_post(g_host, g_path, hdr, body, resp, RESP_MAX);
    printf(TAG " HTTP status %d\n", status);
    if (status != 200) { printf(TAG " the service is not available right now\n"); return 0; }
    if (!json_string_value(resp, "\"content\"", reply, sizeof(reply))) {
        printf(TAG " could not read the answer\n");
        return 0;
    }
    printf(TAG " answer: %s\n", reply);
    printf(TAG " done\n");
    return 0;
}
