import argparse
import os
import unittest

from gooey import GooeyParser
from gooey.gui.components.widgets.core import chooser
from gooey.gui.util.quoting import quote
from gooey.tests import *
from tests.harness import instrumentGooey


class MockWxMDD:
    def GetPaths(self):
        pass

class TestChooserResults(unittest.TestCase):

    def test_multiDirChooserGetResult(self):
        expected_outputs = [
            (None, "", [""]),

            # Windows
            ('nt', "C:", ["OS and System (C:)"]),
            ('nt', "D:\\A Folder\\Yep Another One",
             ["Other Stuff (D:)\\A Folder\\Yep Another One"]),
            ('nt', "A:\\Wow Remember Floppy Drives;E:\\Righto Then",
             ["Flipflop (A:)\\Wow Remember Floppy Drives",
              "Elephants Only (E:)\\Righto Then"])
        ]

        for osname, expected, pathsoutput in expected_outputs:
            if not osname or osname == os.name:
                chooser.MDD.MultiDirDialog = MockWxMDD
                chooser.MDD.MultiDirDialog.GetPaths = lambda self : pathsoutput
                result = chooser.MultiDirChooser.getResult(None, MockWxMDD())
                print(result)
                self.assertEqual(result, expected)

    def test_unchanged_list_default_is_passed_as_separate_paths(self):
        # Issue #758: the list was passed as one path: "['a b', 'c']"
        for widget in ['MultiFileChooser', 'MultiDirChooser']:
            with self.subTest(widget):
                parser = GooeyParser()
                parser.add_argument('--foo', nargs='+', widget=widget, default=['a b', 'c'])
                with instrumentGooey(parser) as (app, gapp):
                    value = gapp.configs[0].reifiedWidgets[0].getValue()
                self.assertEqual(value['cmd'], '--foo {} {}'.format(quote('a b'), quote('c')))

if __name__ == '__main__':
    unittest.main()
