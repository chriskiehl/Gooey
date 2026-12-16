import argparse
import os
import shlex
import unittest

from gooey.gui import formatters
from gooey.gui.util.quoting import quote


class TestFormatters(unittest.TestCase):


    def test_counter_formatter(self):
        """
        Should return the first option repeated N times
        None if N is unspecified

        Issue #316 - using long-form argument caused formatter to produce incorrect output
        """
        expected_outputs = [
            (['-v', '--verbose'], '-v', 1),
            (['-v', '--verbose'], '-v -v', 2),
            (['-v', '--verbose'], '-v -v -v', 3),
            (['-v', '--verbose'], '', 0),
            # ensuring that log-forms are handled correctly
            (['--verbose', '-v'], '--verbose', 1),
            (['--verbose', '-v'], '--verbose --verbose', 2),
            (['--verbose', '-v'], '--verbose --verbose --verbose', 3),
            # single args
            (['-v'], '-v', 1),
            (['-v'], '-v -v', 2),
            (['--verbose'], '--verbose', 1),
            # bad inputs
            (['-v'], None, None),
            (['-v'], None, 'some-garbage'),
            (['-v'], None, 'af3gd'),
        ]

        for commands, expected, vebosity_level in expected_outputs:
            result = formatters.counter({'commands': commands}, vebosity_level)
            self.assertEqual(result, expected)
            # make sure that argparse actually accepts it as valid.
            if result:
                parser = argparse.ArgumentParser()
                parser.add_argument('-v', '--verbose', action='count')
                parser.parse_args(result.split())

    def test_multifilechooser_formatter(self):
        """
        Should return files (quoted), separated by spaces if there is more
        than one, preceeded by optional command if the argument is optional.

        Assumes the argument has been created with some form of nargs, which
        only makes sense for possibly choosing multiple values.
        """

        # Helper function to generalize the variants we need to test
        def multifilechooser_helper(names):
            # Note that the MultiFileChooser widget produces a single string with
            # paths separated by os.pathsep.
            if names:
                prefix = names[0] + ' '
            else:
                prefix = ''

            # Quoting is platform-specific: double quotes on Windows, single quotes elsewhere.
            expected_outputs = [
                (names, None, ''),
                (names, prefix + quote('abc'), 'abc'),
                (names, prefix + quote('abc') + ' ' + quote('def'), os.pathsep.join(['abc', 'def'])),
                # paths with spaces
                (names, prefix + quote('a b c'), 'a b c'),
                (names, prefix + quote('a b c') + ' ' + quote('d e f'), os.pathsep.join(['a b c', 'd e f'])),
            ]

            for commands, expected, widget_result in expected_outputs:
                result = formatters.multiFileChooser({'commands': commands}, widget_result)
                self.assertEqual(result, expected)
                # make sure that argparse actually accepts it as valid.
                if result:
                    parser = argparse.ArgumentParser()
                    if not names:
                        names = ["file"]
                    parser.add_argument(names[0], nargs='+')
                    parser.parse_args(shlex.split(result))

        # Positional argument, with nargs
        multifilechooser_helper([])

        # Optional argument, with nargs
        multifilechooser_helper(["-f", "--file"])

    def test_general_with_nargs_quotes_shell_metacharacters(self):
        """
        Regression test for the OS command injection: values for
        arguments declared with `nargs` must be quoted before being
        interpolated into the shell command string, so that shell
        metacharacters inside a value (e.g. `&` in a filename) can't
        break out into new commands.
        """
        metadata = {'commands': ['--file'], 'nargs': '+'}
        result = formatters.general(metadata, 'song.txt && id')
        self.assertTrue(result.startswith('--file '))
        payload = result[len('--file '):]
        # every word must survive as a *quoted* shell word: splitting
        # the payload must give back exactly the original words, with
        # nothing left over for the shell to interpret
        self.assertEqual(shlex.split(payload), ['song.txt', '&&', 'id'])
        self.assertNotEqual(payload, 'song.txt && id')

    def test_general_with_nargs_preserves_multiple_arguments(self):
        """
        Quoting must not collapse several arguments into one: a value
        holding multiple space-separated arguments (as produced for
        `nargs` inputs, including pre-quoted defaults) must still
        arrive at the child process as multiple arguments.
        """
        metadata = {'commands': ['--foo'], 'nargs': '+'}
        result = formatters.general(metadata, '"a b" "c"')
        payload = result[len('--foo '):]
        self.assertEqual(shlex.split(payload), ['a b', 'c'])

    def test_general_with_nargs_unbalanced_quotes_treated_as_single_value(self):
        """
        A value with unbalanced quotes (e.g. `it's.txt`, where the
        apostrophe looks like an opening quote to the shell) must not
        break argument splitting: it is treated as one argument and
        quoted whole.
        """
        metadata = {'commands': ['--file'], 'nargs': '+'}
        result = formatters.general(metadata, "it's.txt")
        payload = result[len('--file '):]
        self.assertEqual(shlex.split(payload), ["it's.txt"])

    def test_general_without_nargs_still_quotes(self):
        """Sanity check: the non-nargs path keeps its existing behavior."""
        metadata = {'commands': ['--msg']}
        self.assertEqual(
            formatters.general(metadata, 'hello & world'),
            '--msg ' + quote('hello & world'))
