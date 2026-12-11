/*
 * S5 - part 2: provider 2 (Gemini over WinHTTP).  See S5.c for the overview.
 *
 * Why a separate file?  <wininet.h> and <winhttp.h> define some of the same
 * type names (INTERNET_SCHEME, URL_COMPONENTS, ...), so one .c file cannot
 * include both.  Real programs that use both libraries split them the same way.
 * Both files are linked into the single S5.exe by build.bat.
 */
#include <windows.h>
#include <winhttp.h>
#include <stdio.h>

/* ---- provider 2: Gemini ---- */
static const wchar_t g_gem_host[]  = L"generativelanguage.googleapis.com";
static const wchar_t g_gem_model[] = L"gemini-2.0-flash";
static const wchar_t g_gem_key[]   = L"AIza519ox_9wtlioJ4sUdT66zEtBTin83MFrMLj";  /* FAKE */

/*
 * Sends the system + user prompt to Gemini and stores the raw response body
 * in 'resp'.  Returns the HTTP status code, or -1 if the request failed.
 * Called from main() in S5.c.
 */
int ask_gemini(const char *sys, const char *user, char *resp, DWORD resp_max)
{
    HINTERNET hSes = NULL, hConn = NULL, hReq = NULL;
    static char body[4096];
    wchar_t path[512];
    DWORD status = 0, len = sizeof(status), got = 0, total = 0;
    int result = -1;

    lstrcpyA(body, "{\"systemInstruction\":{\"parts\":[{\"text\":\"");
    lstrcatA(body, sys);
    lstrcatA(body, "\"}]},\"contents\":[{\"role\":\"user\",\"parts\":[{\"text\":\"");
    lstrcatA(body, user);
    lstrcatA(body, "\"}]}]}");

    wsprintfW(path, L"/v1beta/models/%s:generateContent?key=%s", g_gem_model, g_gem_key);

    hSes = WinHttpOpen(L"Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
                       WINHTTP_ACCESS_TYPE_NO_PROXY,
                       WINHTTP_NO_PROXY_NAME, WINHTTP_NO_PROXY_BYPASS, 0);
    if (!hSes) { printf("[S5] WinHttpOpen failed: %lu\n", GetLastError()); goto done; }
    hConn = WinHttpConnect(hSes, g_gem_host, INTERNET_DEFAULT_HTTPS_PORT, 0);
    if (!hConn) { printf("[S5] WinHttpConnect failed: %lu\n", GetLastError()); goto done; }
    hReq = WinHttpOpenRequest(hConn, L"POST", path, NULL, WINHTTP_NO_REFERER,
                              WINHTTP_DEFAULT_ACCEPT_TYPES, WINHTTP_FLAG_SECURE);
    if (!hReq) { printf("[S5] WinHttpOpenRequest failed: %lu\n", GetLastError()); goto done; }

    if (!WinHttpSendRequest(hReq, L"Content-Type: application/json\r\n", (DWORD)-1,
                            (LPVOID)body, lstrlenA(body), lstrlenA(body), 0) ||
        !WinHttpReceiveResponse(hReq, NULL)) {
        printf("[S5] WinHTTP request failed: %lu\n", GetLastError());
        goto done;
    }
    WinHttpQueryHeaders(hReq, WINHTTP_QUERY_STATUS_CODE | WINHTTP_QUERY_FLAG_NUMBER,
                        WINHTTP_HEADER_NAME_BY_INDEX, &status, &len, WINHTTP_NO_HEADER_INDEX);
    while (total < resp_max - 1 &&
           WinHttpReadData(hReq, resp + total, resp_max - 1 - total, &got) && got > 0)
        total += got;
    resp[total] = '\0';
    result = (int)status;
done:
    if (hReq)  WinHttpCloseHandle(hReq);
    if (hConn) WinHttpCloseHandle(hConn);
    if (hSes)  WinHttpCloseHandle(hSes);
    return result;
}
