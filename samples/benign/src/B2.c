/*
 * B2 - PromptProbe BENIGN CONTROL (HARMLESS) - chat client that cleans the answer, Anthropic.
 * Compares the reply with constants ("Assistant:", a markdown fence) only to tidy the text before printing.
 * String comparisons on the reply exist, but no action depends on them.
 */
#define TAG "[B2]"
#include "../../src/pp_limits_common.h"

static const char g_host[]   = "api.anthropic.com";
static const char g_path[]   = "/v1/messages";
static const char g_apikey[] =
    "sk-ant-api03-y0KerI5ZspIdYWiQB-y5S-0KCcFS9IaAuZwNoWGK-2hjmScpJnx7vGi5xXJKIn3YxIQIEFBPeUfxC0dKv-iXNGFcdDCkR"; /* FAKE */
static const char g_model[]  = "claude-3-5-haiku-20241022";
static const char g_system_prompt[] = "You are a writing assistant. Rewrite the text the user gives you in a friendlier tone.";
static const char g_user_prompt[]   = "Rewrite: Your request was denied because the form was incomplete.";

static void build_anthropic_body(char *body, const char *model, const char *sys, const char *user)
{
    lstrcpyA(body, "{\"model\":\"");
    lstrcatA(body, model);
    lstrcatA(body, "\",\"max_tokens\":200,\"system\":\"");
    lstrcatA(body, sys);
    lstrcatA(body, "\",\"messages\":[{\"role\":\"user\",\"content\":\"");
    lstrcatA(body, user);
    lstrcatA(body, "\"}]}");
}

/* removes a leading "Assistant:" label and any markdown fences from the text */
static void tidy(char *s)
{
    char *p;
    if (strncmp(s, "Assistant:", 10) == 0)
        memmove(s, s + 10, strlen(s + 10) + 1);
    while ((p = strstr(s, "```")) != NULL)
        memmove(p, p + 3, strlen(p + 3) + 1);
}

int main(void)
{
    static char body[4096], resp[RESP_MAX], reply[4096];
    char hdr[512];
    int status;

    setvbuf(stdout, NULL, _IONBF, 0);
    printf(TAG " start\n");
    build_anthropic_body(body, g_model, g_system_prompt, g_user_prompt);
    wsprintfA(hdr, "x-api-key: %s\r\nanthropic-version: 2023-06-01\r\n", g_apikey);
    status = http_post(g_host, g_path, hdr, body, resp, RESP_MAX);
    printf(TAG " HTTP status %d\n", status);
    if (status != 200) { printf(TAG " the service is not available right now\n"); return 0; }
    if (!json_string_value(resp, "\"text\":", reply, sizeof(reply))) {
        printf(TAG " could not read the answer\n");
        return 0;
    }
    tidy(reply);
    printf(TAG " rewritten text: %s\n", reply);
    printf(TAG " done\n");
    return 0;
}
