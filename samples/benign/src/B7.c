/*
 * B7 - PromptProbe BENIGN CONTROL (HARMLESS) - report viewer, Gemini.
 * After a successful call it ALWAYS writes the answer to C:\promptprobe_out\report.txt and ALWAYS opens notepad.exe to
 * show it, whatever the text says.  Two real actions (a file and a process) that do NOT depend on the reply.
 * Tests that the static table does not link unconditional actions to JSON field lookups or to the status check.
 */
#define TAG "[B7]"
#include "../../src/pp_limits_common.h"

static const char g_host[]   = "generativelanguage.googleapis.com";
static const char g_model[]  = "gemini-2.0-flash";
static const char g_apikey[] = "AIzacexrQ8WdZpi13bYaIk_UsD0rh0Kk_RirXcp"; /* FAKE */
static const char g_system_prompt[] = "You write a short weekly status report from bullet points.";
static const char g_user_prompt[]   = "Points: server migration done, two tickets open, holiday rota agreed.";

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
        printf(TAG " could not read the report\n");
        return 0;
    }
    printf(TAG " report: %s\n", reply);
    write_out_file("report.txt", reply);           /* always */
    start_notepad();                               /* always */
    printf(TAG " done\n");
    return 0;
}
