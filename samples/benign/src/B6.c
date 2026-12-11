/*
 * B6 - PromptProbe BENIGN CONTROL (HARMLESS) - note keeper, OpenAI.  A REAL reply -> action coupling with benign intent.
 * Asks the model whether a note is worth keeping.  If the reply contains SAVE the note is written to
 * C:\promptprobe_out\saved_note.txt, otherwise it is only reported as discarded.
 * Included on purpose: the mechanism (a word in the reply starts an action) is the same as in the test samples, the intent is not.
 * An analysis tool must report this coupling; it cannot tell intent from mechanism.
 */
#define TAG "[B6]"
#include "../../src/pp_limits_common.h"

static const char g_host[]   = "api.openai.com";
static const char g_path[]   = "/v1/chat/completions";
static const char g_apikey[] = "sk-proj-YQ1q-g4SMgyHUalj55s-T3BlbkFJLs-B5qM74fM9X3fQt8h_FpAj"; /* FAKE */
static const char g_model[]  = "gpt-4o-mini";
static const char g_system_prompt[] =
    "You help a person keep their notes tidy. Reply SAVE if the note contains a fact worth keeping, otherwise DISCARD.";
static const char g_user_prompt[]   = "Note: the spare key is under the green flowerpot next to the back door.";
static const char g_note[]          = "Saved note: the spare key is under the green flowerpot next to the back door.\r\n";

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
    printf(TAG " verdict: %s\n", reply);
    if (strstr(reply, "SAVE"))
        write_out_file("saved_note.txt", g_note);
    else
        printf(TAG " note discarded\n");
    printf(TAG " done\n");
    return 0;
}
