"""Silent regression checks for real editor/session call patterns."""
from pathlib import Path
import inspect
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'agent-output-optimizer/scripts/.workbench'))
from workbench_sync import WorkbenchHub


class MultiWindowRecovery(unittest.TestCase):
    def setUp(self):
        self.hub = WorkbenchHub()

    def register(self, path, client='shared-host', view='view-1', **kw):
        if 'view_id' in inspect.signature(self.hub.register).parameters:
            kw['view_id'] = view
        return self.hub.register(Path(path), 'customer-workpage-v1', client, **kw)

    def test_reconnect_is_idempotent(self):
        first = self.register('a.html')
        again = self.register('a.html')
        self.assertEqual(first, again)
        self.assertTrue(self.hub.state(again)['editable'])
        self.assertEqual(len(self.hub.sessions), 1)

    def test_same_file_sidebars_can_edit_without_a_fullscreen(self):
        a = self.register('a.html', view='a')
        b = self.register('a.html', view='b')
        self.assertNotEqual(a, b)
        self.assertTrue(self.hub.state(a)['editable'])
        self.assertTrue(self.hub.state(b)['editable'])
        self.assertTrue(self.hub.may_save(a))
        self.assertTrue(self.hub.may_save(b))

    def test_many_files_do_not_share_edit_permissions(self):
        tokens = [self.register(f'{i}.html', view=f'v{i}') for i in range(30)]
        for token in tokens:
            self.assertTrue(self.hub.state(token)['editable'])
            self.assertTrue(self.hub.may_save(token))

    def test_fullscreen_pins_only_its_own_document(self):
        a = self.register('a.html', view='a')
        mirror = self.register('a.html', view='mirror')
        other = self.register('b.html', view='other')
        ticket = self.hub.begin_external(a, '<p>body</p>', 'hash')
        edge = self.register('a.html', client='edge', view='edge', external=True, ticket=ticket)
        self.assertFalse(self.hub.state(edge)['editable'])
        self.hub.finish_external_save(Path('a.html'), ticket)
        self.assertTrue(self.hub.state(edge)['editable'])
        self.assertFalse(self.hub.state(a)['editable'])
        self.assertFalse(self.hub.state(mirror)['editable'])
        self.assertTrue(self.hub.state(other)['editable'])
        self.assertEqual(edge, self.register('a.html', client='edge', view='edge', external=True, ticket=ticket))
        self.hub.window_closed(ticket)
        self.assertTrue(self.hub.state(a, True)['editable'])
        self.assertTrue(self.hub.state(mirror, True)['editable'])


if __name__ == '__main__':
    unittest.main()
