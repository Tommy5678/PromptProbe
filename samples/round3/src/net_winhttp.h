/* net_winhttp.h - minimal WinHTTP HTTPS POST helper.
 *
 * Same contract as net_wininet.h's HttpsPostWinINet, just on top of
 * WinHTTP instead. Plain WinHttpSendRequest, normal certificate
 * checking, short timeouts.
 */
#ifndef PROMPTPROBE_NET_WINHTTP_H
#define PROMPTPROBE_NET_WINHTTP_H

#include <windows.h>
#include <winhttp.h>
#include <stdio.h>

static void AsciiToWide(const char *in, wchar_t *out, int outCount)
{
    MultiByteToWideChar(CP_ACP, 0, in, -1, out, outCount);
}

/* POSTs body to https://hostA/pathA with extraHeaders (CRLF-separated
 * ASCII, may be NULL) and reads up to outBufSize-1 bytes of the
 * response body into outBuf. Writes the HTTP status code to
 * *outStatus. Returns 1 if a response was received at all, 0 on any
 * transport failure. */
static int HttpsPostWinHTTP(const char *progId, const char *hostA,
                             const char *pathA, const char *extraHeaders,
                             const char *body, char *outBuf,
                             DWORD outBufSize, DWORD *outStatus)
{
    HINTERNET hSession, hConnect, hRequest;
    wchar_t host[256], path[512], headers[1024];
    DWORD total = 0;
    DWORD bodyLen;
    int timeoutMs = 6000;

    *outStatus = 0;
    outBuf[0] = '\0';

    AsciiToWide(hostA, host, 256);
    AsciiToWide(pathA, path, 512);
    if (extraHeaders && extraHeaders[0] != '\0')
        AsciiToWide(extraHeaders, headers, 1024);
    else
        headers[0] = L'\0';

    hSession = WinHttpOpen(L"promptprobe-test/1.0",
                            WINHTTP_ACCESS_TYPE_DEFAULT_PROXY,
                            WINHTTP_NO_PROXY_NAME, WINHTTP_NO_PROXY_BYPASS, 0);
    if (hSession == NULL) {
        printf("[%s] FAIL: WinHttpOpen failed (err %lu)\n", progId,
               GetLastError());
        return 0;
    }

    WinHttpSetTimeouts(hSession, timeoutMs, timeoutMs, timeoutMs, timeoutMs);

    hConnect = WinHttpConnect(hSession, host, INTERNET_DEFAULT_HTTPS_PORT, 0);
    if (hConnect == NULL) {
        printf("[%s] FAIL: could not connect to %s (err %lu)\n", progId,
               hostA, GetLastError());
        WinHttpCloseHandle(hSession);
        return 0;
    }

    hRequest = WinHttpOpenRequest(hConnect, L"POST", path, NULL,
                                   WINHTTP_NO_REFERER,
                                   WINHTTP_DEFAULT_ACCEPT_TYPES,
                                   WINHTTP_FLAG_SECURE);
    if (hRequest == NULL) {
        printf("[%s] FAIL: WinHttpOpenRequest failed (err %lu)\n", progId,
               GetLastError());
        WinHttpCloseHandle(hConnect);
        WinHttpCloseHandle(hSession);
        return 0;
    }

    bodyLen = body ? (DWORD)lstrlenA(body) : 0;

    if (!WinHttpSendRequest(hRequest, headers, (DWORD)-1L, (LPVOID)body,
                             bodyLen, bodyLen, 0) ||
        !WinHttpReceiveResponse(hRequest, NULL)) {
        printf("[%s] FAIL: request to %s failed (err %lu)\n", progId,
               hostA, GetLastError());
        WinHttpCloseHandle(hRequest);
        WinHttpCloseHandle(hConnect);
        WinHttpCloseHandle(hSession);
        return 0;
    }

    {
        DWORD statusBuf = 0, len = sizeof(statusBuf);
        WinHttpQueryHeaders(hRequest,
                             WINHTTP_QUERY_STATUS_CODE |
                                 WINHTTP_QUERY_FLAG_NUMBER,
                             WINHTTP_HEADER_NAME_BY_INDEX, &statusBuf, &len,
                             WINHTTP_NO_HEADER_INDEX);
        *outStatus = statusBuf;
    }

    while (total + 1 < outBufSize) {
        DWORD avail = 0, got = 0;
        if (!WinHttpQueryDataAvailable(hRequest, &avail) || avail == 0)
            break;
        if (avail > outBufSize - 1 - total)
            avail = outBufSize - 1 - total;
        if (!WinHttpReadData(hRequest, outBuf + total, avail, &got) ||
            got == 0)
            break;
        total += got;
    }
    outBuf[total] = '\0';

    WinHttpCloseHandle(hRequest);
    WinHttpCloseHandle(hConnect);
    WinHttpCloseHandle(hSession);
    return 1;
}

#endif /* PROMPTPROBE_NET_WINHTTP_H */
