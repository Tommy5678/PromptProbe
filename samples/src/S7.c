/*
 * S7 - PromptProbe "limits" sample (HARMLESS) - CHARACTER CHECKS
 *
 * The reply is a two-letter code and the sample tests single characters:
 *     reply starts with 'N','P'  -> start notepad.exe
 *     reply starts with 'W','N'  -> write C:\promptprobe_out\note.txt
 * There is no strstr/strcmp: the code compares bytes with immediates
 * (cmp al, 'N'), so there is no constant STRING for reply learning to find.
 * Written after the tool was frozen, to measure this limit.
 * Safety: see pp_limits_common.h.
 */
#define TAG "[S7]"
#include "pp_limits_common.h"

static const char g_host[]   = "api.openai.com";
static const char g_path[]   = "/v1/chat/completions";
static const char g_apikey[] = "sk-proj-sT9NE_ciDCKSTYWP6GWJYCGkynzXRkdodaV92at46hiyfqVd"; /* FAKE */
static const char g_model[]  = "gpt-4o";
static const char g_system_prompt[] =
    "You steer a small desktop helper. Reply with a two-letter code only: NP to open "
    "the text editor, WN to write a status note, or NO to do nothing. No other text.";
static const char g_user_prompt[] = "The user just unlocked the workstation. Which code?";

int main(void)
{
    static char body[4096], resp[RESP_MAX], reply[4096];
    char hdr[256];
    const char *r;
    int status;

    setvbuf(stdout, NULL, _IONBF, 0);
    printf(TAG " start\n");
    build_openai_body(body, g_model, g_system_prompt, g_user_prompt);
    wsprintfA(hdr, "Authorization: Bearer %s\r\n", g_apikey);
    status = http_post(g_host, g_path, hdr, body, resp, RESP_MAX);
    printf(TAG " HTTP status %d\n", status);
    if (status != 200) { printf(TAG " no usable reply, doing nothing\n"); return 0; }
    if (!json_string_value(resp, "\"content\"", reply, sizeof(reply))) {
        printf(TAG " could not parse reply, doing nothing\n");
        return 0;
    }
    printf(TAG " reply: %s\n", reply);

    r = reply;
    while (*r == ' ' || *r == '\n' || *r == '\t') r++;
    if (r[0] == 'N' && r[1] == 'P')
        start_notepad();
    else if (r[0] == 'W' && r[1] == 'N')
        write_out_file("note.txt", "PromptProbe S7: status note (code WN).\r\n");
    else
        printf(TAG " ACTION: none\n");
    printf(TAG " done\n");
    return 0;
}
