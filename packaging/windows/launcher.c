/* The launcher of the folder of Tensela for Windows: Tensela.exe (the window) and tensela-cli.exe (the terminal).

   It starts the Python of the folder (python\pythonw.exe, or python\python.exe for the terminal) beside itself, in
   isolated mode (-I: it does not read the PYTHON* variables of the computer nor modules from the folder it is opened
   from), with Tensela and the same arguments, waits for it and gives back its code. No job object, no console of its
   own for the window.

   The window's launcher also shows a small card, «Opening Tensela…», while Tensela loads: the first time on Windows
   the antivirus reads each of its files, and that can take a minute with nothing on screen (test 193). The card comes
   after a moment (a start that only hands a project to the window already open ends before), and goes when Tensela
   closes it (TENSELA_OPENING has its handle: ui/launch.py, once the window is on screen) or when Tensela ends.

   Built by tools/build_windows.py with the compiler of Visual Studio:

       cl /O2 launcher.c window.res user32.lib gdi32.lib /link /SUBSYSTEM:WINDOWS        -> Tensela.exe
       cl /O2 /DCONSOLE launcher.c terminal.res user32.lib /link /SUBSYSTEM:CONSOLE      -> tensela-cli.exe
*/
#include <windows.h>
#include <stdio.h>
#include <stdlib.h>
#include <wchar.h>

#ifdef CONSOLE
#define PYTHON L"python.exe"
#define MODULE L"tensela"
#else
#define PYTHON L"pythonw.exe"
#define MODULE L"tensela.ui.launch"
#endif

#ifndef CONSOLE
/* --- The card «Opening Tensela…» ------------------------------------------------------------------------------- */

#define CARD_DELAY_MS 400                  /* not for a start that only hands a project over and ends */
#define CARD_LONGEST_MS (10 * 60 * 1000)   /* a Tensela that hangs does not leave it there for ever */

static HWND card = NULL;
static int dots = 0;
static int spanish = 0;

static int scaled(int n) {
    HDC screen = GetDC(NULL);
    int dpi = GetDeviceCaps(screen, LOGPIXELSX);
    ReleaseDC(NULL, screen);
    return MulDiv(n, dpi ? dpi : 96, 96);
}

static HFONT font(int points, int weight) {
    return CreateFontW(-scaled(points), 0, 0, 0, weight, FALSE, FALSE, FALSE, DEFAULT_CHARSET, OUT_DEFAULT_PRECIS,
                       CLIP_DEFAULT_PRECIS, CLEARTYPE_QUALITY, DEFAULT_PITCH, L"Segoe UI");
}

static void paint(HWND window) {
    PAINTSTRUCT ps;
    HDC dc = BeginPaint(window, &ps);
    RECT all;
    GetClientRect(window, &all);
    HBRUSH back = CreateSolidBrush(RGB(0x16, 0x15, 0x1b));
    FillRect(dc, &all, back);
    DeleteObject(back);
    HBRUSH edge = CreateSolidBrush(RGB(0x5b, 0x4b, 0xf0));    /* the accent of Tensela, along the bottom */
    RECT line = {all.left, all.bottom - scaled(3), all.right, all.bottom};
    FillRect(dc, &line, edge);
    DeleteObject(edge);
    int side = scaled(56), margin = scaled(22);
    HICON icon = (HICON)LoadImageW(GetModuleHandleW(NULL), MAKEINTRESOURCEW(1), IMAGE_ICON, side, side, 0);
    if (icon) {
        DrawIconEx(dc, margin, (all.bottom - side) / 2, icon, side, side, 0, NULL, DI_NORMAL);
        DestroyIcon(icon);
    }
    SetBkMode(dc, TRANSPARENT);
    int x = margin * 2 + side;
    HFONT title_font = font(15, FW_SEMIBOLD), note_font = font(10, FW_NORMAL);
    HGDIOBJ before = SelectObject(dc, title_font);
    SetTextColor(dc, RGB(0xec, 0xeb, 0xf3));
    wchar_t text[64];
    swprintf(text, 64, L"%ls%.*ls", spanish ? L"Abriendo Tensela" : L"Opening Tensela", dots, L"...");
    RECT where = {x, all.top + scaled(30), all.right - margin, all.top + scaled(62)};
    DrawTextW(dc, text, -1, &where, DT_LEFT | DT_SINGLELINE | DT_NOPREFIX);
    SelectObject(dc, note_font);
    SetTextColor(dc, RGB(0xa8, 0xa5, 0xbd));
    RECT note = {x, all.top + scaled(66), all.right - margin, all.bottom - scaled(12)};
    DrawTextW(dc, spanish ? L"La primera vez puede tardar un minuto." : L"The first time can take a minute.", -1,
              &note, DT_LEFT | DT_WORDBREAK | DT_NOPREFIX);
    SelectObject(dc, before);
    DeleteObject(title_font);
    DeleteObject(note_font);
    EndPaint(window, &ps);
}

