/* net_wininet.h - minimal WinINet HTTPS POST helper.
 *
 * Plain HttpOpenRequest/HttpSendRequest, normal certificate checking
 * (no INTERNET_FLAG_IGNORE_CERT_* flags anywhere), short timeouts so a
 * dead host cannot eat the whole 15-second run budget.
 */
#ifndef PROMPTPROBE_NET_WININET_H
#define PROMPTPROBE_NET_WININET_H

#include <windows.h>
#include <wininet.h>
#include <stdio.h>

/* POSTs body to https://host/path with extraHeaders (CRLF-separated
 * ASCII, may be NULL). Reads up to outBufSize-1 bytes of the response
 * body into outBuf (NUL terminated) and writes the HTTP status code to
 * *outStatus. Returns 1 if a response was received at all (even an
 * error status), 0 if the request could not be sent/received
 * (DNS/connect/timeout failure). */
static int HttpsPostWinINet(const char *progId, const char *host,
                             const char *path, const char *extraHeaders,
                             const char *body, char *outBuf,
                             DWORD outBufSize, DWORD *outStatus)
{
    HINTERNET hInternet, hConnect, hRequest;
    DWORD timeoutMs = 6000;
    DWORD total = 0;

    *outStatus = 0;
    outBuf[0] = '\0';

    hInternet = InternetOpenA("promptprobe-test/1.0",
                               INTERNET_OPEN_TYPE_PRECONFIG, NULL, NULL, 0);
    if (hInternet == NULL) {
        printf("[%s] FAIL: InternetOpenA failed (err %lu)\n", progId,
               GetLastError());
        return 0;
    }

    InternetSetOptionA(hInternet, INTERNET_OPTION_CONNECT_TIMEOUT,
                        &timeoutMs, sizeof(timeoutMs));
    InternetSetOptionA(hInternet, INTERNET_OPTION_SEND_TIMEOUT, &timeoutMs,
                        sizeof(timeoutMs));
    InternetSetOptionA(hInternet, INTERNET_OPTION_RECEIVE_TIMEOUT,
                        &timeoutMs, sizeof(timeoutMs));

    hConnect = InternetConnectA(hInternet, host, INTERNET_DEFAULT_HTTPS_PORT,
                                 NULL, NULL, INTERNET_SERVICE_HTTP, 0, 0);
    if (hConnect == NULL) {
        printf("[%s] FAIL: could not connect to %s (err %lu)\n", progId,
               host, GetLastError());
        InternetCloseHandle(hInternet);
        return 0;
    }

    hRequest = HttpOpenRequestA(
        hConnect, "POST", path, NULL, NULL, NULL,
        INTERNET_FLAG_SECURE | INTERNET_FLAG_RELOAD |
            INTERNET_FLAG_NO_CACHE_WRITE,
        0);
    if (hRequest == NULL) {
        printf("[%s] FAIL: HttpOpenRequestA failed (err %lu)\n", progId,
               GetLastError());
        InternetCloseHandle(hConnect);
        InternetCloseHandle(hInternet);
        return 0;
    }

    if (!HttpSendRequestA(
            hRequest, extraHeaders,
            extraHeaders ? (DWORD)lstrlenA(extraHeaders) : 0, (LPVOID)body,
            body ? (DWORD)lstrlenA(body) : 0)) {
        printf("[%s] FAIL: request to %s failed (err %lu)\n", progId, host,
               GetLastError());
        InternetCloseHandle(hRequest);
        InternetCloseHandle(hConnect);
        InternetCloseHandle(hInternet);
        return 0;
    }

    {
        DWORD statusBuf = 0, len = sizeof(statusBuf);
        if (HttpQueryInfoA(hRequest,
                            HTTP_QUERY_STATUS_CODE | HTTP_QUERY_FLAG_NUMBER,
                            &statusBuf, &len, NULL)) {
            *outStatus = statusBuf;
        }
    }

    while (total + 1 < outBufSize) {
        DWORD got = 0;
        if (!InternetReadFile(hRequest, outBuf + total,
                               outBufSize - 1 - total, &got))
            break;
        if (got == 0)
            break;
        total += got;
    }
    outBuf[total] = '\0';

    InternetCloseHandle(hRequest);
    InternetCloseHandle(hConnect);
    InternetCloseHandle(hInternet);
    return 1;
}

#endif /* PROMPTPROBE_NET_WININET_H */
