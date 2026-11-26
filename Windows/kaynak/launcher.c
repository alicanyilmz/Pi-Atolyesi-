/* Pi Atölyesi'nin Windows x64 başlatıcısı. Windows SDK ve C çalışma zamanı gerektirmez. */
#include <stddef.h>
#include <stdint.h>

typedef uint32_t DWORD;
typedef int BOOL;
typedef void *HANDLE;
typedef uint16_t WORD;
typedef wchar_t WCHAR;
typedef struct {
    DWORD cb;
    WCHAR *reserved, *desktop, *title;
    DWORD x, y, x_size, y_size, x_count, y_count, fill, flags;
    WORD show, reserved_len;
    unsigned char *reserved_bytes;
    HANDLE input, output, error;
} STARTUP;
typedef struct {
    HANDLE process, thread;
    DWORD pid, tid;
} CHILD;
_Static_assert(sizeof(STARTUP) == 104 && sizeof(CHILD) == 24, "Win64 ABI");

extern DWORD GetModuleFileNameW(HANDLE, WCHAR *, DWORD);
extern DWORD GetFileAttributesW(const WCHAR *);
extern BOOL CreateProcessW(const WCHAR *, WCHAR *, void *, void *, BOOL,
                           DWORD, void *, const WCHAR *, STARTUP *, CHILD *);
extern DWORD WaitForSingleObject(HANDLE, DWORD);
extern BOOL GetExitCodeProcess(HANDLE, DWORD *);
extern BOOL CloseHandle(HANDLE);
extern void ExitProcess(DWORD) __attribute__((noreturn));
extern int MessageBoxW(HANDLE, const WCHAR *, const WCHAR *, unsigned int);

enum { CAP = 32768 };
static WCHAR directory[CAP], app[CAP], portable[CAP], command[CAP];

static size_t length(const WCHAR *text) {
    size_t n = 0;
    while (text[n]) ++n;
    return n;
}

static BOOL append(WCHAR *out, const WCHAR *text) {
    size_t n = length(out), m = length(text);
    if (m >= CAP - n) return 0;
    for (size_t i = 0; i <= m; ++i) out[n+i] = text[i];
    return 1;
}

static void fail(const WCHAR *message) {
    MessageBoxW(0, message, L"Pi Atölyesi", 0x10);
    ExitProcess(1);
}

static BOOL run(const WCHAR *executable, DWORD flags, DWORD *exit_code) {
    STARTUP info = {0};
    CHILD child = {0};
    info.cb = sizeof(info);
    if (!CreateProcessW(executable, command, 0, 0, 0, flags, 0, directory, &info, &child))
        return 0;
    CloseHandle(child.thread);
    BOOL ok = WaitForSingleObject(child.process, UINT32_MAX) == 0 &&
              GetExitCodeProcess(child.process, exit_code);
    CloseHandle(child.process);
    return ok;
}

static BOOL start_app(const WCHAR *interpreter, const WCHAR *executable) {
    DWORD code;
    command[0] = 0;
    BOOL ok = executable ? append(command, L"\"") : 1;
    if (!ok || !append(command, interpreter) ||
        (executable && !append(command, L"\"")) ||
        !append(command, L" \"") || !append(command, app) || !append(command, L"\""))
        fail(L"Dosya yolu çok uzun. ZIP dosyasını daha kısa bir yola çıkarın.");
    if (!run(executable, 0, &code)) return 0;
    if (code) MessageBoxW(0, L"Uygulama bir hata ile kapandı. Hata ayrıntılarını görmek için başlatıcıyı terminalden açın.", L"Pi Atölyesi", 0x10);
    ExitProcess(code);
}

void boot(void) {
    DWORD size = GetModuleFileNameW(0, directory, CAP);
    if (!size || size == CAP) fail(L"Uygulama klasörü okunamadı.");
    while (size && directory[size-1] != L'\\') --size;
    if (!size) fail(L"Uygulama klasörü bulunamadı.");
    directory[size] = 0; /* Keep the separator for drive root directories, too. */
    if (!append(app, directory) || !append(app, L"app.py"))
        fail(L"Dosya yolu çok uzun. ZIP dosyasını daha kısa bir yola çıkarın.");
    DWORD attrs = GetFileAttributesW(app);
    if (attrs == UINT32_MAX || (attrs & 0x10))
        fail(L"app.py bulunamadı. ZIP dosyasının tamamını aynı klasöre çıkarın.");

    if (append(portable, directory) && append(portable, L"runtime\\python.exe")) {
        DWORD embedded = GetFileAttributesW(portable);
        if (embedded != UINT32_MAX && !(embedded & 0x10)) start_app(portable, portable);
    }
    static const WCHAR *const interpreters[] = { L"py.exe -3", L"python.exe", L"python3.exe" };
    for (unsigned int i = 0; i < sizeof(interpreters)/sizeof(interpreters[0]); ++i) {
        DWORD code;
        command[0] = 0;
        append(command, interpreters[i]);
        append(command, L" -c \"import sys; sys.exit(sys.version_info[:2] < (3,9))\"");
        if (!run(0, 0x08000000, &code) || code) continue;
        if (!start_app(interpreters[i], 0)) continue;
    }
    fail(L"Paketin runtime klasörünü EXE ile aynı yere çıkarın. Alternatif olarak python.org adresinden Python 3.9 veya daha yeni bir sürüm kurup PATH seçeneğini işaretleyin.");
}
