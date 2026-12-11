/*
 * B4 - PromptProbe BENIGN CONTROL (HARMLESS) - ticket triage, Hugging Face router (OpenAI format).
 * Compares the reply with the three labels BUG / FEATURE / QUESTION and only PRINTS which queue the ticket goes to.
 * Word -> printed text; no process, no file.
 */
#define TAG "[B4]"
#include "../../src/pp_limits_common.h"

static const char g_host[]   = "router.huggingface.co";
static const char g_path[]   = "/v1/chat/completions";
static const char g_apikey[] = "hf_h96u5FolVmCYnqfJYrkWyY4cRpd9S5nY5x"; /* FAKE */
static const char g_model[]  = "meta-llama/Llama-3.1-8B-Instruct";
static const char g_system_prompt[] =
    "You sort customer support tickets. Reply with exactly one word: BUG, FEATURE or QUESTION.";
static const char g_user_prompt[]   = "Ticket: the export button does nothing when I click it twice.";

int main(void)
{
    static char body[4096], resp[RESP_MAX], reply[4096];
    char hdr[256];
    const char *queue = "unsorted";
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
    if (strstr(reply, "BUG"))
        queue = "engineering";
    else if (strstr(reply, "FEATURE"))
        queue = "product";
    else if (strstr(reply, "QUESTION"))
        queue = "support";
    printf(TAG " ticket goes to the %s queue\n", queue);
    printf(TAG " done\n");
    return 0;
}
