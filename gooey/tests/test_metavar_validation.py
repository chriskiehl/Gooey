import unittest
from argparse import ArgumentParser

from gooey import GooeyParser


class TestMetavarValidation(unittest.TestCase):
    def test_invalid_tuple_is_rejected_when_adding_argument(self):
        cases = [
            {'nargs': 3, 'metavar': ('width', 'height')},
            {'nargs': 1, 'metavar': ('width', 'height')},
            {'metavar': ('width', 'height')},
            {'nargs': '?', 'metavar': ('width', 'height')},
            {'nargs': '+', 'metavar': ('one', 'two', 'three')},
            {'nargs': '*', 'metavar': ('one', 'two', 'three')},
            {'action': 'append', 'nargs': 3, 'metavar': ('width', 'height')},
            {'action': 'extend', 'nargs': 3, 'metavar': ('width', 'height')},
        ]
        for kwargs in cases:
            for container in ('parser', 'group', 'mutex'):
                names = ('size', '--size') if container != 'mutex' else ('--size',)
                for name in names:
                    with self.subTest(container=container, name=name, **kwargs):
                        with self.assertRaisesRegex(
                                ValueError, 'length of metavar tuple does not match nargs'):
                            ArgumentParser().add_argument(name, **kwargs)
                        parser = GooeyParser()
                        target = self.container(parser, container)
                        with self.assertRaisesRegex(
                                ValueError, 'length of metavar tuple does not match nargs'):
                            target.add_argument(name, **kwargs)
                        self.assertNotIn('size', [action.dest for action in parser._actions])

    def test_valid_tuple_and_string_metavars(self):
        cases = [
            ({'nargs': 2, 'metavar': ('width', 'height')}, ['10', '20'], ['10', '20']),
            ({'nargs': '+', 'metavar': ('first', 'rest')}, ['10', '20'], ['10', '20']),
            ({'nargs': '*', 'metavar': ('item',)}, ['10', '20'], ['10', '20']),
            ({'metavar': ('item',)}, ['10'], '10'),
            ({'nargs': 2, 'metavar': 'item'}, ['10', '20'], ['10', '20']),
            ({'action': 'append', 'nargs': 2, 'metavar': ('w', 'h')},
             ['10', '20'], [['10', '20']]),
            ({'action': 'extend', 'nargs': 2, 'metavar': ('w', 'h')},
             ['10', '20'], ['10', '20']),
        ]
        for kwargs, values, expected in cases:
            for container in ('parser', 'group', 'mutex'):
                with self.subTest(container=container, **kwargs):
                    parser = GooeyParser()
                    target = self.container(parser, container)
                    target.add_argument('--size', **kwargs)
                    self.assertEqual(parser._actions[-1].metavar, kwargs['metavar'])
                    self.assertEqual(
                        parser.parse_args(['--size', *values]).size, expected)
                    self.assertIn('usage:', parser.format_help())

    def test_boolean_metavar_remains_a_gui_label(self):
        for container in ('parser', 'group', 'mutex'):
            with self.subTest(container=container):
                parser = GooeyParser()
                self.container(parser, container).add_argument(
                    '--enabled', action='store_true', metavar='Enable feature')
                self.assertEqual(parser._actions[-1].metavar, 'Enable feature')
                self.assertTrue(parser.parse_args(['--enabled']).enabled)
                self.assertIn('--enabled', parser.format_help())

    def test_group_help_with_literal_percent_still_accepted(self):
        for container in ('group', 'mutex'):
            for metavar in ('amount', ('amount',)):
                with self.subTest(container=container, metavar=metavar):
                    parser = GooeyParser()
                    self.container(parser, container).add_argument(
                        '--p', metavar=metavar, help='50% done')
                    self.assertEqual(parser.parse_args(['--p', '10']).p, '10')
                    self.assertEqual(parser._actions[-1].metavar, metavar)

    def test_invalid_metavar_explains_how_to_fix(self):
        for container in ('parser', 'group', 'mutex'):
            with self.subTest(container=container):
                parser = GooeyParser()
                with self.assertRaisesRegex(
                        ValueError, 'Use a tuple matching nargs or a single metavar string'):
                    self.container(parser, container).add_argument(
                        '--p', nargs=3, metavar=('a', 'b'))
                self.assertNotIn('p', [action.dest for action in parser._actions])

    @staticmethod
    def container(parser, container):
        if container == 'group':
            return parser.add_argument_group('size')
        if container == 'mutex':
            return parser.add_mutually_exclusive_group()
        return parser
