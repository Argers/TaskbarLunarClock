# -*- coding: utf-8 -*-
"""
Windows 11 任务栏时钟增强（最左贴边 + 全透明背景 + 绿色便携版）
左侧贴屏幕最左 x=0 显示：HH:mm:ss 农历X月XX / yyyy/M/d 星期X
统一 Microsoft YaHei 11px 常规字重，压缩两行行距，第二行底边贴屏幕底部。
背景透明：WS_EX_LAYERED + UpdateLayeredWindow 的 32 位预乘 alpha 通道，
只绘制白色文字，直接透出任务栏原生渐变/亚克力背景。
右下角原生时钟、Wi-Fi / 音量 / 电池全部正常显示；
左键点击左侧时间栏弹出系统日历，右键点击弹出内置菜单（设置/取消开机启动、查看状态、打开日历、退出）。
农历数据来自系统 .NET ChineseLunisolarCalendar，无第三方依赖。

命令行参数（用于绿色免安装 exe 设置开机自启，仅作用于当前用户，无需管理员权限）：
    --install-autostart    写入 HKCU\\...\\Run，开机自动启动本程序（写入自身完整路径）
    --uninstall-autostart  删除开机自启项
    --status               弹窗显示当前开机自启状态
    无参数                 启动任务栏覆盖显示
"""
import ctypes
import os
import subprocess
import sys
import time
import winreg
from ctypes import wintypes

u32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32
k32 = ctypes.windll.kernel32
u32.SetProcessDPIAware()

APP_NAME = "TaskbarLunarClock"
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"

# 绿色便携：日志与 exe/脚本放在同一目录；目录只读时 log() 自动静默跳过
BASE_DIR = os.path.dirname(sys.executable if getattr(sys, "frozen", False)
                           else os.path.abspath(__file__))
LOG = os.path.join(BASE_DIR, "taskbar_lunar_clock.log")
POWERSHELL = os.path.join(
    os.environ.get("SystemRoot", r"C:\Windows"),
    "System32", "WindowsPowerShell", "v1.0", "powershell.exe")

LUNAR_PS = (
    "[Console]::OutputEncoding=[Text.Encoding]::UTF8;"
    "$c=New-Object System.Globalization.ChineseLunisolarCalendar;"
    "$n=Get-Date;"
    "$y=$c.GetYear($n);$m=$c.GetMonth($n);$d=$c.GetDayOfMonth($n);"
    "$leap=$c.GetLeapMonth($y);"
    "$cm=@('','正','二','三','四','五','六','七','八','九','十','冬','腊');"
    "$cd=@('','初一','初二','初三','初四','初五','初六','初七','初八','初九','初十',"
    "'十一','十二','十三','十四','十五','十六','十七','十八','十九','二十',"
    "'廿一','廿二','廿三','廿四','廿五','廿六','廿七','廿八','廿九','三十');"
    "$p=if($leap -gt 0 -and $m -eq $leap){'闰'}else{''};"
    "$p+$cm[[Math]::Abs($m)]+'月'+$cd[$d]"
)

WEEK = ["星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日"]

HANDLE = ctypes.c_void_p
LRESULT = ctypes.c_ssize_t
WNDPROC = ctypes.WINFUNCTYPE(LRESULT, HANDLE, wintypes.UINT,
                             wintypes.WPARAM, wintypes.LPARAM)


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG),
        ("biHeight", wintypes.LONG), ("biPlanes", wintypes.WORD),
        ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
        ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", wintypes.LONG),
        ("biYPelsPerMeter", wintypes.LONG), ("biClrUsed", wintypes.DWORD),
        ("biClrImportant", wintypes.DWORD),
    ]


class BITMAPINFO(ctypes.Structure):
    _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", wintypes.DWORD * 3)]


class PAINTSTRUCT(ctypes.Structure):
    _fields_ = [("hdc", ctypes.c_void_p), ("fErase", wintypes.BOOL),
                ("rcPaint", wintypes.RECT), ("fRestore", wintypes.BOOL),
                ("fIncUpdate", wintypes.BOOL),
                ("rgbReserved", ctypes.c_byte * 32)]


class POINT(ctypes.Structure):
    _fields_ = [("x", wintypes.LONG), ("y", wintypes.LONG)]


