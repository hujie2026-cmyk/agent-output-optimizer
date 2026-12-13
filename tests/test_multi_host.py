"""Global Alt+W must route to the foreground AI host, never a background poller."""
import inspect
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1] / 'agent-output-optimizer/scripts/.workbench'
sys.path.insert(0, str(ROOT))
from workbench_sync import WorkbenchHub


class HostRoutingTest(unittest.TestCase):
    def setUp(self):
        self.clock = [100.0]
        self.hub = WorkbenchHub(clock=lambda: self.clock[0])
        # Browser network helpers run in child processes, not necessarily the HWND PID.
        self.ancestors = lambda pid: {211: [211, 21], 311: [311, 31]}.get(pid, [pid])
        self.wb = self.hub.register(Path('workbuddy.html'), 'customer-workpage-v1', 'wb', pid=211)
        self.codex = self.hub.register(Path('codex.html'), 'customer-workpage-v1', 'codex', pid=311)
        self.hub.activate(self.wb)
        self.hub.state(self.codex, focused=True)  # Background WebView reports focus incorrectly.

    def dispatch(self, pid):
        # Retain the old call site to demonstrate the actual wrong-target regression.
        if 'foreground_pid' not in inspect.signature(self.hub.open_command).parameters:
            return self.hub.open_command()
        return self.hub.open_command(pid, self.ancestors)

    def test_workbuddy_ignores_codex_background_focus(self):
        self.assertTrue(self.dispatch(21))
        self.assertEqual(self.hub.state(self.wb)['commands'], ['open-edge'])
        self.assertEqual(self.hub.state(self.codex)['commands'], [])

    def test_unknown_foreground_does_not_open_another_apps_page(self):
        self.assertFalse(self.dispatch(99))
        self.assertEqual(self.hub.state(self.codex)['commands'], [])

    def test_released_view_is_not_a_shortcut_target(self):
        self.hub.release(self.wb)
        self.assertFalse(self.dispatch(21))

    def test_invoking_window_is_bound_to_its_own_host_session(self):
        self.assertTrue(self.hub.open_command(21, self.ancestors, origin_hwnd=101))
        self.assertEqual(self.hub.sessions[self.wb]['openOriginHwnd'], 101)
        self.assertNotIn('openOriginHwnd', self.hub.sessions[self.codex])

    def test_two_agent_windows_with_the_same_process_route_by_hwnd(self):
        first = self.hub.register(Path('chat-a.html'), 'customer-workpage-v1', 'a', pid=311)
        second = self.hub.register(Path('chat-b.html'), 'customer-workpage-v1', 'b', pid=311)
        self.hub.activate(first, 101)
        self.clock[0] += 1
        self.hub.activate(second, 202)
        self.assertTrue(self.hub.open_command(31, self.ancestors, origin_hwnd=101))
        self.assertEqual(self.hub.state(first)['commands'], ['open-edge'])
        self.assertEqual(self.hub.state(second)['commands'], [])

    def test_hidden_chat_does_not_get_alt_w_in_the_same_host_window(self):
        first = self.hub.register(Path('chat-a.html'), 'customer-workpage-v1', 'a', pid=311)
        second = self.hub.register(Path('chat-b.html'), 'customer-workpage-v1', 'b', pid=311)
        self.hub.activate(second, 101)
        self.clock[0] += 1
        self.hub.activate(first, 101)
        self.hub.state(first, visible=False)
        self.assertTrue(self.hub.open_command(31, self.ancestors, origin_hwnd=101))
        self.assertEqual(self.hub.state(first)['commands'], [])
        self.assertEqual(self.hub.state(second)['commands'], ['open-edge'])


if __name__ == '__main__':
    unittest.main()
