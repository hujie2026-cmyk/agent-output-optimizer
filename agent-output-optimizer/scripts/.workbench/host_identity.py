"""Read Windows process ownership to bind a WebView to its foreground AI host."""
import ctypes as c
from ctypes import wintypes as w


def foreground_window():
    u = c.windll.user32
    u.GetForegroundWindow.restype = w.HWND
    return u.GetForegroundWindow()


def foreground_pid(hwnd=None):
    u = c.windll.user32
    u.GetForegroundWindow.restype = w.HWND
    u.GetWindowThreadProcessId.argtypes = [w.HWND, c.POINTER(w.DWORD)]
    pid = w.DWORD()
    u.GetWindowThreadProcessId(hwnd or foreground_window(), c.byref(pid))
    return pid.value or None


class _ProcessEntry(c.Structure):
    _fields_ = [('dwSize', w.DWORD), ('cntUsage', w.DWORD),
                ('th32ProcessID', w.DWORD), ('th32DefaultHeapID', c.c_size_t),
                ('th32ModuleID', w.DWORD), ('cntThreads', w.DWORD),
                ('th32ParentProcessID', w.DWORD), ('pcPriClassBase', w.LONG),
                ('dwFlags', w.DWORD), ('szExeFile', w.WCHAR * 260)]


# 结构体与 argtypes 必须只定义/设置一次。此前 Entry 定义在函数内部，每次调用都会
# 生成新类型，而 argtypes 缓存的是上一次的类型，所以第二次调用就抛
# ctypes.ArgumentError（expected LP_Entry instance instead of pointer to Entry），
# 热键线程随之崩溃。
_k = c.windll.kernel32
_k.CreateToolhelp32Snapshot.argtypes = [w.DWORD, w.DWORD]
_k.CreateToolhelp32Snapshot.restype = w.HANDLE
_k.Process32FirstW.argtypes = [w.HANDLE, c.POINTER(_ProcessEntry)]
_k.Process32FirstW.restype = w.BOOL
_k.Process32NextW.argtypes = [w.HANDLE, c.POINTER(_ProcessEntry)]
_k.Process32NextW.restype = w.BOOL
_k.CloseHandle.argtypes = [w.HANDLE]


def process_ancestors(pid):
    k = _k
    snapshot = k.CreateToolhelp32Snapshot(2, 0)
    if snapshot == c.c_void_p(-1).value:
        return [pid]
    parents, names = {}, {}
    try:
        entry = _ProcessEntry();entry.dwSize = c.sizeof(entry)
        ok = k.Process32FirstW(snapshot, c.byref(entry))
        while ok:
            parents[entry.th32ProcessID] = entry.th32ParentProcessID
            names[entry.th32ProcessID] = entry.szExeFile.casefold()
            ok = k.Process32NextW(snapshot, c.byref(entry))
    finally:
        k.CloseHandle(snapshot)
    result = []
    launchers = {'explorer.exe','powershell.exe','pwsh.exe','cmd.exe',
                 'conhost.exe','windowsterminal.exe','services.exe','svchost.exe'}
    while pid and pid not in result and len(result) < 32:
        if names.get(pid) in launchers:break
        result.append(pid);pid = parents.get(pid)
    return result
