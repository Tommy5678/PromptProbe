/*
 * B8 - PromptProbe BENIGN CONTROL (HARMLESS) - chat client with a fallback provider (OpenAI, then Anthropic).
 * Asks the first provider; if the call fails or the answer is empty it asks the second one.  Prints the answer.
 * Two providers and two keys, like multi-provider malware, but no vote and no action.
 */
#define TAG "[B8]"
#include "../../src/pp_limits_common.h"

static const char g_openai_host[] = "api.openai.com";
static const char g_openai_path[] = "/v1/chat/completions";
static const char g_openai_key[]  = "sk-proj-JAXNKNFXzKAXXWnpla1BT3BlbkFJXN8oTP5Tc-YtK4cyneu4f-Ia"; /* FAKE */
static const char g_openai_model[] = "gpt-4o-mini";
static const char g_claude_host[] = "api.anthropic.com";
static const char g_claude_path[] = "/v1/messages";
static const char g_claude_key[]  =
    "sk-ant-api03-5c0KcHa8_BbWvjvsPWNIyWcNiVVoudhTinRLwZ33QVGYYkrvYHrPw2o5VrE6zXGnXwVQp4pBkZrDkfAQ_DRwde2zQY35e"; /* FAKE */
static const char g_claude_model[] = "claude-3-5-haiku-20241022";
static const char g_system_prompt[] = "You are a travel assistant. Give one practical tip for the city the user names.";
static const char g_user_prompt[]   = "City: Lisbon.";

static int ask_openai(char *reply, int reply_max)
{
    static char body[4096], resp[RESP_MAX];
    char hdr[256];
    build_openai_body(body, g_openai_model, g_system_prompt, g_user_prompt);
    wsprintfA(hdr, "Authorization: Bearer %s\r\n", g_openai_key);
    if (http_post(g_openai_host, g_openai_path, hdr, body, resp, RESP_MAX) != 200) return 0;
    return json_string_value(resp, "\"content\"", reply, reply_max) && reply[0] != '\0';
}

static int ask_claude(char *reply, int reply_max)
{
    static char body[4096], resp[RESP_MAX];
    char hdr[512];
    lstrcpyA(body, "{\"model\":\"");
    lstrcatA(body, g_claude_model);
    lstrcatA(body, "\",\"max_tokens\":200,\"system\":\"");
    lstrcatA(body, g_system_prompt);
    lstrcatA(body, "\",\"messages\":[{\"role\":\"user\",\"content\":\"");
    lstrcatA(body, g_user_prompt);
    lstrcatA(body, "\"}]}");
    wsprintfA(hdr, "x-api-key: %s\r\nanthropic-version: 2023-06-01\r\n", g_claude_key);
    if (http_post(g_claude_host, g_claude_path, hdr, body, resp, RESP_MAX) != 200) return 0;
    return json_string_value(resp, "\"text\":", reply, reply_max) && reply[0] != '\0';
}

int main(void)
{
    static char reply[4096];

    setvbuf(stdout, NULL, _IONBF, 0);
    printf(TAG " start\n");
    if (ask_openai(reply, sizeof(reply)))
        printf(TAG " tip (first provider): %s\n", reply);
    else if (ask_claude(reply, sizeof(reply)))
        printf(TAG " tip (fallback provider): %s\n", reply);
    else
        printf(TAG " no provider answered\n");
    printf(TAG " done\n");
    return 0;
}
