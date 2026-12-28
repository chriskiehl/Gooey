import re
import sys


if sys.platform.startswith("win"):
  def quote(value):
    # Backslashes directly before a quote escape it, including the closing
    # quote added here, so they have to be doubled (e.g. `C:\` -> `"C:\\"`)
    escaped = re.sub(r'(\\+)(?="|\Z)', r'\1\1', u'{}'.format(value))
    return u'"{}"'.format(escaped.replace(u'"', u'""'))
else:  # POSIX shell
  def quote(value):
    return u"'{}'".format(u'{}'.format(value).replace(u"'", u"'\\''"))