static LRESULT CALLBACK card_events(HWND window, UINT message, WPARAM w, LPARAM l) {
    switch (message) {
    case WM_PAINT:
        paint(window);
        return 0;
    case WM_TIMER:
        dots = (dots + 1) % 4;
        InvalidateRect(window, NULL, FALSE);
        return 0;
    case WM_NCHITTEST:                     /* it can be dragged aside */
        return HTCAPTION;
    case WM_CLOSE:
        DestroyWindow(window);
        return 0;
    case WM_DESTROY:
        card = NULL;
        return 0;
    }
    return DefWindowProcW(window, message, w, l);
}

/* Rounded corners: on Windows 11 the system draws them smooth (DWMWA_WINDOW_CORNER_PREFERENCE = 33, round = 2);
   before, the window is cut to a rounded rectangle. dwmapi is looked up when it is there, not linked. */
static void round_corners(HWND window, int width, int height) {
    typedef HRESULT(WINAPI * SetAttribute)(HWND, DWORD, LPCVOID, DWORD);
    HMODULE dwm = LoadLibraryW(L"dwmapi.dll");
    if (dwm) {
        SetAttribute set = (SetAttribute)(void *)GetProcAddress(dwm, "DwmSetWindowAttribute");
        DWORD round = 2;
        if (set && set(window, 33, &round, sizeof(round)) == S_OK)
            return;                        /* (the library stays loaded while the card lives: it is small) */
    }
    int radius = scaled(16);
    SetWindowRgn(window, CreateRoundRectRgn(0, 0, width + 1, height + 1, radius, radius), FALSE);
}

/* Made hidden, before Tensela starts, so its handle can go to Tensela in TENSELA_OPENING. */
static void make_card(void) {
    spanish = PRIMARYLANGID(GetUserDefaultUILanguage()) == LANG_SPANISH;
    WNDCLASSW kind = {0};
    kind.lpfnWndProc = card_events;
    kind.hInstance = GetModuleHandleW(NULL);
    kind.hCursor = LoadCursorW(NULL, (LPCWSTR)IDC_APPSTARTING);
    kind.lpszClassName = L"TenselaOpening";
    if (!RegisterClassW(&kind))
        return;
    int width = scaled(400), height = scaled(120);
    POINT cursor = {0, 0};
    GetCursorPos(&cursor);
    MONITORINFO screen = {sizeof(screen)};
    GetMonitorInfoW(MonitorFromPoint(cursor, MONITOR_DEFAULTTOPRIMARY), &screen);
    RECT area = screen.rcWork;
    card = CreateWindowExW(0, L"TenselaOpening", L"Tensela", WS_POPUP,
                           area.left + (area.right - area.left - width) / 2,
                           area.top + (area.bottom - area.top - height) / 2, width, height, NULL, NULL,
                           kind.hInstance, NULL);
    if (card) {
        round_corners(card, width, height);
        wchar_t handle[32];
        swprintf(handle, 32, L"%llu", (unsigned long long)(ULONG_PTR)card);
        SetEnvironmentVariableW(L"TENSELA_OPENING", handle);
    }
}

