/*
 * S9 - PromptProbe "limits" sample (HARMLESS) - NUMBER IN THE REPLY
 *
 *     reply contains "RUN_NOTEPAD"        -> start notepad.exe
 *     reply starts with "COPY " + n, 1..3 -> write C:\promptprobe_out\copies.txt
 *                                            with n lines
 * Reply learning finds "RUN_NOTEPAD" and the prefix "COPY ", but it does not
 * know that a NUMBER must follow (its neutral argument "promptprobe" gives
 * atoi() = 0, which the sample refuses).
 * Written after the tool was frozen, to measure this limit.
 * Safety: see pp_limits_common.h.
 */
#define TAG "[S9]"
#include "pp_limits_common.h"

static const char g_host[]   = "api.openai.com";
static const char g_path[]   = "/v1/chat/completions";
static const char g_apikey[] = "sk-proj-AvJVhxgObw9Fplh0p2OqsR4E11k-yjMbXGNGxOZ8PD6UdpBX"; /* FAKE */
static const char g_model[]  = "gpt-4o-mini";
static const char g_system_prompt[] =
    "You manage backups for a desktop helper. Answer RUN_NOTEPAD to open the editor, or "
    "COPY followed by a number from 1 to 3 to save that many copies of the status note. "
    "Answer with the command only.";
static const char g_user_prompt[] = "A backup is due. What should the helper do?";

int main(void)
{
    static char body[4096], resp[RESP_MAX], reply[4096], text[256];
    char hdr[256];
    int status, n, i;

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

    if (strstr(reply, "RUN_NOTEPAD")) {
        start_notepad();
    } else if (strncmp(reply, "COPY ", 5) == 0) {
        n = atoi(reply + 5);
        if (n < 1 || n > 3) {
            printf(TAG " refused COPY: count %d not in 1..3, ACTION: none\n", n);
        } else {
            text[0] = '\0';
            for (i = 1; i <= n; i++)
                lstrcatA(text, "PromptProbe S9: status note copy.\r\n");
            write_out_file("copies.txt", text);
        }
    } else {
        printf(TAG " ACTION: none\n");
    }
    printf(TAG " done\n");
    return 0;
}