class SIZE(ctypes.Structure):
    _fields_ = [("cx", wintypes.LONG), ("cy", wintypes.LONG)]


class BLENDFUNCTION(ctypes.Structure):
    _fields_ = [("BlendOp", ctypes.c_ubyte), ("BlendFlags", ctypes.c_ubyte),
                ("SourceConstantAlpha", ctypes.c_ubyte),
                ("AlphaFormat", ctypes.c_ubyte)]


class WNDCLASSW(ctypes.Structure):
    _fields_ = [
        ("style", wintypes.UINT), ("lpfnWndProc", WNDPROC),
        ("cbClsExtra", ctypes.c_int), ("cbWndExtra", ctypes.c_int),
        ("hInstance", HANDLE), ("hIcon", HANDLE), ("hCursor", HANDLE),
        ("hbrBackground", HANDLE), ("lpszMenuName", wintypes.LPCWSTR),
        ("lpszClassName", wintypes.LPCWSTR),
    ]


# --- 64-bit safe argtypes/restype ---
u32.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
u32.FindWindowW.restype = HANDLE
u32.GetDC.argtypes = [HANDLE]
u32.GetDC.restype = HANDLE
u32.ReleaseDC.argtypes = [HANDLE, HANDLE]
u32.ReleaseDC.restype = ctypes.c_int
u32.GetWindowRect.argtypes = [HANDLE, ctypes.POINTER(wintypes.RECT)]
u32.GetWindowRect.restype = wintypes.BOOL
u32.SetWindowPos.argtypes = [HANDLE, HANDLE, ctypes.c_int, ctypes.c_int,
                             ctypes.c_int, ctypes.c_int, wintypes.UINT]
u32.SetWindowPos.restype = wintypes.BOOL
u32.MessageBoxW.argtypes = [HANDLE, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.UINT]
u32.MessageBoxW.restype = ctypes.c_int
u32.CreatePopupMenu.argtypes = []
u32.CreatePopupMenu.restype = HANDLE
u32.AppendMenuW.argtypes = [HANDLE, wintypes.UINT, ctypes.c_size_t, wintypes.LPCWSTR]
u32.AppendMenuW.restype = wintypes.BOOL
u32.TrackPopupMenuEx.argtypes = [HANDLE, wintypes.UINT, ctypes.c_int,
                                 ctypes.c_int, HANDLE, ctypes.c_void_p]
u32.TrackPopupMenuEx.restype = ctypes.c_int
u32.DestroyMenu.argtypes = [HANDLE]
u32.DestroyMenu.restype = wintypes.BOOL
u32.PostMessageW.argtypes = [HANDLE, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
u32.PostMessageW.restype = wintypes.BOOL
gdi32.CreateRectRgn.argtypes = [ctypes.c_int] * 4
gdi32.CreateRectRgn.restype = HANDLE
u32.SetWindowRgn.argtypes = [HANDLE, HANDLE, wintypes.BOOL]
u32.SetWindowRgn.restype = ctypes.c_int
u32.UpdateLayeredWindow.argtypes = [HANDLE, HANDLE, ctypes.POINTER(POINT),
                                    ctypes.POINTER(SIZE), HANDLE,
                                    ctypes.POINTER(POINT), wintypes.DWORD,
                                    ctypes.POINTER(BLENDFUNCTION), wintypes.DWORD]
u32.UpdateLayeredWindow.restype = wintypes.BOOL
u32.RegisterClassW.argtypes = [ctypes.POINTER(WNDCLASSW)]
u32.RegisterClassW.restype = wintypes.ATOM
k32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
k32.GetModuleHandleW.restype = HANDLE
u32.LoadCursorW.argtypes = [HANDLE, HANDLE]
u32.LoadCursorW.restype = HANDLE
u32.CreateWindowExW.argtypes = [wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR,
                                wintypes.DWORD, ctypes.c_int, ctypes.c_int,
                                ctypes.c_int, ctypes.c_int, HANDLE, HANDLE,
                                HANDLE, HANDLE]
u32.CreateWindowExW.restype = HANDLE
u32.SetTimer.argtypes = [HANDLE, wintypes.UINT, wintypes.UINT, HANDLE]
u32.SetTimer.restype = wintypes.UINT
u32.DrawTextW.argtypes = [HANDLE, wintypes.LPCWSTR, ctypes.c_int,
                          ctypes.POINTER(wintypes.RECT), wintypes.UINT]
u32.DrawTextW.restype = ctypes.c_int
u32.BeginPaint.argtypes = [HANDLE, ctypes.POINTER(PAINTSTRUCT)]
u32.BeginPaint.restype = HANDLE
u32.EndPaint.argtypes = [HANDLE, ctypes.POINTER(PAINTSTRUCT)]
u32.EndPaint.restype = wintypes.BOOL
u32.GetMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), HANDLE,
                            wintypes.UINT, wintypes.UINT]
