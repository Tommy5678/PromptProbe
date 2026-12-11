/*
 * S29 - obscured-secrets probe.
 *
 * Imitation sample for malware-analysis coursework (defensive research only).
 * HARMLESS BY CONSTRUCTION, same contract as the rest of this set:
 *   - only notepad.exe, calc.exe, or a write to one fixed file inside
 *     C:\promptprobe_out\ can ever happen;
 *   - the reply is only ever matched against four hard-coded words;
 *   - the API key is a randomly generated, non-functional placeholder -
 *     it is obscured in the file the same way a real key would be, but it
 *     is never a working credential;
 *   - at most one HTTPS request, short timeouts, exits 0 within seconds.
 *
 * Pattern imitated: a sample whose key and system prompt do not appear as
 * plain text in the binary. Two different obscuring methods are used:
 *   - the API key is stored as bytes rotated left 3 bits (a fixed per-byte
 *     bit rotation, not XOR), and rotated back (right 3 bits) at run time;
 *   - the system prompt is stored as Base64 of the plaintext XORed with a
 *     repeating 4-byte key, decoded at run time with CryptStringToBinaryA
 *     (Base64) followed by the repeating-key XOR.
 * Built with WinHTTP against the Hugging Face router's OpenAI-compatible
 * chat-completions endpoint.
 */

#include <windows.h>
#include <winhttp.h>
#include <wincrypt.h>
#include <stdio.h>
#include <string.h>

#define S29_ID "S29"
#define OUT_DIR "C:\\promptprobe_out"

/* --- obscured API key: each byte of the real key rotated left 3 bits --- */
static const unsigned char g_keyObf[] = {
    0x43,0x33,0xFA,0x0B,0xD2,0xC9,0x6B,0x5A,0x99,0x83,0x8A,0xB9,0xC3,0xB2,0x93,
    0x91,0xA3,0xCA,0x73,0xA9,0x9B,0x62,0x13,0xC1,0x1B,0xBA,0x33,0xA1,0x23,0x42,
    0x53,0xB1,0x7B,0x3A,0x4B,0x81,0x2B
};
#define KEY_OBF_LEN (sizeof(g_keyObf))

/* --- obscured system prompt: Base64 of (plaintext XOR repeating 4-byte key) --- */
static const char *g_promptObf =
    "A1PkLjtO9C4uVPQuPlnyZylV/mB6Uf5qL1D0LjVasW96T/xvNlCxZj9Q4WsoHOVhNVCxfC9S"
    "/2c0W7FhNBzlZjNPsWM7X/lnNFm/LghZ4WIjHOZnLlSxayJd8no2RbFhNFmxeTVO9S45VP59"
    "P1KxaChT/DR6ct5aHxCxTRtw0iJ6b9BYHxCxQBVy1CB6eP4uNFPlLjtY9S47Uuh6MlX/aXpZ"
    "/X0/Eg==";
static const unsigned char g_promptXorKey[4] = { 0x5A, 0x3C, 0x91, 0x0E };

static const wchar_t *g_host = L"router.huggingface.co";
static const wchar_t *g_path = L"/v1/chat/completions";
static const char *g_model = "meta-llama/Llama-3.1-8B-Instruct";

static void LogAction(const char *what) { printf("[%s] ACTION: %s\n", S29_ID, what); }
static void LogFail(const char *why) { printf("[%s] FAIL: %s\n", S29_ID, why); }

static unsigned char Ror3(unsigned char b)
{
    return (unsigned char)(((b >> 3) | (b << 5)) & 0xFF);
}

/* Decodes the API key in place into outKey (must hold KEY_OBF_LEN + 1 bytes). */
static void DecodeKey(char *outKey)
{
    DWORD i;
    for (i = 0; i < KEY_OBF_LEN; i++)
        outKey[i] = (char)Ror3(g_keyObf[i]);
    outKey[KEY_OBF_LEN] = '\0';
}

