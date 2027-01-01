import json
import os
import subprocess
import sys
import unittest

from gooey.gui.util.quoting import quote


class TestQuoting(unittest.TestCase):

    def test_percent_signs_reach_the_program_unchanged(self):
        """
        Issue #1018 - on Windows, the shell replaced `%NAME%` with the
        environment variable of that name, even inside quotes
        """
        values = [
            '%GOOEY_TEST%',
            '100%GOOEY_TEST%',
            '%%GOOEY_TEST%%',
            '%GOOEY_TEST:a=b%',
            '%GOOEY_TEST:~0,2%',
            'C:\\%GOOEY_TEST%\\file.txt',
            'say "%GOOEY_TEST%"',
            '%GOOEY_TEST% & more',
            '50%',
            '50% to 60%',
            # the name and the closing `%` can be in different values
            '%GOOEY_TEST:',
            'a=b%',
        ]
        script = 'import json, sys; print(json.dumps(sys.argv[1:]))'
        command = ' '.join(quote(x) for x in [sys.executable, '-c', script] + values)
        env = dict(os.environ, GOOEY_TEST='expanded')
        output = subprocess.check_output(command, shell=True, env=env)
        self.assertEqual(json.loads(output), values)


if __name__ == '__main__':
    unittest.main()