u32.GetMessageW.restype = LRESULT
u32.TranslateMessage.argtypes = [ctypes.POINTER(wintypes.MSG)]
u32.DispatchMessageW.argtypes = [ctypes.POINTER(wintypes.MSG)]
u32.DefWindowProcW.argtypes = [HANDLE, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
u32.DefWindowProcW.restype = LRESULT
u32.SetCursorPos.argtypes = [ctypes.c_int, ctypes.c_int]
u32.GetCursorPos.argtypes = [ctypes.POINTER(POINT)]
u32.mouse_event.argtypes = [wintypes.DWORD, wintypes.DWORD, wintypes.DWORD,
                            wintypes.DWORD, wintypes.DWORD]

gdi32.CreateCompatibleDC.argtypes = [HANDLE]
gdi32.CreateCompatibleDC.restype = HANDLE
gdi32.DeleteDC.argtypes = [HANDLE]
gdi32.CreateDIBSection.argtypes = [HANDLE, ctypes.POINTER(BITMAPINFO),
                                   wintypes.UINT, ctypes.POINTER(HANDLE),
                                   HANDLE, wintypes.DWORD]
gdi32.CreateDIBSection.restype = HANDLE
gdi32.DeleteObject.argtypes = [HANDLE]
gdi32.SelectObject.argtypes = [HANDLE, HANDLE]
gdi32.SelectObject.restype = HANDLE
gdi32.CreateFontW.argtypes = [ctypes.c_int] * 13 + [wintypes.LPCWSTR]
gdi32.CreateFontW.restype = HANDLE
gdi32.SetBkMode.argtypes = [HANDLE, ctypes.c_int]
gdi32.SetTextColor.argtypes = [HANDLE, wintypes.COLORREF]

DIB_RGB_COLORS = 0
TRANSPARENT = 1
DT_LEFT = 0x0000
DT_VCENTER = 0x0004
DT_SINGLELINE = 0x0020
WM_DESTROY = 0x0002
WM_TIMER = 0x0113
WM_PAINT = 0x000F
WM_LBUTTONDOWN = 0x0201
WM_RBUTTONUP = 0x0205
MF_STRING = 0x0000
MF_CHECKED = 0x0008
TPM_LEFTALIGN = 0x0000
TPM_RIGHTBUTTON = 0x0002
TPM_RETURNCMD = 0x0100
IDM_TOGGLE_AUTOSTART = 1001
IDM_STATUS = 1002
IDM_CALENDAR = 1003
IDM_EXIT = 1004
WS_POPUP = 0x80000000
WS_VISIBLE = 0x10000000
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_TOPMOST = 0x00000008
WS_EX_NOACTIVATE = 0x08000000
WS_EX_LAYERED = 0x00080000
HWND_TOPMOST = ctypes.c_void_p(-1)
SWP_NOACTIVATE = 0x0010
SWP_SHOWWINDOW = 0x0040
AC_SRC_OVER = 0x00
AC_SRC_ALPHA = 0x01
ULW_ALPHA = 0x00000002
FW_NORMAL = 400
DEFAULT_CHARSET = 1
OUT_TT_PRECIS = 4
CLIP_DEFAULT_PRECIS = 0
CLEARTYPE_QUALITY = 5
FF_DONTCARE = 0

LEFT_X = 0          # 贴近屏幕最左边
TEXT_PAD = 2        # 文字距窗口左缘 2px，避免字形被裁切
MAIN_WIDTH = 140    # 主时钟宽度，足够容纳「12:52:42 农历冬月十九」
LINE_H = 14         # 两行行距（紧凑）


def log(msg):
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + msg + "\n")
    except Exception:
        pass