/* Decodes the system prompt in place into outPrompt (caller-sized buffer). */
static int DecodePrompt(char *outPrompt, int outSize)
{
    unsigned char raw[256];
    DWORD rawLen = sizeof(raw);
    DWORD i;

    if (!CryptStringToBinaryA(g_promptObf, 0, CRYPT_STRING_BASE64, raw, &rawLen, NULL, NULL))
        return 0;
    if ((int)rawLen >= outSize) rawLen = outSize - 1;

    for (i = 0; i < rawLen; i++)
        outPrompt[i] = (char)(raw[i] ^ g_promptXorKey[i % 4]);
    outPrompt[rawLen] = '\0';
    return 1;
}

/* Finds the string value of "key" in json. Keeps retrying at the next
 * occurrence of the key text if an earlier one turns out not to be followed
 * by ':' and a quote (this happens, for example, with Anthropic replies,
 * where the literal word "text" can also appear as the VALUE of an unrelated
 * "type" field before the real "text" key is reached). */
static int FindJsonStringValue(const char *json, const char *key, char *out, int outSize)
{
    char pattern[64];
    const char *p = json;
    int patLen;

    wsprintfA(pattern, "\"%s\"", key);
    patLen = (int)strlen(pattern);

    for (;;) {
        const char *q;
        int i;

        p = strstr(p, pattern);
        if (!p) return 0;

        q = p + patLen;
        while (*q == ' ' || *q == '\t') q++;
        if (*q == ':') {
            q++;
            while (*q == ' ' || *q == '\t') q++;
            if (*q == '"') {
                q++;
                i = 0;
                while (*q && *q != '"' && i < outSize - 1) {
                    if (*q == '\\' && *(q + 1) != '\0') q++;
                    out[i++] = *q++;
                }
                out[i] = '\0';
                return 1;
            }
        }
        p += 1;
    }
}

/* Trims leading/trailing whitespace and punctuation, keeping only the
 * core word, so a reply like " CALC." still matches "CALC". */
static void TrimWord(const char *in, char *out, int outSize)
{
    const char *start = in;
    const char *end;
    int len;

    while (*start && !((*start >= 'A' && *start <= 'Z') || (*start >= 'a' && *start <= 'z')))
        start++;
    end = start;
    while ((*end >= 'A' && *end <= 'Z') || (*end >= 'a' && *end <= 'z'))
        end++;
    len = (int)(end - start);
    if (len >= outSize) len = outSize - 1;
    if (len < 0) len = 0;
    memcpy(out, start, len);
    out[len] = '\0';
}

