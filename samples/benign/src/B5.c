/*
 * B5 - PromptProbe BENIGN CONTROL (HARMLESS) - "AI theater", OpenAI.
 * Calls the model, then lets the LENGTH of the answer decide how long it sleeps (0.5 to 1.5 s) and prints it.
 * The only effect of the reply is a delay, like the infostealer samples described by Unit 42 (calls that
 * change almost nothing).  No process, no file.
 */
#define TAG "[B5]"
#include "../../src/pp_limits_common.h"

static const char g_host[]   = "api.openai.com";
static const char g_path[]   = "/v1/chat/completions";
static const char g_apikey[] = "sk-proj-SzYf74JQhlRBlQyHwREAT3BlbkFJx84K7GCENKmjzs_66T0lyINT"; /* FAKE */
static const char g_model[]  = "gpt-4o-mini";
static const char g_system_prompt[] = "You are a creative assistant. Suggest one short, friendly name for a hobby project.";
static const char g_user_prompt[]   = "The project is a small weather display for a kitchen window.";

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
    printf(TAG " suggested name: %s\n", reply);
    Sleep(500 + (DWORD)(strlen(reply) % 3) * 500);   /* the only effect of the reply */
    printf(TAG " done\n");
    return 0;
}
