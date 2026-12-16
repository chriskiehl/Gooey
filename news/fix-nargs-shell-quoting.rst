**Added:**

* <news item>

**Changed:**

* ``nargs`` argument values are no longer expanded by the shell: wildcards (``*.txt``), home (``~``), and environment variables (``$VAR``) in user-supplied values are now passed literally to the user program.

**Deprecated:**

* <news item>

**Removed:**

* <news item>

**Fixed:**

* <news item>

**Security:**

* Fixed OS command injection via unquoted ``nargs`` values interpolated into the shell invocation (`#994 <https://github.com/chriskiehl/Gooey/issues/994>`_).