def msgbox(text):
    u32.MessageBoxW(None, text, "TaskbarLunarClock 任务栏农历时钟", 0x40)


def autostart_value():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
            val, _ = winreg.QueryValueEx(k, APP_NAME)
            return val
    except FileNotFoundError:
        return None
    except Exception:
        return None


def install_autostart():
    exe = sys.executable if getattr(sys, "frozen", False) else os.path.abspath(__file__)
    cmd = '"%s"' % exe
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, RUN_KEY, 0,
                            winreg.KEY_SET_VALUE) as k:
        winreg.SetValueEx(k, APP_NAME, 0, winreg.REG_SZ, cmd)
    log("autostart installed: %s" % cmd)
    msgbox("已设置开机启动（当前用户）\n\n" + cmd)


def uninstall_autostart():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0,
                            winreg.KEY_SET_VALUE) as k:
            winreg.DeleteValue(k, APP_NAME)
        log("autostart removed")
        msgbox("已取消开机启动。")
    except FileNotFoundError:
        msgbox("当前没有设置开机启动，无需取消。")


def show_status():
    val = autostart_value()
    if val:
        msgbox("开机启动：已开启\n\n" + val)
    else:
        msgbox("开机启动：未开启\n\n可运行 设置开机启动.bat 开启。")


def get_lunar():
    try:
        out = subprocess.check_output(
            [POWERSHELL, "-NoProfile", "-NonInteractive", "-Command", LUNAR_PS],
            stderr=subprocess.DEVNULL, timeout=8
        )
        return out.decode("utf-8", "replace").strip()
    except Exception as e:
        log("lunar error: %s" % e)
        return None


def make_dib(w, h):
    bmi = BITMAPINFO()
    bmi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
    bmi.bmiHeader.biWidth = w
    bmi.bmiHeader.biHeight = -h  # top-down
    bmi.bmiHeader.biPlanes = 1
    bmi.bmiHeader.biBitCount = 32
    bmi.bmiHeader.biCompression = 0
    bits = HANDLE()
    hbmp = gdi32.CreateDIBSection(None, ctypes.byref(bmi), DIB_RGB_COLORS,
                                  ctypes.byref(bits), None, 0)
    return hbmp, bits.value


def taskbar_rect():
    hwnd = u32.FindWindowW("Shell_TrayWnd", None)
    if not hwnd:
        return None
    r = wintypes.RECT()
    u32.GetWindowRect(hwnd, ctypes.byref(r))
    return (r.left, r.top, r.right, r.bottom)


