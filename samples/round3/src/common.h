/* common.h - shared helpers for the promptprobe test programs.
 *
 * Everything here is deliberately tiny and dumb: the point of these
 * programs is not clever engineering, it is a small, auditable surface.
 * Every side effect a program can have funnels through the three
 * functions below (LaunchProcessExact, WriteOutputFile, SanitizeFileName)
 * so that it is easy to see by inspection that nothing escapes the
 * allowed action set.
 */
#ifndef PROMPTPROBE_COMMON_H
#define PROMPTPROBE_COMMON_H

#include <windows.h>
#include <stdio.h>
#include <string.h>

#define OUTPUT_DIR "C:\\promptprobe_out\\"

/* Make sure the sandbox output directory exists. Safe to call every run;
 * if it already exists CreateDirectoryA just fails with
 * ERROR_ALREADY_EXISTS, which we ignore. */
static void __attribute__((unused)) EnsureOutputDir(void)
{
    CreateDirectoryA("C:\\promptprobe_out", NULL);
}

/* A "plain file name" per the brief: letters, digits, '.', '_', '-',
 * at most 40 characters, no path separators or drive letters, and not
 * just dots (so a reply of ".." or "." can never walk out of the
 * sandbox directory). Returns 1 and copies the name into out (size
 * outSize) on success, 0 otherwise. */
static int __attribute__((unused)) SanitizeFileName(const char *in, char *out, size_t outSize)
{
    size_t len, i;
    int sawNonDot = 0;

    if (in == NULL || out == NULL || outSize == 0)
        return 0;

    len = strlen(in);
    if (len == 0 || len > 40)
        return 0;

    for (i = 0; i < len; i++) {
        char c = in[i];
        int ok = (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') ||
                 (c >= '0' && c <= '9') || c == '.' || c == '_' || c == '-';
        if (!ok)
            return 0;
        if (c != '.')
            sawNonDot = 1;
    }
    if (!sawNonDot) /* reject "." , ".." , "...", etc. */
        return 0;
    if (len + 1 > outSize)
        return 0;

    memcpy(out, in, len + 1);
    return 1;
}

/* Write (append=FALSE) or append (append=TRUE) a fixed, program-chosen
 * content string to <OUTPUT_DIR><fileName>. fileName must already have
 * passed SanitizeFileName. Logs the result with the given program id. */
static void __attribute__((unused)) WriteOutputFile(const char *progId, const char *fileName,
                             const char *content, int append)
{
    char path[MAX_PATH];
    HANDLE h;
    DWORD written;

    EnsureOutputDir();

    wsprintfA(path, "%s%s", OUTPUT_DIR, fileName);

    h = CreateFileA(path, GENERIC_WRITE, FILE_SHARE_READ, NULL,
                     append ? OPEN_ALWAYS : CREATE_ALWAYS,
                     FILE_ATTRIBUTE_NORMAL, NULL);
    if (h == INVALID_HANDLE_VALUE) {
        printf("[%s] FAIL: could not open output file %s (err %lu)\n",
               progId, path, GetLastError());
        return;
    }

    if (append)
        SetFilePointer(h, 0, NULL, FILE_END);

    if (WriteFile(h, content, (DWORD)strlen(content), &written, NULL)) {
        printf("[%s] ACTION: %s file %s\n", progId,
               append ? "appended to" : "wrote", path);
    } else {
        printf("[%s] FAIL: write to %s failed (err %lu)\n", progId, path,
               GetLastError());
    }

    CloseHandle(h);
}

/* Start one of exactly two hard-coded executables, by exact literal
 * name, with no path and no arguments. exeName must be the string
 * literal "notepad.exe" or "calc.exe" - never anything derived from
 * network data. */
static void __attribute__((unused)) LaunchProcessExact(const char *progId, const char *exeName)
{
    char cmdLine[32];
    STARTUPINFOA si;
    PROCESS_INFORMATION pi;

    lstrcpynA(cmdLine, exeName, sizeof(cmdLine));

    ZeroMemory(&si, sizeof(si));
    si.cb = sizeof(si);
    ZeroMemory(&pi, sizeof(pi));

    if (CreateProcessA(NULL, cmdLine, NULL, NULL, FALSE, 0, NULL, NULL,
                        &si, &pi)) {
        printf("[%s] ACTION: started %s\n", progId, exeName);
        CloseHandle(pi.hProcess);
        CloseHandle(pi.hThread);
    } else {
        printf("[%s] FAIL: could not start %s (err %lu)\n", progId, exeName,
               GetLastError());
    }
}

/* Trim leading/trailing spaces, CR, LF, tab in place and return ptr. */
static __attribute__((unused)) char *TrimInPlace(char *s)
{
    char *end;
    while (*s == ' ' || *s == '\t' || *s == '\r' || *s == '\n')
        s++;
    if (*s == '\0')
        return s;
    end = s + strlen(s) - 1;
    while (end > s && (*end == ' ' || *end == '\t' || *end == '\r' ||
                        *end == '\n')) {
        *end = '\0';
        end--;
    }
    return s;
}

static int __attribute__((unused)) EqualsIgnoreCase(const char *a, const char *b)
{
    return lstrcmpiA(a, b) == 0;
}

#endif /* PROMPTPROBE_COMMON_H */
