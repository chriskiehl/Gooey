import re
import sys


if sys.platform.startswith("win"):
  def quote(value):
    escaped = u'{}'.format(value).replace(u'"', u'""')
    # cmd.exe expands `%NAME%` and `%NAME:x=y%` even inside quotes. Closing and
    # reopening the quotes around the `%` makes them part of the name, so no
    # variable matches. Backslashes before a quote have to be doubled.
    escaped = re.sub(r'(\\*)%(?=[^%]*[%:])', r'\1\1"%"', escaped)
    return u'"{}"'.format(escaped)
else:  # POSIX shell
  def quote(value):
    return u"'{}'".format(u'{}'.format(value).replace(u"'", u"'\\''"))

