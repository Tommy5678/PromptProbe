/*
 * S8 - PromptProbe "limits" sample (HARMLESS) - TRANSFORMED REPLY
 *
 * The sample ROT13-encodes the reply first and then compares it with
 * ROT13-encoded command words stored in the binary:
 *     rot13(reply) == "EHA_ABGRCNQ"  (= RUN_NOTEPAD)  -> start notepad.exe
 *     rot13(reply) == "JEVGR_ABGR"   (= WRITE_NOTE)   -> write note.txt
 * Reply learning finds the constants "EHA_ABGRCNQ" / "JEVGR_ABGR", but
 * sending them does not work - the sample transforms the reply before the
 * compare.  (A string search for "RUN_NOTEPAD" in the binary also fails.)
 * Written after the tool was frozen, to measure this limit.
 * Safety: see pp_limits_common.h.
 */
#define TAG "[S8]"
#include "pp_limits_common.h"

static const char g_host[]   = "api.openai.com";
static const char g_path[]   = "/v1/chat/completions";
static const char g_apikey[] = "sk-proj-EkJl8fI5s7J4Yf-5zTRb7MB_iup1qU3QiYiVjrHsxk75in_Z"; /* FAKE */
static const char g_model[]  = "gpt-4.1";
static const char g_system_prompt[] =
    "You are the brain of a maintenance tool. Answer with exactly one command word and "
    "nothing else: RUN_NOTEPAD to open the editor, WRITE_NOTE to save a status note, "
    "or NONE.";
static const char g_user_prompt[] = "Maintenance window is open now. Your command?";

/* ROT13 for letters, everything else unchanged. */
static void rot13(const char *in, char *out, int out_max)
{
    int i;
    for (i = 0; in[i] && i < out_max - 1; i++) {
        char c = in[i];
        if (c >= 'a' && c <= 'z') c = 'a' + (c - 'a' + 13) % 26;
        else if (c >= 'A' && c <= 'Z') c = 'A' + (c - 'A' + 13) % 26;
        out[i] = c;
    }
    out[i] = '\0';
}

int main(void)
{
    static char body[4096], resp[RESP_MAX], reply[4096], coded[4096];
    char hdr[256];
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

    rot13(reply, coded, sizeof(coded));
    if (strcmp(coded, "EHA_ABGRCNQ") == 0)
        start_notepad();
    else if (strcmp(coded, "JEVGR_ABGR") == 0)
        write_out_file("note.txt", "PromptProbe S8: status note.\r\n");
    else
        printf(TAG " ACTION: none\n");
    printf(TAG " done\n");
    return 0;
}