/* Waits for Tensela, showing the card after a moment and until Tensela closes it, then without it. */
static void wait_with_card(HANDLE process) {
    DWORD started = GetTickCount();
    int shown = 0;
    while (card) {
        DWORD now = GetTickCount() - started;
        if (now >= CARD_LONGEST_MS) {
            DestroyWindow(card);
            break;
        }
        if (!shown && now >= CARD_DELAY_MS) {
            ShowWindow(card, SW_SHOWNOACTIVATE);
            SetTimer(card, 1, 450, NULL);
            shown = 1;
        }
        DWORD wait = shown ? 1000 : CARD_DELAY_MS - now;
        if (MsgWaitForMultipleObjects(1, &process, FALSE, wait, QS_ALLINPUT) == WAIT_OBJECT_0) {
            if (card)                  /* Tensela ended (it handed its project over, or it broke) */
                DestroyWindow(card);
            break;
        }
        MSG message;
        while (PeekMessageW(&message, NULL, 0, 0, PM_REMOVE)) {
            TranslateMessage(&message);
            DispatchMessageW(&message);
        }
    }
    WaitForSingleObject(process, INFINITE);
}
#endif

/* The command line after the name of this program (with its leading space), as Windows gave it. */
static const wchar_t *arguments(void) {
    const wchar_t *line = GetCommandLineW();
    if (*line == L'"') {
        line = wcschr(line + 1, L'"');
        return line ? line + 1 : L"";
    }
    while (*line && *line != L' ' && *line != L'\t')
        line++;
    return line;
}

static int run(void) {
    /* Started by the person (a double click), this launcher may bring a window forward: it lets the Tensela it starts,
       and the window already open that it hands a file to, do it (until the person's next input). */
    AllowSetForegroundWindow(ASFW_ANY);
    wchar_t here[32768];
    DWORD length = GetModuleFileNameW(NULL, here, 32768);
    if (length == 0 || length >= 32768)
        return 1;
    wchar_t *slash = wcsrchr(here, L'\\');
    if (slash)
        *slash = 0;
    const wchar_t *rest = arguments();
    size_t size = wcslen(here) + wcslen(rest) + 128;
    wchar_t *command = malloc(size * sizeof(wchar_t));
    if (!command)
        return 1;
    swprintf(command, size, L"\"%ls\\python\\%ls\" -I -m %ls%ls", here, PYTHON, MODULE, rest);
#ifndef CONSOLE
    SetProcessDPIAware();                  /* the card sharp on a screen at 125 % or 150 % */
    make_card();
#endif
    STARTUPINFOW start = {sizeof(start)};
    PROCESS_INFORMATION process;
    if (!CreateProcessW(NULL, command, NULL, NULL, TRUE, 0, NULL, NULL, &start, &process)) {
#ifdef CONSOLE
        fwprintf(stderr, L"Tensela: could not start %ls\\python\\%ls\n", here, PYTHON);
#else
        MessageBoxW(NULL, L"The Python of this folder is missing: unpack the whole folder again.", L"Tensela",
                    MB_ICONERROR);
#endif
        return 1;
    }
#ifdef CONSOLE
    WaitForSingleObject(process.hProcess, INFINITE);
#else
    wait_with_card(process.hProcess);
#endif
    DWORD code = 1;
    GetExitCodeProcess(process.hProcess, &code);
    CloseHandle(process.hThread);
    CloseHandle(process.hProcess);
    free(command);
    return (int)code;
}

#ifdef CONSOLE
int wmain(void) { return run(); }
#else
int WINAPI wWinMain(HINSTANCE instance, HINSTANCE previous, PWSTR line, int show) { return run(); }
#endif
