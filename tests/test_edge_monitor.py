"""A normal window must open on the display opposite the invoking screen."""
import ctypes
from ctypes import wintypes
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'agent-output-optimizer/scripts/.workbench'))
from edge_window import EdgeWindow


class User32:
    foreground = 111
    monitors = (1, 2)

    def EnumDisplayMonitors(self, _dc, _clip, callback, data):
        for monitor in self.monitors:
            callback(monitor, None, None, data)
        return True

    def GetForegroundWindow(self):
        return self.foreground

    def GetWindowRect(self, hwnd, pointer):
        rect = ctypes.cast(pointer, ctypes.POINTER(wintypes.RECT)).contents
        values = (60, 100, 1600, 950) if hwnd == 111 else (1920, 0, 3840, 1080)
        rect.left, rect.top, rect.right, rect.bottom = values
        return 1

    def MonitorFromWindow(self, hwnd, _flags):
        return 1 if hwnd == 111 else 2

    def GetMonitorInfoW(self, monitor, pointer):
        info = pointer._obj
        rect = info.rcMonitor
        rect.left, rect.top, rect.right, rect.bottom = (0, 0, 1920, 1080) if monitor == 1 else (1920, 0, 3840, 1080)
        info.dwFlags = int(monitor == 1)
        work = info.rcWork
        work.left, work.top, work.right, work.bottom = rect.left, rect.top, rect.right, rect.bottom-40
        return 1

    def IsIconic(self, _hwnd):
        return False

    def IsZoomed(self, hwnd):
        return getattr(self, 'shown', None) == (hwnd, 3)

    def ShowWindow(self, hwnd, state):
        self.shown = (hwnd, state)

    def SetForegroundWindow(self, hwnd):
        self.foreground = hwnd

    def SetWindowPos(self, hwnd, _after, x, y, width, height, _flags):
        self.placed = (hwnd, x, y, width, height)
        return 1

    def IsWindow(self, hwnd):
        return hwnd != getattr(self, 'closed', None)

    def PostMessageW(self, hwnd, message, _wparam, _lparam):
        if message == 0x0010:self.closed = hwnd


class MonitorTest(unittest.TestCase):
    def test_invoking_screen_is_captured_before_edge_takes_focus(self):
        edge = EdgeWindow.__new__(EdgeWindow)
        edge.u = User32()
        edge.lock = __import__('threading').RLock()
        edge.windows = {}
        opened = []

        def launch(args, **_kwargs):
            opened.append(args)
            edge.u.foreground = 222
            return SimpleNamespace()

        with TemporaryDirectory() as directory:
            edge.profile = Path(directory)
            with patch('edge_window.edge_path', return_value='edge.exe'), \
                 patch('edge_window.subprocess.Popen', side_effect=launch), \
                 patch('edge_window.threading.Thread'):
                edge.open('http://localhost/view', 'ticket')
            item = edge.windows['ticket']
            self.assertEqual(item['returnHwnd'], 111, 'Edge stole the origin window before it was remembered')
            self.assertIn('--window-position=1936,16', opened[0])
            self.assertIn('--window-size=1888,1008', opened[0])
            self.assertNotIn('--start-fullscreen', opened[0])
            self.assertNotIn('--start-maximized', opened[0])
            self.assertEqual(item['workRect'], [1920, 0, 3840, 1040])
            edge._place_on_target(222, item)
            self.assertEqual(edge.u.placed, (222, 1936, 16, 1888, 1008))
            self.assertEqual(edge.u.shown, (222, 3))
            self.assertTrue(edge._geometry(222)['maximized'])
            self.assertFalse(edge._geometry(222)['fullscreen'])
            item['hwnd'] = 222
            edge.u.placed = 'user moved window'
            edge.focus('ticket')
            self.assertEqual(edge.u.placed, 'user moved window')

    def test_two_windows_close_and_return_independently(self):
        edge = EdgeWindow.__new__(EdgeWindow)
        edge.u = User32()
        edge.lock = __import__('threading').RLock()
        edge.windows = {}
        closed = []
        edge.on_closed = closed.append
        with TemporaryDirectory() as directory:
            edge.profile = Path(directory)
            with patch('edge_window.edge_path', return_value='edge.exe'), \
                 patch('edge_window.subprocess.Popen'), patch('edge_window.threading.Thread'):
                edge.open('http://localhost/a', 'a', 111)
                edge.open('http://localhost/b', 'b', 222)
            a, b = edge.windows['a'], edge.windows['b']
            a['hwnd'], b['hwnd'] = 333, 444
            self.assertEqual(edge.status()['count'], 2)
            self.assertIsNone(edge.foreground_ticket(555))
            for item, origin, remaining in ((b, 222, 1), (a, 111, 0)):
                edge.u.foreground = item['hwnd']
                self.assertEqual(edge.foreground_ticket(edge.u.foreground), item['ticket'])
                self.assertTrue(edge.close(item['ticket']))
                edge._watch(item)
                self.assertEqual(edge.u.foreground, origin)
                self.assertEqual(edge.status()['count'], remaining)
            self.assertEqual(closed, ['b', 'a'])


    def test_right_agent_opens_on_primary_and_single_display_falls_back(self):
        edge = EdgeWindow.__new__(EdgeWindow)
        edge.u = User32()
        self.assertEqual(edge._target_work_rect(222), [0, 0, 1920, 1040])
        edge.u.monitors = (1,)
        self.assertEqual(edge._target_work_rect(111), [0, 0, 1920, 1040])


if __name__ == '__main__':
    unittest.main()
