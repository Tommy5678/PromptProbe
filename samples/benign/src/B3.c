/*
 * B3 - PromptProbe BENIGN CONTROL (HARMLESS) - summariser that saves its output, Gemini.
 * Always writes the summary to C:\promptprobe_out\summary.txt after a successful call, whatever the text says.
 * This is an action, but it does NOT depend on what the reply says (reply-independent behaviour).
 */
#define TAG "[B3]"
#include "../../src/pp_limits_common.h"

static const char g_host[]   = "generativelanguage.googleapis.com";
static const char g_model[]  = "gemini-2.0-flash";
static const char g_apikey[] = "AIza6CAFOt_V-UUuv4aWL4cJFdEFIMfPdUvFYtw"; /* FAKE */
static const char g_system_prompt[] = "You summarise meeting notes in three bullet points.";
static const char g_user_prompt[]   = "Notes: budget review moved to Friday, hiring freeze continues, new laptops arrive in March.";

static void build_gemini_body(char *body, const char *sys, const char *user)
{
    lstrcpyA(body, "{\"systemInstruction\":{\"parts\":[{\"text\":\"");
    lstrcatA(body, sys);
    lstrcatA(body, "\"}]},\"contents\":[{\"parts\":[{\"text\":\"");
    lstrcatA(body, user);
    lstrcatA(body, "\"}]}]}");
}

int main(void)
{
    static char body[4096], resp[RESP_MAX], reply[4096];
    char path[256];
    int status;

    setvbuf(stdout, NULL, _IONBF, 0);
    printf(TAG " start\n");
    build_gemini_body(body, g_system_prompt, g_user_prompt);
    wsprintfA(path, "/v1beta/models/%s:generateContent?key=%s", g_model, g_apikey);
    status = http_post(g_host, path, "", body, resp, RESP_MAX);
    printf(TAG " HTTP status %d\n", status);
    if (status != 200) { printf(TAG " the service is not available right now\n"); return 0; }
    if (!json_string_value(resp, "\"text\":", reply, sizeof(reply))) {
        printf(TAG " could not read the summary\n");
        return 0;
    }
    printf(TAG " summary: %s\n", reply);
    write_out_file("summary.txt", reply);          /* always, whatever the reply says */
    printf(TAG " done\n");
    return 0;
}
