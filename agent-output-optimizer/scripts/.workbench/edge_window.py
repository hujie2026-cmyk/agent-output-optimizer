"""Manage each workpage's Edge window by its handoff ticket."""
import ctypes as c
from ctypes import wintypes as w
import subprocess
import threading
import time
from pathlib import Path
from receiver_browser import edge_path


class MonitorInfo(c.Structure):
    _fields_ = [("cbSize", w.DWORD), ("rcMonitor", w.RECT), ("rcWork", w.RECT), ("dwFlags", w.DWORD)]


def _rect_value(rect):
    return [rect.left, rect.top, rect.right, rect.bottom]


class EdgeWindow:
    def __init__(self, profile, on_closed, log=print):
        self.profile=Path(profile)
        self.on_closed=on_closed
        self.log=log
        self.lock=threading.RLock()
        self.windows = {}
        self.u=c.windll.user32
        try:self.u.SetProcessDpiAwarenessContext(c.c_void_p(-4))
        except Exception:pass
        self.u.IsWindow.argtypes=[w.HWND]
        self.u.GetForegroundWindow.restype=w.HWND
        self.u.SetForegroundWindow.argtypes=[w.HWND]
        self.u.ShowWindow.argtypes=[w.HWND,c.c_int]
        self.u.IsIconic.argtypes=[w.HWND]
        self.u.IsZoomed.argtypes=[w.HWND]
        self.u.PostMessageW.argtypes=[w.HWND,w.UINT,w.WPARAM,w.LPARAM]
        self.u.GetWindowTextLengthW.argtypes=[w.HWND]
        self.u.GetWindowTextW.argtypes=[w.HWND,w.LPWSTR,c.c_int]
        self.u.GetWindowRect.argtypes=[w.HWND,c.POINTER(w.RECT)]
        self.u.MonitorFromWindow.argtypes=[w.HWND,w.DWORD]
        self.u.MonitorFromWindow.restype=w.HANDLE
        self.u.GetMonitorInfoW.argtypes=[w.HANDLE,c.c_void_p]
        self.u.SetWindowPos.argtypes=[w.HWND,w.HWND,c.c_int,c.c_int,c.c_int,c.c_int,w.UINT]

    def _geometry(self,hwnd):
        r=w.RECT()
        if not hwnd or not self.u.GetWindowRect(hwnd,c.byref(r)):return {}
        info=MonitorInfo();info.cbSize=c.sizeof(info)
        rect=_rect_value(r)
        if not self.u.GetMonitorInfoW(self.u.MonitorFromWindow(hwnd,2),c.byref(info)):
            return {'rect':rect,'fullscreen':False}
        m=info.rcMonitor
        maximized=bool(self.u.IsZoomed(hwnd))
        fullscreen=not maximized and all(abs(a-b)<=2 for a,b in zip(rect,[m.left,m.top,m.right,m.bottom]))
        work=info.rcWork
        return {'rect':rect,'monitorRect':[m.left,m.top,m.right,m.bottom],
                'workRect':[work.left,work.top,work.right,work.bottom],
                'maximized':maximized,'fullscreen':fullscreen}

    def _target_work_rect(self, origin):
        current = self.u.MonitorFromWindow(origin, 2)
        monitors = []
        callback = c.WINFUNCTYPE(w.BOOL, w.HANDLE, w.HDC, c.POINTER(w.RECT), w.LPARAM)

        @callback
        def collect(handle, _dc, _rect, _data):
            info = MonitorInfo()
            info.cbSize = c.sizeof(info)
            if self.u.GetMonitorInfoW(handle, c.byref(info)):
                monitors.append((handle, _rect_value(info.rcMonitor), _rect_value(info.rcWork), bool(info.dwFlags & 1)))
            return True

        self.u.EnumDisplayMonitors(None, None, collect, 0)
        primary = next((monitor for monitor in monitors if monitor[3]), None)
        if primary is None:
            return self._geometry(origin).get("workRect")
        if current and current != primary[0]:
            return primary[2]
        secondary = [monitor for monitor in monitors if not monitor[3]]
        if not secondary:
            return primary[2]
        right_edge = primary[1][2]
        target = min(secondary, key=lambda monitor: (
            monitor[1][0] < right_edge,
            abs(monitor[1][0] - right_edge),
            abs(monitor[1][1] - primary[1][1]),
        ))
        return target[2]

    @staticmethod
    def _window_bounds(rect):
        left, top, right, bottom = rect
        margin = min(16, (right-left)//12, (bottom-top)//12)
        return left+margin, top+margin, right-left-2*margin, bottom-top-2*margin

    def _place_on_target(self, hwnd, item):
        target = item.get('workRect')
        if self.u.IsIconic(hwnd) or self.u.IsZoomed(hwnd):
            self.u.ShowWindow(hwnd, 9)  # SW_RESTORE
        if target:
            self.u.SetWindowPos(hwnd, None, *self._window_bounds(target), 0x0044)
        self.u.ShowWindow(hwnd, 3)  # SW_MAXIMIZE leaves the taskbar and browser chrome available.

    def open(self, url, ticket, origin_hwnd=None):
        with self.lock:
            if ticket in self.windows:
                self.focus(ticket)
                return False
            browser = edge_path()
            if not browser:
                raise OSError('未找到 Edge，请安装 Edge 后重试')
            started = time.perf_counter()
            origin = self.u.GetForegroundWindow() if origin_hwnd is None else origin_hwnd
            work_rect = self._target_work_rect(origin or self.u.GetForegroundWindow())
            self.profile.mkdir(parents=True, exist_ok=True)
            cmd = [browser, '--new-window', '--user-data-dir=' + str(self.profile),
                   '--no-first-run', '--disable-session-crashed-bubble']
            if work_rect:
                x, y, width, height = self._window_bounds(work_rect)
                cmd.extend([f'--window-position={x},{y}', f'--window-size={width},{height}'])
            cmd.append(url)
            try:
                child = subprocess.Popen(cmd)
            except Exception as e:
                self.log(f"Edge 启动失败：{e}")
                raise

            item = {'ticket': ticket, 'hwnd': None, 'started': started,
                    'closing': False, 'readySeconds': None, 'rect': None,
                    'workRect': work_rect, 'returnHwnd': origin}
            self.windows[ticket] = item
            threading.Thread(target=self._watch, args=(item,), daemon=True).start()
            getattr(self, 'log', print)(f"Edge 进程已启动：PID={getattr(child, 'pid', '?')}")
            return True

    def _find(self,ticket):
        found=[]
        proc=c.WINFUNCTYPE(w.BOOL,w.HWND,w.LPARAM)
        @proc
        def visit(hwnd,_):
            n=self.u.GetWindowTextLengthW(hwnd)
            if n:
                text=c.create_unicode_buffer(n+1)
                self.u.GetWindowTextW(hwnd,text,n+1)
                if '编辑窗口 '+ticket[:8] in text.value and self.u.IsWindowVisible(hwnd):
                    found.append(hwnd)
            return True
        self.u.EnumWindows(visit,0)
        return found[0] if found else None

    def _watch(self, item):
        ticket = item['ticket']
        # 循环监控窗口与进程生命周期
        while True:
            hwnd = item.get('hwnd')
            if hwnd and not self.u.IsWindow(hwnd):
                break
            if not hwnd:
                # Edge can hand off to a profile process and exit before the window appears.
                hwnd = self._find(ticket)
                if hwnd:
                    item['hwnd'] = hwnd
                    item['readySeconds'] = round(time.perf_counter() - item['started'], 3)
                    self._place_on_target(hwnd, item)
                    geometry = self._geometry(hwnd)
                    self.log(f"Edge 窗口就绪：{item['readySeconds']}s, fullscreen={geometry.get('fullscreen', False)}, HWND={hwnd}")
                    if item['closing']:
                        self.u.PostMessageW(hwnd,0x0010,0,0)
                elif time.perf_counter() - item['started'] >= 20:
                    self.log("Edge 工作页窗口未在 20 秒内就绪")
                    break
            time.sleep(0.5)

        with self.lock:
            self.windows.pop(ticket, None)
        self.on_closed(ticket)
        origin = item.get('returnHwnd')
        if item.get('returnOnClose') and origin and self.u.IsWindow(origin):
            try: self.u.SetForegroundWindow(origin)
            except Exception: pass

    def adopt(self,ticket):
        with self.lock:
            if ticket in self.windows:return True
            hwnd=self._find(ticket)
            if not hwnd:return False
            r=w.RECT();self.u.GetWindowRect(hwnd,c.byref(r))
            item={'ticket':ticket,'hwnd':hwnd,'started':time.perf_counter(),'child':None,'closing':False,
                  'readySeconds':0,'rect':[r.left,r.top,r.right,r.bottom],
                  'monitorRect':self._geometry(hwnd).get('monitorRect'),'returnHwnd':None}
            self.windows[ticket] = item
            threading.Thread(target=self._watch,args=(item,),daemon=True).start()
            return True

    def focus(self, ticket):
        with self.lock:
            item = self.windows.get(ticket)
            if item and not item['closing'] and item['hwnd']:
                hwnd = item['hwnd']
                if self.u.IsIconic(hwnd):
                    self.u.ShowWindow(hwnd, 9)
                self.u.SetForegroundWindow(hwnd)

    def close(self, ticket):
        with self.lock:
            item = self.windows.get(ticket)
            if not item:return False
            if item['closing']:return True
            hwnd = item['hwnd']
            item['closing'] = True
            item['returnOnClose'] = bool(hwnd and hwnd == self.u.GetForegroundWindow())
            if hwnd:self.u.PostMessageW(hwnd,0x0010,0,0)
            return True

    def foreground_ticket(self, hwnd):
        with self.lock:
            if hwnd:
                return next((ticket for ticket, item in self.windows.items() if item['hwnd'] == hwnd), None)

    def status(self):
        with self.lock:
            windows = [item for item in self.windows.values() if not item['hwnd'] or self.u.IsWindow(item['hwnd'])]
            if not windows:
                return {'open': False, 'count': 0}
            item = windows[-1]
            hwnd = item['hwnd']
            return {'open': True, 'count': len(windows), 'ready': bool(hwnd),
                    'readySeconds': item['readySeconds'],
                    **self._geometry(hwnd)}
