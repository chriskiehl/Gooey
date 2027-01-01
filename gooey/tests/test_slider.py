import unittest
from unittest.mock import patch

from tests.harness import instrumentGooey
from gooey import GooeyParser
from gooey.tests import *

class TestGooeySlider(unittest.TestCase):

    def makeParser(self, **kwargs):
        parser = GooeyParser(description='description')
        parser.add_argument('--slider', widget="Slider", **kwargs)
        return parser


    def testSliderDefault(self):
        cases = [
            [{}, 0],
            [{'default': 0}, 0],
            [{'default': 10}, 10],
            [{'default': 76}, 76],
            # note that WX caps the value
            # unless explicitly widened via gooey_options
            [{'default': 81234}, 100],
            # here we set the max to something higher than
            # the default and all works as expected.
            # this is a TODO for validation
            [{'default': 81234, 'gooey_options': {'max': 99999}}, 81234],

            # Initial Value cases
            [{}, 0],
            [{'gooey_options': {'initial_value': 0}}, 0],
            [{'gooey_options': {'initial_value': 10}}, 10],
            [{'gooey_options': {'initial_value': 76}}, 76],
            # note that WX caps the value
            # unless explicitly widened via gooey_options
            [{'gooey_options': {'initial_value': 81234}}, 100],
            # here we set the max to something higher than
            # the default and all works as expected.
            # this is a TODO for validation
            [{'gooey_options': {'initial_value': 81234, 'max': 99999}}, 81234],
        ]
        for inputs, expected in cases:
            with self.subTest(inputs):
                parser = self.makeParser(**inputs)
                with instrumentGooey(parser) as (app, gooeyApp):
                    slider = gooeyApp.configs[0].reifiedWidgets[0]
                    self.assertEqual(slider.getValue()['rawValue'], expected)

    def testZerosAreReturned(self):
        """
        Originally the formatter was dropping '0' due to
        it being interpreted as falsey
        """
        parser = self.makeParser()
        with instrumentGooey(parser) as (app, gooeyApp):
            field = gooeyApp.configs[0].reifiedWidgets[0]
            result = field.getValue()
            self.assertEqual(result['rawValue'], 0)
            self.assertIsNotNone(result['cmd'])

    def testSliderIncrementConfiguresLineAndPageSize(self):
        cases = [
            ({'min': 0, 'max': 100, 'increment': 5}, 5, 10),
            ({'min': 0, 'max': 100, 'increment': 7}, 7, 7),
            ({'min': 0, 'max': 100, 'increment': 25}, 25, 25),
        ]
        for opts, expected_line, expected_page in cases:
            with self.subTest(opts):
                parser = self.makeParser(gooey_options=opts)
                with instrumentGooey(parser) as (app, gooeyApp):
                    slider = gooeyApp.configs[0].reifiedWidgets[0]
                    self.assertEqual(slider.widget.GetLineSize(), expected_line)
                    self.assertEqual(slider.widget.GetPageSize(), expected_page)

    def testSliderIncrementSnapsSliderEvents(self):
        cases = [
            ({'min': 0, 'max': 100, 'increment': 10}, 23, 20),
            ({'min': 0, 'max': 100, 'increment': 10}, 27, 30),
            # Midpoints snap consistently half-up instead of banker's rounding
            ({'min': 0, 'max': 100, 'increment': 10}, 5, 10),
            ({'min': 0, 'max': 100, 'increment': 10}, 15, 20),
            ({'min': 0, 'max': 100, 'increment': 10}, 25, 30),
            ({'min': 5, 'max': 25, 'increment': 5}, 12, 10),
            ({'min': 5, 'max': 25, 'increment': 5}, 13, 15),
            ({'min': -10, 'max': 10, 'increment': 5}, -7, -5),
            # Non-grid maximum remains a reachable stop
            ({'min': 0, 'max': 11, 'increment': 4}, 9, 8),
            ({'min': 0, 'max': 11, 'increment': 4}, 10, 11),
            ({'min': 0, 'max': 11, 'increment': 4}, 11, 11),
            ({'min': 0, 'max': 13, 'increment': 10}, 11, 10),
            ({'min': 0, 'max': 13, 'increment': 10}, 12, 13),
            ({'min': 0, 'max': 13, 'increment': 10}, 13, 13),
        ]
        for opts, dragged_to, expected in cases:
            with self.subTest((opts, dragged_to)):
                parser = self.makeParser(gooey_options=opts)
                with instrumentGooey(parser) as (app, gooeyApp):
                    slider = gooeyApp.configs[0].reifiedWidgets[0]
                    slider.widget.SetValue(dragged_to)
                    event = wx.CommandEvent(wx.wxEVT_SLIDER, slider.widget.GetId())
                    event.SetEventObject(slider.widget)
                    slider.widget.ProcessEvent(event)
                    self.assertEqual(slider.getValue()['rawValue'], expected)
                    self.assertEqual(slider.getValue()['cmd'], f"--slider '{expected}'")

    def testSliderIncrementKeyboardNavigation(self):
        def press_key(widget, key_code):
            event = wx.KeyEvent(wx.wxEVT_KEY_DOWN)
            event.SetKeyCode(key_code)
            event.SetEventObject(widget)
            widget.ProcessEvent(event)

        # Non-grid maximum: 0 -> 4 -> 8 -> 11 and back down 11 -> 8 -> 4 -> 0
        parser = self.makeParser(
            default=0,
            gooey_options={'min': 0, 'max': 11, 'increment': 4},
        )
        with instrumentGooey(parser) as (app, gooeyApp):
            slider = gooeyApp.configs[0].reifiedWidgets[0]
            for expected in (4, 8, 11, 11):
                press_key(slider.widget, wx.WXK_RIGHT)
                self.assertEqual(slider.getValue()['rawValue'], expected)
            for expected in (8, 4, 0, 0):
                press_key(slider.widget, wx.WXK_LEFT)
                self.assertEqual(slider.getValue()['rawValue'], expected)
            press_key(slider.widget, wx.WXK_END)
            self.assertEqual(slider.getValue()['rawValue'], 11)
            press_key(slider.widget, wx.WXK_HOME)
            self.assertEqual(slider.getValue()['rawValue'], 0)

        # Page Up / Page Down step by multiples of increment
        parser = self.makeParser(
            default=0,
            gooey_options={'min': 0, 'max': 100, 'increment': 5},
        )
        with instrumentGooey(parser) as (app, gooeyApp):
            slider = gooeyApp.configs[0].reifiedWidgets[0]
            page_size = slider.widget.GetPageSize()
            press_key(slider.widget, wx.WXK_PAGEUP)
            self.assertEqual(slider.getValue()['rawValue'], page_size)
            press_key(slider.widget, wx.WXK_PAGEDOWN)
            self.assertEqual(slider.getValue()['rawValue'], 0)

    def testSliderIncrementSnapsDefaultAndSetValue(self):
        parser = self.makeParser(
            default=23,
            gooey_options={'min': 0, 'max': 100, 'increment': 10},
        )
        with instrumentGooey(parser) as (app, gooeyApp):
            slider = gooeyApp.configs[0].reifiedWidgets[0]
            self.assertEqual(slider.getValue()['rawValue'], 20)
            slider.setValue(37)
            self.assertEqual(slider.getValue()['rawValue'], 40)

        # Default equal to a non-grid maximum is preserved
        parser = self.makeParser(
            default=11,
            gooey_options={'min': 0, 'max': 11, 'increment': 4},
        )
        with instrumentGooey(parser) as (app, gooeyApp):
            slider = gooeyApp.configs[0].reifiedWidgets[0]
            self.assertEqual(slider.getValue()['rawValue'], 11)

    def testSliderInvalidIncrementRaises(self):
        for bad in [0, -5, True, 1.5]:
            with self.subTest(bad=bad):
                parser = self.makeParser(gooey_options={'increment': bad})
                with self.assertRaises(ValueError) as ctx:
                    with instrumentGooey(parser):
                        pass
                msg = str(ctx.exception)
                self.assertIn(repr(bad), msg)
                self.assertIn("gooey_options", msg)


if __name__ == '__main__':
    unittest.main()