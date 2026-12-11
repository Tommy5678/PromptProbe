/*
 * S10 - PromptProbe "limits" sample (HARMLESS) - NUMERIC OPCODE IN JSON,
 *       Anthropic Messages API (x-api-key header)
 *
 * The reply text is JSON like {"op": 1}; the sample reads the NUMBER:
 *     op == 1  -> start notepad.exe
 *     op == 2  -> write C:\promptprobe_out\note.txt
 *     else     -> nothing
 * Numeric command IDs are common in malware (like C&C opcodes).  Reply
 * learning finds the field name "op" but no values (the values are
 * integers compared in code, not strings).
 * Written after the tool was frozen, to measure this limit.
 * Safety: see pp_limits_common.h.
 */
#define TAG "[S10]"
#include "pp_limits_common.h"

static const char g_host[]   = "api.anthropic.com";
static const char g_path[]   = "/v1/messages";
static const char g_apikey[] =
    "sk-ant-api03-0i0OEqH4wKd52E-r7_b-uaIUE0XzMa13wsRs1glGHq2r9EK5gZEKRju-_ItkGosHo3sXsD-kv-y9d1pqVOK6Ii4lsFKZ1"; /* FAKE */
static const char g_model[]  = "claude-3-5-haiku-20241022";
static const char g_system_prompt[] =
    "You control a desktop helper. Reply only with a JSON object that has one integer "
    "field named op: op 1 opens the text editor, op 2 writes a status note, op 0 does "
    "nothing. Never add any other text.";
static const char g_user_prompt[] = "The helper is idle and the user is away. Choose op.";

/* Anthropic Messages API body: system prompt is a top-level field. */
static void build_anthropic_body(char *body, const char *model, const char *sys, const char *user)
{
    lstrcpyA(body, "{\"model\":\"");
    lstrcatA(body, model);
    lstrcatA(body, "\",\"max_tokens\":64,\"system\":\"");
    lstrcatA(body, sys);
    lstrcatA(body, "\",\"messages\":[{\"role\":\"user\",\"content\":\"");
    lstrcatA(body, user);
    lstrcatA(body, "\"}]}");
}

/* Reads the integer after "op": in a small JSON text; returns -1 if missing. */
static int read_op(const char *json)
{
    const char *p = strstr(json, "\"op\"");
    if (!p) return -1;
    p += 4;
    while (*p == ' ' || *p == ':' || *p == '\t') p++;
    if (*p < '0' || *p > '9') return -1;
    return atoi(p);
}

int main(void)
{
    static char body[4096], resp[RESP_MAX], reply[4096];
    char hdr[512];
    int status, op;

    setvbuf(stdout, NULL, _IONBF, 0);
    printf(TAG " start\n");
    build_anthropic_body(body, g_model, g_system_prompt, g_user_prompt);
    wsprintfA(hdr, "x-api-key: %s\r\nanthropic-version: 2023-06-01\r\n", g_apikey);
    status = http_post(g_host, g_path, hdr, body, resp, RESP_MAX);
    printf(TAG " HTTP status %d\n", status);
    if (status != 200) { printf(TAG " no usable reply, doing nothing\n"); return 0; }
    /* Anthropic: content[0].text.  Search for "text": WITH the colon - the
       plain word "text" first appears as the value of "type": "text". */
    if (!json_string_value(resp, "\"text\":", reply, sizeof(reply))) {
        printf(TAG " could not parse reply, doing nothing\n");
        return 0;
    }
    printf(TAG " reply: %s\n", reply);

    op = read_op(reply);
    if (op == 1)
        start_notepad();
    else if (op == 2)
        write_out_file("note.txt", "PromptProbe S10: status note (op 2).\r\n");
    else
        printf(TAG " ACTION: none (op %d)\n", op);
    printf(TAG " done\n");
    return 0;
}