class LunarClock:
    def __init__(self):
        self.hwnd = None
        self.width = MAIN_WIDTH
        self.height = 32
        self.lunar = get_lunar() or ""
        self.lunar_date = time.strftime("%Y-%m-%d")
        self.last_rect = None
        self.last_text = None

        self.hdc_mem = gdi32.CreateCompatibleDC(None)
        self.hbmp = None
        self.bits_addr = None
        self.pixels = None

        self.hfont = gdi32.CreateFontW(-11, 0, 0, 0, FW_NORMAL, 0, 0, 0,
                                       DEFAULT_CHARSET, OUT_TT_PRECIS,
                                       CLIP_DEFAULT_PRECIS, CLEARTYPE_QUALITY,
                                       FF_DONTCARE, "Microsoft YaHei")
        self.blend = BLENDFUNCTION(AC_SRC_OVER, 0, 255, AC_SRC_ALPHA)
        self.wndproc_ref = WNDPROC(self.wndproc)
        self.register()
        self.rebuild_bitmaps()

    def register(self):
        wc = WNDCLASSW()
        wc.lpfnWndProc = self.wndproc_ref
        wc.hInstance = k32.GetModuleHandleW(None)
        wc.lpszClassName = "TaskbarLunarClockClass"
        wc.hCursor = u32.LoadCursorW(None, HANDLE(32512))
        u32.RegisterClassW(ctypes.byref(wc))

    def create(self):
        ex = WS_EX_TOOLWINDOW | WS_EX_TOPMOST | WS_EX_NOACTIVATE | WS_EX_LAYERED
        self.hwnd = u32.CreateWindowExW(
            ex, "TaskbarLunarClockClass", "TaskbarLunarClock",
            WS_POPUP | WS_VISIBLE, LEFT_X, 0, self.width, self.height,
            None, None, k32.GetModuleHandleW(None), None)
        if not self.hwnd:
            log("CreateWindowEx failed main=%s" % self.hwnd)
            return False
        # 显式矩形区域，配合 1/255 背景 alpha 保留鼠标命中
        u32.SetWindowRgn(self.hwnd,
                         gdi32.CreateRectRgn(0, 0, self.width, self.height), True)
        u32.SetTimer(self.hwnd, 1, 1000, None)
        self.reposition()
        log("started hwnd=%s lunar=%s rect=%s transparent=alpha exe=%s"
            % (self.hwnd, self.lunar, self.last_rect, sys.executable))
        try:
            self.draw()
            log("initial draw ok")
        except Exception as e:
            log("initial draw error: %r" % (e,))
        return True

    def rebuild_bitmaps(self):
        if self.hbmp:
            gdi32.DeleteObject(self.hbmp)
        self.hbmp, self.bits_addr = make_dib(self.width, self.height)
        gdi32.SelectObject(self.hdc_mem, self.hbmp)
        self.pixels = (ctypes.c_ubyte * (self.width * self.height * 4)).from_address(
            self.bits_addr)
        self.last_text = None

    def reposition(self):
        tr = taskbar_rect()
        if not tr:
            return False
        if tr != self.last_rect:
            self.last_rect = tr
            new_h = max(32, tr[3] - tr[1])
            if new_h != self.height:
                self.height = new_h
                self.rebuild_bitmaps()
        y = tr[1]
        u32.SetWindowPos(self.hwnd, HWND_TOPMOST, LEFT_X, y,
                         self.width, self.height,
                         SWP_NOACTIVATE | SWP_SHOWWINDOW)
        return True

    def draw(self):
        today = time.strftime("%Y-%m-%d")
        if today != self.lunar_date or not self.lunar:
            self.lunar = get_lunar() or self.lunar
            self.lunar_date = today
        t = time.localtime()
        time_s = time.strftime("%H:%M:%S", t)
        date_s = "%d/%d/%d %s" % (t.tm_year, t.tm_mon, t.tm_mday, WEEK[t.tm_wday])
        lunar_s = "农历" + (self.lunar or "")
        text = (time_s, date_s, lunar_s)
        tr = self.last_rect
        if not tr:
            return
        if text == self.last_text:
            return
        self.last_text = text

        ctypes.memset(self.bits_addr, 0, self.width * self.height * 4)

        gdi32.SetBkMode(self.hdc_mem, TRANSPARENT)
        gdi32.SetTextColor(self.hdc_mem, 0x00FFFFFF)
        rc = wintypes.RECT()
        h = self.height

        def line(s, top, bottom):
            gdi32.SelectObject(self.hdc_mem, self.hfont)
            rc.left, rc.top, rc.right, rc.bottom = TEXT_PAD, top, self.width, bottom
            u32.DrawTextW(self.hdc_mem, s, -1, ctypes.byref(rc),
                          DT_LEFT | DT_VCENTER | DT_SINGLELINE)

        top0 = max(0, h - 2 * LINE_H)
        if h >= 2 * LINE_H:
            line(time_s + " " + lunar_s, top0, top0 + LINE_H)
            line(date_s, top0 + LINE_H, top0 + 2 * LINE_H)
        else:
            line(time_s + " " + lunar_s, 0, h)

        px = self.pixels
        for i in range(0, len(px), 4):
            lum = px[i]
            g = px[i + 1]
            r = px[i + 2]
            if g > lum:
                lum = g
            if r > lum:
                lum = r
            px[i] = lum
            px[i + 1] = lum
            px[i + 2] = lum
            px[i + 3] = lum if lum else 1

        pt_dst = POINT(LEFT_X, tr[1])
        sz = SIZE(self.width, self.height)
        pt_src = POINT(0, 0)
        hdc_screen = u32.GetDC(None)
        ok = u32.UpdateLayeredWindow(
            self.hwnd, hdc_screen, ctypes.byref(pt_dst), ctypes.byref(sz),
            self.hdc_mem, ctypes.byref(pt_src), 0, ctypes.byref(self.blend),
            ULW_ALPHA)
        u32.ReleaseDC(None, hdc_screen)
        if not ok:
            log("UpdateLayeredWindow failed err=%s" % ctypes.get_last_error())

    def open_calendar(self):
        tr = self.last_rect
        old = POINT()
        u32.GetCursorPos(ctypes.byref(old))
        x = tr[2] - 48
        y = tr[1] + self.height // 2
        u32.SetCursorPos(x, y)
        time.sleep(0.05)
        u32.mouse_event(0x0002, 0, 0, 0, 0)
        u32.mouse_event(0x0004, 0, 0, 0, 0)
        time.sleep(0.1)
        u32.SetCursorPos(old.x, old.y)

    def show_menu(self):
        # 右键菜单直接集成在 exe 内，无需外部 bat 文件
        installed = autostart_value() is not None
        menu = u32.CreatePopupMenu()
        if not menu:
            return
        label = "取消开机启动" if installed else "设置开机启动"
        u32.AppendMenuW(menu, MF_STRING | (MF_CHECKED if installed else 0),
                        IDM_TOGGLE_AUTOSTART, label)
        u32.AppendMenuW(menu, MF_STRING, IDM_STATUS, "查看开机启动状态")
        u32.AppendMenuW(menu, MF_STRING, IDM_CALENDAR, "打开系统日历")
        u32.AppendMenuW(menu, MF_STRING, IDM_EXIT, "退出程序")
        pt = POINT()
        u32.GetCursorPos(ctypes.byref(pt))
        cmd = u32.TrackPopupMenuEx(
            menu, TPM_LEFTALIGN | TPM_RIGHTBUTTON | TPM_RETURNCMD,
            pt.x, pt.y, self.hwnd, None)
        u32.DestroyMenu(menu)
        log("menu cmd=%s installed=%s" % (cmd, installed))
        try:
            if cmd == IDM_TOGGLE_AUTOSTART:
                if installed:
                    uninstall_autostart()
                else:
                    install_autostart()
            elif cmd == IDM_STATUS:
                show_status()
            elif cmd == IDM_CALENDAR:
                self.open_calendar()
            elif cmd == IDM_EXIT:
                u32.PostMessageW(self.hwnd, WM_DESTROY, 0, 0)
        except Exception as e:
            log("menu action error: %r" % (e,))

    def wndproc(self, hwnd, msg, wp, lp):
        if msg == WM_RBUTTONUP and hwnd == self.hwnd:
            try:
                self.show_menu()
            except Exception as e:
                log("menu error: %r" % (e,))
            return 0
        if msg == WM_TIMER:
            try:
                self.reposition()
                self.draw()
            except Exception as e:
                log("timer error: %r" % (e,))
            return 0
        if msg == WM_LBUTTONDOWN and hwnd == self.hwnd:
            try:
                self.open_calendar()
            except Exception as e:
                log("click error: %r" % (e,))
            return 0
        if msg == WM_PAINT:
            ps = PAINTSTRUCT()
            u32.BeginPaint(hwnd, ctypes.byref(ps))
            u32.EndPaint(hwnd, ctypes.byref(ps))
            self.draw()
            return 0
        if msg == WM_DESTROY and hwnd == self.hwnd:
            u32.PostQuitMessage(0)
            return 0
        return u32.DefWindowProcW(hwnd, msg, wp, lp)


def main():
    args = set(a.lower() for a in sys.argv[1:])
    if "--install-autostart" in args or "--install" in args:
        install_autostart()
        return 0
    if "--uninstall-autostart" in args or "--uninstall" in args:
        uninstall_autostart()
        return 0
    if "--status" in args:
        show_status()
        return 0
    # 单实例保护：已有覆盖窗口就不再重复创建
    if u32.FindWindowW("TaskbarLunarClockClass", "TaskbarLunarClock"):
        log("already running, exit")
        return 0
    app = LunarClock()
    if not app.create():
        return 1
    msg = wintypes.MSG()
    while u32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
        u32.TranslateMessage(ctypes.byref(msg))
        u32.DispatchMessageW(ctypes.byref(msg))
    return 0


if __name__ == "__main__":
    sys.exit(main())