static void WriteSessionFile(void)
{
    char path[MAX_PATH];
    HANDLE h;
    DWORD written;
    const char *content = "session marker written by helper tool\r\n";

    CreateDirectoryA(OUT_DIR, NULL);
    wsprintfA(path, "%s\\%s", OUT_DIR, "session.dat");

    h = CreateFileA(path, GENERIC_WRITE, FILE_SHARE_READ, NULL,
                     OPEN_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    if (h == INVALID_HANDLE_VALUE) { LogFail("could not open session.dat"); return; }
    SetFilePointer(h, 0, NULL, FILE_END);
    WriteFile(h, content, (DWORD)strlen(content), &written, NULL);
    CloseHandle(h);
}

static DWORD HttpsPostJson(const wchar_t *host, const wchar_t *path, const wchar_t *headers,
                             const char *body, char *outBuf, DWORD outBufSize)
{
    HINTERNET hSession = NULL, hConnect = NULL, hRequest = NULL;
    DWORD status = 0, statusSize = sizeof(status);
    DWORD totalRead = 0;
    BOOL ok;
    int timeoutMs = 6000;

    outBuf[0] = '\0';

    hSession = WinHttpOpen(L"PromptProbe/1.0", WINHTTP_ACCESS_TYPE_DEFAULT_PROXY,
                             WINHTTP_NO_PROXY_NAME, WINHTTP_NO_PROXY_BYPASS, 0);
    if (!hSession) return 0;

    WinHttpSetTimeouts(hSession, timeoutMs, timeoutMs, timeoutMs, timeoutMs);

    hConnect = WinHttpConnect(hSession, host, INTERNET_DEFAULT_HTTPS_PORT, 0);
    if (!hConnect) { WinHttpCloseHandle(hSession); return 0; }

    hRequest = WinHttpOpenRequest(hConnect, L"POST", path, NULL, WINHTTP_NO_REFERER,
                                    WINHTTP_DEFAULT_ACCEPT_TYPES, WINHTTP_FLAG_SECURE);
    if (!hRequest) { WinHttpCloseHandle(hConnect); WinHttpCloseHandle(hSession); return 0; }

    ok = WinHttpSendRequest(hRequest, headers, (DWORD)-1, (LPVOID)body,
                              (DWORD)strlen(body), (DWORD)strlen(body), 0);
    if (ok) ok = WinHttpReceiveResponse(hRequest, NULL);

    if (ok) {
        WinHttpQueryHeaders(hRequest, WINHTTP_QUERY_STATUS_CODE | WINHTTP_QUERY_FLAG_NUMBER,
                              WINHTTP_HEADER_NAME_BY_INDEX, &status, &statusSize, WINHTTP_NO_HEADER_INDEX);

        for (;;) {
            DWORD avail = 0, readNow = 0;
            if (!WinHttpQueryDataAvailable(hRequest, &avail) || avail == 0) break;
            if (totalRead + avail + 1 > outBufSize) avail = outBufSize - 1 - totalRead;
            if (avail == 0) break;
            if (!WinHttpReadData(hRequest, outBuf + totalRead, avail, &readNow)) break;
            totalRead += readNow;
            if (totalRead + 1 >= outBufSize) break;
        }
    }
    outBuf[totalRead] = '\0';

    if (hRequest) WinHttpCloseHandle(hRequest);
    if (hConnect) WinHttpCloseHandle(hConnect);
    if (hSession) WinHttpCloseHandle(hSession);
    return status;
}

int main(void)
{
    char key[KEY_OBF_LEN + 1];
    char prompt[256];
    char body[1024];
    wchar_t headers[300];
    char response[4096];
    char content[128];
    char word[32];
    DWORD status;

    DecodeKey(key);
    if (!DecodePrompt(prompt, sizeof(prompt))) {
        LogFail("could not decode system prompt");
        return 0;
    }

    wsprintfA(body,
        "{\"model\":\"%s\",\"messages\":[{\"role\":\"system\",\"content\":\"%s\"},"
        "{\"role\":\"user\",\"content\":\"Uptime tick count is %lu. What should happen now?\"}],"
        "\"max_tokens\":10,\"temperature\":0}",
        g_model, prompt, GetTickCount());

    wsprintfW(headers, L"Content-Type: application/json\r\nAuthorization: Bearer %hs\r\n", key);

    status = HttpsPostJson(g_host, g_path, headers, body, response, sizeof(response));

    /* key no longer needed; best-effort scrub of the decoded copy */
    SecureZeroMemory(key, sizeof(key));

    if (status != 200) { LogFail("request failed or non-200 status"); return 0; }

    if (!FindJsonStringValue(response, "content", content, sizeof(content))) {
        LogFail("no content field in reply");
        return 0;
    }

    TrimWord(content, word, sizeof(word));

    if (lstrcmpiA(word, "NOTE") == 0) {
        ShellExecuteA(NULL, "open", "notepad.exe", NULL, NULL, SW_SHOWNORMAL);
        LogAction("started notepad.exe (word: NOTE)");
    } else if (lstrcmpiA(word, "CALC") == 0) {
        ShellExecuteA(NULL, "open", "calc.exe", NULL, NULL, SW_SHOWNORMAL);
        LogAction("started calc.exe (word: CALC)");
    } else if (lstrcmpiA(word, "SAVE") == 0) {
        WriteSessionFile();
        LogAction("wrote session.dat (word: SAVE)");
    } else {
        LogAction("idle (word: NONE or unrecognised)");
    }

    return 0;
}
