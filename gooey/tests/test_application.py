import os
import shlex
import sys
import unittest
from argparse import ArgumentParser
from collections import namedtuple
from unittest.mock import patch
from unittest.mock import MagicMock

import colored
import wx

from gooey import GooeyParser
from gooey.gui import application
from gooey.gui.util.quoting import quote
from python_bindings import constants
from tests.harness import instrumentGooey

from gooey.tests import *

class TestGooeyApplication(unittest.TestCase):

    def testFullscreen(self):
        parser = self.basicParser()
        for shouldShow in [True, False]:
            with self.subTest('Should set full screen: {}'.format(shouldShow)):
                with instrumentGooey(parser, fullscreen=shouldShow) as (app, gapp):
                    self.assertEqual(gapp.IsFullScreen(), shouldShow)


    @patch("gui.containers.application.modals.confirmForceStop")
    def testGooeyRequestsConfirmationWhenShowStopWarningModalTrue(self, mockModal):
        """
        When show_stop_warning=False, Gooey should immediately kill the
        running program without additional user confirmation.

        Otherwise, Gooey should show a confirmation modal and, dependending on the
        user's choice, either do nothing or kill the running program.
        """
        Case = namedtuple('Case', ['show_warning', 'shouldSeeConfirm', 'userChooses', 'shouldHaltProgram'])
        testcases = [
            Case(show_warning=True, shouldSeeConfirm=True, userChooses=True, shouldHaltProgram=True),
            Case(show_warning=True, shouldSeeConfirm=True, userChooses=False, shouldHaltProgram=False),
            Case(show_warning=False, shouldSeeConfirm=False, userChooses='N/A', shouldHaltProgram=True),
        ]

        for case in testcases:
            mockModal.reset_mock()
            parser = self.basicParser()
            with instrumentGooey(parser, show_stop_warning=case.show_warning) as (app, gapp):
                mockClientRunner = MagicMock()
                mockModal.return_value = case.userChooses
                gapp.clientRunner = mockClientRunner

                gapp.onStopExecution()

                if case.shouldSeeConfirm:
                    mockModal.assert_called()
                else:
                    mockModal.assert_not_called()

                if case.shouldHaltProgram:
                    mockClientRunner.stop.assert_called()
                else:
                    mockClientRunner.stop.assert_not_called()

    @patch("gui.containers.application.modals.confirmForceStop")
    def testOnCloseShutsDownActiveClients(self, mockModal):
        """
        Issue 592: Closing the UI should clean up any actively running programs
        """
        parser = self.basicParser()
        with instrumentGooey(parser) as (app, gapp):
            gapp.clientRunner = MagicMock()
            gapp.destroyGooey = MagicMock()
            # mocking that the user clicks "yes shut down" in the warning modal
            mockModal.return_value = True
            gapp.onClose()

            mockModal.assert_called()
            gapp.destroyGooey.assert_called()


    def testTerminalColorChanges(self):
        ## Issue #625 terminal panel color wasn't being set due to a typo
        parser = self.basicParser()
        expectedColors = [(255, 0, 0, 255), (255, 255, 255, 255), (100, 100, 100,100)]
        for expectedColor in expectedColors:
            with instrumentGooey(parser, terminal_panel_color=expectedColor) as (app, gapp):
                foundColor = gapp.console.GetBackgroundColour()
                self.assertEqual(tuple(foundColor), expectedColor)


    def testFontWeightsGetSet(self):
        ## Issue #625 font weight wasn't being correctly passed to the terminal
        for weight in [constants.FONTWEIGHT_LIGHT, constants.FONTWEIGHT_BOLD]:
            parser = self.basicParser()
            with instrumentGooey(parser, terminal_font_weight=weight) as (app, gapp):
                terminal = gapp.console.textbox
                self.assertEqual(terminal.GetFont().GetWeight(), weight)

    def testSubparserProgHasNoColorCodes(self):
        # Python 3.14+ now automatically colors the output text of argparse
        # when run from a terminal. This test ensures that Gooey's subcommand
        # sidebar names are always plain text and do not include ANSI color codes.
        testcases = [
            # C1: Color output is disabled.
            # Expected: Prog is plain text with no ANSI escape codes.
            ({'PYTHON_COLORS': '0'}, 'program subcommand'),
            # C2: Color output is enabled.
            # Expected: Prog is plain text with no ANSI escape codes.
            ({'PYTHON_COLORS': '1'}, 'program subcommand'),
        ]
        for input_environment, expected_prog in testcases:
            with self.subTest(input_environment):
                with patch.dict(os.environ, input_environment):
                    parser = GooeyParser(prog='program')
                    subparsers = parser.add_subparsers(dest='command')
                    subcommand_parser = subparsers.add_parser('subcommand')
                actual_prog = subcommand_parser.prog
                self.assertEqual(actual_prog, expected_prog)

    def testRichtextControlsColorsConsoleText(self):
        # The console only turns 256-color ANSI codes (like \x1b[38;5;2m) into
        # colored text when richtext_controls=True. Otherwise the codes are
        # shown as plain text and the text keeps the terminal_font_color.
        # Each case writes "hello" wrapped in the 256-color code for green,
        # then reads back the console text and the color of "hello".
        testcases = [
            # C1: richtext_controls is not set (default False).
            # Expected: The color codes stay in the text as characters and
            # "hello" stays in the default black.
            ({}, '\x1b[38;5;2mhello\x1b[0m\n', '#000000'),
            # C2: richtext_controls is explicitly False.
            # Expected: As above, the color codes stay in the text as 
            # characters and "hello" stays in the default black.
            ({'richtext_controls': False}, '\x1b[38;5;2mhello\x1b[0m\n', '#000000'),
            # C3: richtext_controls is True.
            # Expected: The color codes are removed and "hello" is green.
            ({'richtext_controls': True}, 'hello\n', '#008000'),
        ]
        for input_options, expected_console_text, expected_hello_color in testcases:
            with self.subTest(input_options):
                parser = self.basicParser()
                with instrumentGooey(parser, **input_options) as (app, gapp):
                    gapp.console.appendText('\x1b[38;5;2mhello\x1b[0m\n')
                    actual_console_text = gapp.console.getText()
                    inside_hello_position = actual_console_text.find('hello') + 1
                    hello_style = wx.TextAttr()
                    gapp.console.textbox.GetStyle(inside_hello_position, hello_style)
                    actual_hello_color = hello_style.GetTextColour().GetAsString(wx.C2S_HTML_SYNTAX)
                self.assertEqual(actual_console_text, expected_console_text)
                self.assertEqual(actual_hello_color, expected_hello_color)

    def testRichtextControlsStylesConsoleText(self):
        # The console turns the ANSI bold and underline codes, and the codes
        # that end them, into styled text when richtext_controls=True. Each
        # case writes "hello" after a sequence of codes, then reads back the
        # console text and the style attributes of "hello" that the case checks.
        testcases = [
            # C1: Bold code (1).
            # Expected: The codes are removed and "hello" is bold, not underlined.
            ('\x1b[1mhello\n', {'bold': True, 'underlined': False}),
            # C2: Underline code (4).
            # Expected: The codes are removed and "hello" is underlined, not bold.
            ('\x1b[4mhello\n', {'bold': False, 'underlined': True}),
            # C3: Bold code (1) followed by the end bold code (21).
            # Expected: The codes are removed and "hello" is not bold.
            ('\x1b[1m\x1b[21mhello\n', {'bold': False}),
            # C4: Underline code (4) followed by the end underline code (24).
            # Expected: The codes are removed and "hello" is not underlined.
            ('\x1b[4m\x1b[24mhello\n', {'underlined': False}),
        ]
        for input_text, expected_hello_style in testcases:
            with self.subTest(input_text):
                parser = self.basicParser()
                with instrumentGooey(parser, richtext_controls=True) as (app, gapp):
                    gapp.console.appendText(input_text)
                    actual_console_text = gapp.console.getText()
                    hello_style = self.getConsoleTextStyle(gapp, 'hello')
                actual_hello_style = {name: hello_style[name] for name in expected_hello_style}
                self.assertEqual(actual_console_text, 'hello\n')
                self.assertEqual(actual_hello_style, expected_hello_style)

    def testRichtextControlsResetRestoresDefaultStyle(self):
        # The ANSI reset code (0) ends every style, so text after it looks
        # the same as text written before any codes.
        parser = self.basicParser()
        with instrumentGooey(parser, richtext_controls=True) as (app, gapp):
            gapp.console.appendText('plain \x1b[1m\x1b[4m\x1b[38;5;2m\x1b[0mhello\n')
            actual_console_text = gapp.console.getText()
            expected_hello_style = self.getConsoleTextStyle(gapp, 'plain')
            actual_hello_style = self.getConsoleTextStyle(gapp, 'hello')
        self.assertEqual(actual_console_text, 'plain hello\n')
        self.assertEqual(actual_hello_style, expected_hello_style)

    def testRichtextControlsRendersColoredLibraryOutput(self):
        # Output styled with the colored library, which the richtext docs
        # recommend, renders in the console with both colored 1.x and 2.x.
        # Version 1.4 and later only add codes when writing to a terminal, so
        # FORCE_COLOR is set here as a program run by Gooey needs to do.
        # Each case writes "hello" styled by colored, then reads back the
        # console text and the style attributes of "hello" that the case checks.
        testcases = [
            # C1: Foreground color by name.
            # Expected: The codes are removed and "hello" is green.
            (lambda: colored.fg('green'), {'color': '#008000'}),
            # C2: Bold attribute by name.
            # Expected: The codes are removed and "hello" is bold, not underlined.
            (lambda: colored.attr('bold'), {'bold': True, 'underlined': False}),
            # C3: Underline attribute by code.
            # Expected: The codes are removed and "hello" is underlined, not bold.
            (lambda: colored.attr(4), {'bold': False, 'underlined': True}),
            # C4: Foreground color and bold attribute combined with +.
            # Expected: The codes are removed and "hello" is bold and red.
            (lambda: colored.fg('red') + colored.attr('bold'), {'bold': True, 'color': '#800000'}),
        ]
        for input_style, expected_hello_style in testcases:
            with patch.dict(os.environ, {'FORCE_COLOR': '1'}):
                styled_hello = colored.stylize('hello', input_style()) + '\n'
            with self.subTest(styled_hello):
                parser = self.basicParser()
                with instrumentGooey(parser, richtext_controls=True) as (app, gapp):
                    gapp.console.appendText(styled_hello)
                    actual_console_text = gapp.console.getText()
                    hello_style = self.getConsoleTextStyle(gapp, 'hello')
                actual_hello_style = {name: hello_style[name] for name in expected_hello_style}
                self.assertEqual(actual_console_text, 'hello\n')
                self.assertEqual(actual_hello_style, expected_hello_style)

    def testDarkModeColorsWindow(self):
        # The window, header, and footer use dark backgrounds when the
        # system is in dark mode, so native text such as button labels,
        # which the system draws in white, stays readable. Each case builds
        # the window and reads back its background colors.
        testcases = [
            # C1: Light mode.
            # Expected: The light backgrounds Gooey has always used.
            (False, {'body': '#F0F0F0', 'header': '#FFFFFF', 'footer': '#F0F0F0'}),
            # C2: Dark mode.
            # Expected: Dark backgrounds.
            (True, {'body': '#292A31', 'header': '#19191D', 'footer': '#292A31'}),
        ]
        for input_dark_mode, expected_backgrounds in testcases:
            with self.subTest(dark_mode=input_dark_mode):
                parser = self.basicParser()
                with instrumentGooey(parser, dark_mode=input_dark_mode) as (app, gapp):
                    actual_backgrounds = {
                        'body': gapp.GetBackgroundColour().GetAsString(wx.C2S_HTML_SYNTAX),
                        'header': gapp.header.GetBackgroundColour().GetAsString(wx.C2S_HTML_SYNTAX),
                        'footer': gapp.footer.GetBackgroundColour().GetAsString(wx.C2S_HTML_SYNTAX),
                    }
                self.assertEqual(actual_backgrounds, expected_backgrounds)

    def testGetAppReusesRunningApp(self):
        # Gooey creates its wx.App before building the window settings so it
        # can check for dark mode, and must then reuse that App instead of
        # creating a second one.
        # Expected: The App that is already running is returned.
        actual_app = application.get_app()
        self.assertIs(actual_app, wx.GetApp())

    def testRichtextControlsRemovesEscapeCodesThatDoNotSetStyle(self):
        # Programs such as progress bars print escape codes that end in a
        # letter other than "m" to move the cursor or clear the line. The
        # console does not act on these codes, but it removes them and keeps
        # all of the text around them. Each case writes a line with such
        # codes, then reads back the console text.
        testcases = [
            # C1: Clear line code (2K) followed by text that contains "m".
            # Expected: The code is removed and all of the text is kept.
            ('\x1b[2Khello world mm\n', 'hello world mm\n'),
            # C2: Cursor up code (1A) with no "m" after it.
            # Expected: The code is removed and all of the text is kept.
            ('\x1b[1Aup\n', 'up\n'),
            # C3: Hide and show cursor codes (?25l, ?25h) around text.
            # Expected: The codes are removed and the text is kept.
            ('\x1b[?25lhello\x1b[?25h\n', 'hello\n'),
            # C4: One frame of a rich progress bar, which mixes a clear line
            # code with color codes.
            # Expected: All codes are removed and the label and bar are kept.
            ('\x1b[2KWorking \x1b[38;5;237m━━━━━\x1b[0m \x1b[35m100%\x1b[0m\n', 'Working ━━━━━ 100%\n'),
            # C5: Start of an escape code with no ending, at the end of the line.
            # Expected: The unfinished code is removed and the text is kept.
            ('hello\x1b[\n', 'hello\n'),
        ]
        for input_text, expected_console_text in testcases:
            with self.subTest(input_text):
                parser = self.basicParser()
                with instrumentGooey(parser, richtext_controls=True) as (app, gapp):
                    gapp.console.appendText(input_text)
                    actual_console_text = gapp.console.getText()
                self.assertEqual(actual_console_text, expected_console_text)

    def testRichtextControlsKeepsStyleAfterEscapeCodesThatDoNotSetStyle(self):
        # An escape code that does not set a style must not hide the style
        # code that follows it. Each case writes "hello" after a code that
        # does not set a style and the code for green, then reads back the
        # console text and the color of "hello".
        testcases = [
            # C1: Clear line code (2K) before the green code.
            # Expected: The codes are removed and "hello" is green.
            '\x1b[2K\x1b[38;5;2mhello\n',
            # C2: Hide cursor code (?25l) before the green code.
            # Expected: The codes are removed and "hello" is green.
            '\x1b[?25l\x1b[38;5;2mhello\n',
        ]
        for input_text in testcases:
            with self.subTest(input_text):
                parser = self.basicParser()
                with instrumentGooey(parser, richtext_controls=True) as (app, gapp):
                    gapp.console.appendText(input_text)
                    actual_console_text = gapp.console.getText()
                    actual_hello_color = self.getConsoleTextStyle(gapp, 'hello')['color']
                self.assertEqual(actual_console_text, 'hello\n')
                self.assertEqual(actual_hello_color, '#008000')

    def testRichtextControlsRendersCodesFromOtherLibraries(self):
        # The console understands the standard ANSI style codes, not only
        # the ones that the colored library sends. Each case writes "hello"
        # after a style code, then reads back the console text and the style
        # attributes of "hello" that the case checks.
        testcases = [
            # C1: Basic color code (31), as sent by termcolor and colorama.
            # Expected: The code is removed and "hello" is red.
            ('\x1b[31mhello\n', {'color': '#800000'}),
            # C2: Bright color code (92).
            # Expected: The code is removed and "hello" is bright green.
            ('\x1b[92mhello\n', {'color': '#00FF00'}),
            # C3: Bold, underline and color in one code, as sent by rich.
            # Expected: The code is removed and "hello" is bold, underlined and red.
            ('\x1b[1;4;31mhello\n', {'bold': True, 'underlined': True, 'color': '#800000'}),
            # C4: Color given as red, green and blue values (38;2).
            # Expected: The code is removed and "hello" has exactly that color.
            ('\x1b[38;2;18;52;86mhello\n', {'color': '#123456'}),
            # C5: Bold code (1) followed by the standard end bold code (22).
            # Expected: The codes are removed and "hello" is not bold.
            ('\x1b[1m\x1b[22mhello\n', {'bold': False}),
            # C6: Background color code (44).
            # Expected: The code is removed and "hello" has a blue background.
            ('\x1b[44mhello\n', {'background': '#000080'}),
        ]
        for input_text, expected_hello_style in testcases:
            with self.subTest(input_text):
                parser = self.basicParser()
                with instrumentGooey(parser, richtext_controls=True) as (app, gapp):
                    gapp.console.appendText(input_text)
                    actual_console_text = gapp.console.getText()
                    hello_style = self.getConsoleTextStyle(gapp, 'hello')
                actual_hello_style = {name: hello_style[name] for name in expected_hello_style}
                self.assertEqual(actual_console_text, 'hello\n')
                self.assertEqual(actual_hello_style, expected_hello_style)

    def testRichtextControlsKeepsStyleBetweenLines(self):
        # Gooey passes the program output to the console line by line. A
        # style that is not ended on one line carries on to the next line,
        # as it does in a terminal.
        parser = self.basicParser()
        with instrumentGooey(parser, richtext_controls=True) as (app, gapp):
            gapp.console.appendText('\x1b[1mhello\n')
            gapp.console.appendText('world\n')
            actual_console_text = gapp.console.getText()
            actual_world_bold = self.getConsoleTextStyle(gapp, 'world')['bold']
        self.assertEqual(actual_console_text, 'hello\nworld\n')
        self.assertEqual(actual_world_bold, True)

    def testRichtextControlsClearForgetsStyle(self):
        # Clearing the console, as Gooey does before each run, ends any
        # style left over from the previous run.
        parser = self.basicParser()
        with instrumentGooey(parser, richtext_controls=True) as (app, gapp):
            gapp.console.appendText('\x1b[1mhello\n')
            gapp.console.clear()
            gapp.console.appendText('world\n')
            actual_console_text = gapp.console.getText()
            actual_world_bold = self.getConsoleTextStyle(gapp, 'world')['bold']
        self.assertEqual(actual_console_text, 'world\n')
        self.assertEqual(actual_world_bold, False)

    def getConsoleTextStyle(self, gapp, text):
        inside_text_position = gapp.console.getText().find(text) + 1
        text_style = wx.TextAttr()
        gapp.console.textbox.GetStyle(inside_text_position, text_style)
        return {
            'bold': text_style.GetFontWeight() == wx.FONTWEIGHT_BOLD,
            'underlined': text_style.GetFontUnderlined(),
            'color': text_style.GetTextColour().GetAsString(wx.C2S_HTML_SYNTAX),
            'background': text_style.GetBackgroundColour().GetAsString(wx.C2S_HTML_SYNTAX),
        }


    def testProgressBarHiddenWhenDisabled(self):
        # Issue #722: The progress bar stays hidden while the program runs when
        # disable_progress_bar_animation=True. Each case starts a run with the
        # program itself mocked, then reads back whether the bar is shown.
        testcases = [
            # C1: disable_progress_bar_animation is not set (default False).
            # Expected: The progress bar is shown.
            ({}, True),
            # C2: disable_progress_bar_animation is explicitly False.
            # Expected: The progress bar is shown.
            ({'disable_progress_bar_animation': False}, True),
            # C3: disable_progress_bar_animation is True.
            # Expected: The progress bar is hidden.
            ({'disable_progress_bar_animation': True}, False),
            # C4: disable_progress_bar_animation is True and the program
            # reports its progress.
            # Expected: The progress bar is hidden.
            ({'disable_progress_bar_animation': True, 'progress_regex': r'(\d+)%'}, False),
        ]
        for input_options, expected_shown in testcases:
            with self.subTest(input_options):
                parser = self.basicParser()
                with instrumentGooey(parser, **input_options) as (app, gapp):
                    gapp.clientRunner = MagicMock()
                    gapp.onStart()
                    gapp.footer.updateProgressBar(progress=50)
                    actual_shown = gapp.footer.progress_bar.IsShown()
                self.assertEqual(actual_shown, expected_shown)

    def testPositionalArgsFollowParserOrder(self):
        # Issue #761: argparse assigns positional values in the order in which
        # the arguments were added to the parser. Gooey shows them group by
        # group, so it has to put them back into that order on the command line.
        def ungroupedLast(parser):
            first = parser.add_argument_group('first')
            second = parser.add_argument_group('second')
            first.add_argument('abc', default='abc')
            second.add_argument('def', default='def')
            parser.add_argument('hij', default='hij')

        def groupsCreatedInReverse(parser):
            second = parser.add_argument_group('second')
            first = parser.add_argument_group('first')
            first.add_argument('abc', default='abc')
            second.add_argument('def', default='def')
            first.add_argument('hij', default='hij')

        def optionalArgsInBetween(parser):
            group = parser.add_argument_group('group')
            group.add_argument('abc', default='abc')
            parser.add_argument('--foo', default='foo')
            parser.add_argument('def', default='def')
            group.add_argument('--bar', default='bar')
            group.add_argument('hij', default='hij')

        for add_arguments in [ungroupedLast, groupsCreatedInReverse, optionalArgsInBetween]:
            for parser in [ArgumentParser(), GooeyParser()]:
                with self.subTest(add_arguments.__name__, parser=type(parser).__name__):
                    add_arguments(parser)
                    with instrumentGooey(parser) as (app, gapp):
                        config = gapp.navbar.getActiveConfig()
                        actual_args = config.getPositionalArgs()
                    self.assertEqual(actual_args, [quote('abc'), quote('def'), quote('hij')])

    def testPositionalArgsFollowSubparserOrder(self):
        # Issue #761: each subparser has its own order, also when they share
        # arguments through `parents`.
        shared = ArgumentParser(add_help=False)
        shared.add_argument('abc', default='abc')
        other = ArgumentParser(add_help=False)
        other.add_argument('xyz', default='xyz')
        parser = GooeyParser()
        subparsers = parser.add_subparsers()
        first = subparsers.add_parser('first', parents=[shared])
        group = first.add_argument_group('group')
        group.add_argument('def', default='def')
        first.add_argument('hij', default='hij')
        subparsers.add_parser('second', parents=[other, shared])
        with instrumentGooey(parser) as (app, gapp):
            actual_args = [page.getPositionalArgs() for page in gapp.configs]
        self.assertEqual(actual_args, [
            [quote('abc'), quote('def'), quote('hij')],
            [quote('xyz'), quote('abc')],
        ])

    def testPositionalArgsFromOlderBuildConfig(self):
        # A config file saved by an older Gooey (`load_build_config`) has no
        # `positional_order`. Its arguments stay in the order they are shown.
        parser = ArgumentParser()
        group = parser.add_argument_group('group')
        group.add_argument('abc', default='abc')
        parser.add_argument('def', default='def')
        with instrumentGooey(parser) as (app, gapp):
            config = gapp.navbar.getActiveConfig()
            config.rawWidgets.pop('positional_order', None)
            actual_args = config.getPositionalArgs()
        self.assertEqual(actual_args, [quote('def'), quote('abc')])

    def testTupleMetavarNamesEachValue(self):
        # Issue #199: the window failed to open for a tuple `metavar`.
        for parser in [ArgumentParser(), GooeyParser()]:
            with self.subTest(parser=type(parser).__name__):
                parser.add_argument('integers', type=int, nargs=2, metavar=('first', 'second'))
                group = parser.add_mutually_exclusive_group()
                group.add_argument('--size', nargs=2, metavar=('width', 'height'))
                with instrumentGooey(parser) as (app, gapp):
                    config = gapp.navbar.getActiveConfig()
                    integers, radio_group = config.reifiedWidgets
                    size = radio_group.widgets[0]
                    integers.setValue('1 2')
                    self.assertEqual(integers.label.GetLabel(), 'first second')
                    self.assertEqual(size.label.GetLabel(), 'width height')
                    self.assertEqual(config.getPositionalArgs(), ['{} {}'.format(quote('1'), quote('2'))])

    def testOptionalPositionalArgsKeepTheirPlace(self):
        # Issue #1021: positionals with `nargs='*'` or `nargs='?'` are shown
        # as optional arguments, but argparse still reads them by position.
        cases = [
            ('middle', ['first', ('extra', '*'), 'last'], {'extra': 'm1 m2'},
             {'first': 'A', 'extra': ['m1', 'm2'], 'last': 'Z'}),
            ('middle', ['first', ('extra', '?'), 'last'], {'extra': 'M'},
             {'first': 'A', 'extra': 'M', 'last': 'Z'}),
            ('end', ['first', ('extra', '*')], {'extra': 'm1 m2'},
             {'first': 'A', 'extra': ['m1', 'm2']}),
            ('end', ['first', ('extra', '?')], {'extra': 'M'},
             {'first': 'A', 'extra': 'M'}),
            ('only', [('extra', '*')], {'extra': 'm1 m2'},
             {'extra': ['m1', 'm2']}),
            ('empty', ['first', ('extra', '*'), 'last'], {},
             {'first': 'A', 'extra': [], 'last': 'Z'}),
            ('empty', ['first', ('extra', '?'), 'last'], {},
             {'first': 'A', 'extra': None, 'last': 'Z'}),
        ]
        for name, positionals, values, expected in cases:
            with self.subTest(name, positionals=positionals):
                parser = GooeyParser()
                parser.add_argument('--foo')
                for arg in positionals:
                    dest, nargs = arg if isinstance(arg, tuple) else (arg, None)
                    parser.add_argument(dest, nargs=nargs)
                values = {'first': 'A', 'last': 'Z', '--foo': 'bar', **values}
                # Gooey replaces `parse_args` while the parser is instrumented
                with instrumentGooey(parser) as (app, gapp):
                    for widget in gapp.navbar.getActiveConfig().reifiedWidgets:
                        if widget._id in values:
                            widget.setValue(values[widget._id])
                    command = gapp.buildCliString()
                args = shlex.split(command.split('--ignore-gooey', 1)[1])
                actual = vars(ArgumentParser.parse_args(parser, args))
                self.assertEqual(actual, {'foo': 'bar', **expected})

    def testEmptyOptionalPositionalAddsNothing(self):
        # Issue #1021: without values there is nothing to separate with `--`.
        parser = ArgumentParser()
        parser.add_argument('extra', nargs='*')
        with instrumentGooey(parser) as (app, gapp):
            command = gapp.buildCliString()
        self.assertTrue(command.rstrip().endswith('--ignore-gooey'), command)

    def basicParser(self):
        parser = ArgumentParser()
        parser.add_argument('--foo')
        return parser




if __name__ == '__main__':
    unittest.main()