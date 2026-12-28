import json
import subprocess
import sys
import unittest

from gooey.gui.util.quoting import quote


class TestQuoting(unittest.TestCase):

    def test_quoted_values_reach_the_program_unchanged(self):
        """
        Quoted values are joined into one string and run through the shell, so
        the program must receive every value exactly as it was entered.

        Issue #336 - on Windows, a trailing backslash (e.g. picking `C:\\` in a
        DirChooser) escaped the closing quote, so the value swallowed the
        arguments that came after it
        """
        values = [
            'C:\\',
            'D:\\my data\\',
            '\\\\server\\share\\',
            'ends with two\\\\',
            'C:\\Users\\bob',
            'say "hi"',
            'backslash before a quote \\" here',
            'ends with both \\"',
            'hello & world',
            "it's",
            'plain',
        ]
        script = 'import json, sys; print(json.dumps(sys.argv[1:]))'
        command = ' '.join(quote(x) for x in [sys.executable, '-c', script] + values)
        output = subprocess.check_output(command, shell=True)
        self.assertEqual(json.loads(output), values)


if __name__ == '__main__':
    unittest.main()
