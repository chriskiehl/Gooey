import unittest
from argparse import ArgumentParser
from unittest.mock import MagicMock, patch

from gooey.gui.util import time as timingModule

from tests.harness import instrumentGooey
from gooey.tests import *


class TestFooterTimeRemaining(unittest.TestCase):

    def make_parser(self):
        parser = ArgumentParser(description='description')
        return parser

    def test_time_remaining_visibility(self):
        # Visibility of the time remaining text while the program is running.
        # Only show_time_remaining affects it; hide_time_remaining_on_complete does not.
        testcases = [
            # C1: No timing options are given.
            # Expected: Text is hidden, since show_time_remaining defaults to False.
            ({}, False),
            # C2: show_time_remaining is True.
            # Expected: Text is shown.
            ({'show_time_remaining': True}, True),
            # C3: show_time_remaining is False.
            # Expected: Text is hidden.
            ({'show_time_remaining': False}, False),
            # C4: show_time_remaining is True and hide_time_remaining_on_complete is True.
            # Expected: Text is shown and hide_time_remaining_on_complete does not
            # affect the visibility while running, since it only applies after completion.
            ({'show_time_remaining': True, 'hide_time_remaining_on_complete': True}, True),
            # C5: show_time_remaining is False and hide_time_remaining_on_complete is False.
            # Expected: Text is hidden and hide_time_remaining_on_complete does not
            # affect the visibility while running, since it only applies after completion.
            ({'show_time_remaining': False, 'hide_time_remaining_on_complete': False}, False),
        ]
        for input_timing_options, expected_is_text_shown in testcases:
            with self.subTest(input_timing_options):
                with instrumentGooey(self.make_parser(), timing_options=input_timing_options) as (app, gooeyApp):
                    gooeyApp.showConsole()
                    actual_is_text_shown = gooeyApp.footer.time_remaining_text.IsShown()
                    self.assertEqual(actual_is_text_shown, expected_is_text_shown)

    def test_time_remaining_visibility_on_complete(self):
        # Visibility of the time remaining text once the program completes.
        # Only hide_time_remaining_on_complete affects it; show_time_remaining does not.
        testcases = [
            # C1: No timing options are given.
            # Expected: Text is hidden, since hide_time_remaining_on_complete defaults to True.
            ({}, False),
            # C2: hide_time_remaining_on_complete is True.
            # Expected: Text is hidden.
            ({'hide_time_remaining_on_complete': True}, False),
            # C3: hide_time_remaining_on_complete is False.
            # Expected: Text is shown.
            ({'hide_time_remaining_on_complete': False}, True),
            # C4: show_time_remaining is True and hide_time_remaining_on_complete is True.
            # Expected: Text is hidden and show_time_remaining does not
            # affect the visibility once the program has finished,
            # since it only applies while running.
            ({'show_time_remaining': True, 'hide_time_remaining_on_complete': True}, False),
            # C5: show_time_remaining is True and hide_time_remaining_on_complete is False.
            # Expected: Text is shown and show_time_remaining does not
            # affect the visibility once the program has finished,
            # since it only applies while running.
            ({'show_time_remaining': True, 'hide_time_remaining_on_complete': False}, True),
        ]
        for input_timing_options, expected_is_text_shown in testcases:
            with self.subTest(input_timing_options):
                with instrumentGooey(self.make_parser(), timing_options=input_timing_options) as (app, gooeyApp):
                    gooeyApp.showComplete()
                    actual_is_text_shown = gooeyApp.footer.time_remaining_text.IsShown()
                    self.assertEqual(actual_is_text_shown, expected_is_text_shown)




class TestTimeRemainingCountdown(unittest.TestCase):

    def setUp(self):
        self.now = 100.0
        self.published = []
        clock = patch.object(timingModule, 'get_current_time', lambda: self.now)
        clock.start()
        self.addCleanup(clock.stop)
        timer = patch.object(timingModule.wx, 'Timer', MagicMock())
        timer.start()
        self.addCleanup(timer.stop)
        subscribe = patch.object(timingModule.pub, 'subscribe')
        subscribe.start()
        self.addCleanup(subscribe.stop)
        send = patch.object(timingModule.pub, 'send_message', self.recordMessage)
        send.start()
        self.addCleanup(send.stop)
        self.timing = timingModule.Timing(MagicMock())
        self.timing.start()

    def recordMessage(self, event, **kwargs):
        self.published.append(kwargs)

    def publishAt(self, elapsed):
        self.now = 100.0 + elapsed
        self.timing.publishTime()
        message = self.published[-1]
        return message['elapsed_time'], message['estimatedRemaining']

    def test_no_estimate_before_progress(self):
        self.assertEqual(self.publishAt(5), ('00:05', None))

    def test_remaining_time_counts_down_between_updates(self):
        self.now = 110.0
        self.timing._updateEstimate(progress=50)
        self.assertEqual(self.publishAt(10), ('00:10', '00:10'))
        self.assertEqual(self.publishAt(11), ('00:11', '00:09'))
        self.assertEqual(self.publishAt(12), ('00:12', '00:08'))

    def test_new_progress_replaces_estimate(self):
        self.now = 110.0
        self.timing._updateEstimate(progress=50)
        self.now = 115.0
        self.timing._updateEstimate(progress=75)
        self.assertEqual(self.publishAt(15), ('00:15', '00:05'))
        self.assertEqual(self.publishAt(17), ('00:17', '00:03'))

    def test_remaining_time_stops_at_zero(self):
        self.now = 110.0
        self.timing._updateEstimate(progress=50)
        self.assertEqual(self.publishAt(20), ('00:20', '00:00'))
        self.assertEqual(self.publishAt(30), ('00:30', '00:00'))

    def test_reset_and_restart(self):
        self.now = 110.0
        self.timing._updateEstimate(progress=50)
        self.timing._updateEstimate(progress=0)
        self.assertEqual(self.publishAt(11), ('00:11', None))

        self.now = 112.0
        self.timing._updateEstimate(progress=50)
        self.now = 120.0
        self.timing.start()
        self.assertEqual(self.publishAt(21), ('00:01', None))

        self.now = 124.0
        self.timing._updateEstimate(progress=100)
        self.assertEqual(self.publishAt(26), ('00:06', '00:00'))


if __name__ == '__main__':
    unittest.main()
