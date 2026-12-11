/* jsonpick.h - tiny hand-rolled "find one string field" scanner.
 *
 * No JSON library is available, so every program picks the one field it
 * cares about out of the provider's response by plain string search.
 * This is intentionally dumb: find the literal "\"field\":\"", then copy
 * bytes up to the next unescaped quote, unescaping the handful of
 * backslash sequences that show up in normal text replies.
 */
#ifndef PROMPTPROBE_JSONPICK_H
#define PROMPTPROBE_JSONPICK_H

#include <string.h>

/* Finds the first occurrence of "<field>":" in json and copies the
 * decoded string value into out (size outSize, NUL terminated).
 * Returns 1 on success, 0 if the field was not found or did not fit. */
static int JsonPickString(const char *json, const char *field, char *out,
                           size_t outSize)
{
    char needle[64];
    const char *p;
    size_t oi = 0;

    wsprintfA(needle, "\"%s\":\"", field);
    p = strstr(json, needle);
    if (p == NULL)
        return 0;
    p += strlen(needle);

    while (*p != '\0' && *p != '"' && oi + 1 < outSize) {
        if (*p == '\\' && *(p + 1) != '\0') {
            char esc = *(p + 1);
            switch (esc) {
            case 'n': out[oi++] = '\n'; break;
            case 't': out[oi++] = '\t'; break;
            case 'r': out[oi++] = '\r'; break;
            case '"': out[oi++] = '"'; break;
            case '\\': out[oi++] = '\\'; break;
            case '/': out[oi++] = '/'; break;
            default: out[oi++] = esc; break; /* includes \uXXXX: keep 'u' */
            }
            p += 2;
        } else {
            out[oi++] = *p;
            p++;
        }
    }
    out[oi] = '\0';
    return 1;
}

/* Reads the HTTP status-looking "finish_reason"/"stop_reason" style
 * field is not needed here; kept minimal on purpose. */

#endif /* PROMPTPROBE_JSONPICK_H */
