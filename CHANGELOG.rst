=============
Release notes
=============

.. current developments

1.0.9
=====

**Added:**

* Support the standard ANSI style codes in the rich text console, not only the ones that ``colored`` sends. Output from other libraries, such as ``termcolor``, ``colorama``, or ``rich``, is now styled too. This adds basic and bright colors, colors given as red, green, and blue values, background colors, italic text, the standard end bold code (``22``), and several styles combined in one code such as ``\x1b[1;31m``.
* Add a ``news/`` directory and ``CHANGELOG.rst``. Each pull request now adds a news item, and the news items are merged into ``CHANGELOG.rst`` at release time.
* Add support for Python 3.15.
* Add a release workflow. Pushing a version tag merges ``news/`` into ``CHANGELOG.rst`` and publishes the release to GitHub and PyPI. Add a matrix test workflow to dispatch before a release. The release checklist is now a GitHub issue template, and the bug report template moved to ``.github/ISSUE_TEMPLATE``.

**Changed:**

* Read escape codes with a parser in ``gooey/gui/util/ansi.py`` that does not need ``wx``. The rich text console no longer uses a lookup table of the exact codes that ``colored`` sends.
* ``nargs`` argument values are no longer expanded by the shell: wildcards (``*.txt``), home (``~``), and environment variables (``$VAR``) in user-supplied values are now passed literally to the user program.

**Fixed:**

* Fix a style left on at the end of one run carrying over into the output of the next run in the rich text console.
* Fix the wrong file picker showing for arguments that read a file. Arguments with a read mode ``argparse.FileType``, such as ``type=argparse.FileType('r')``, now use the ``FileChooser`` widget, which opens an existing file, instead of the ``FileSaver`` widget, which warned that the file would be overwritten. Write modes still use ``FileSaver``, and a widget set by the user is kept.
* Fix unreadable text in dark mode, such as white text on white backgrounds, on macOS and Linux. When the system is in dark mode, Gooey's default colors now switch to dark backgrounds with light text. Colors set by the user are kept, and light mode looks the same as before.
* Fix search finding no matches in a ``FilterableDropdown`` after ``poll_external_updates`` fills it with new choices.
* Fix ``MultiFileChooser`` and ``MultiDirChooser`` passing a list ``default`` or ``initial_value`` to the program as one single path.
* Fix the rich text console dropping text, or showing stray characters such as ``?25h``, when a program prints escape codes that do not end in ``m``, such as the cursor and line codes that progress bars use.
* Fix positional arguments getting each other's values when they are added to argument groups in a different order than Gooey displays them.
* Accept the entered number in required ``IntegerField``, ``DecimalField`` and ``Slider`` widgets, and a checked box in required ``CheckBox`` and ``BlockCheckbox`` widgets, instead of always reporting "This field is required".
* Open the window for arguments with a tuple ``metavar`` (e.g. ``nargs=2, metavar=('first', 'second')``) and show all of the names as the label, instead of failing with a ``TypeError``.
* Fix the progress bar still showing while the program runs when ``disable_progress_bar_animation=True``. The bar is now hidden, including when ``progress_regex`` is set. To keep the bar, remove ``disable_progress_bar_animation`` from the Gooey options.
* Keep the remaining time estimate visible when the program prints a log line between progress updates.
* Fix ``colored`` 1.4+ and 2.x output showing without colors in the rich text console. Gooey now sets ``FORCE_COLOR=1`` for the program it runs when ``richtext_controls=True``, unless ``FORCE_COLOR`` or ``NO_COLOR`` is already set.

**Removed:**

* Remove ``colored`` from Gooey's dependencies. Gooey no longer uses it, so installing Gooey no longer installs ``colored``. Programs that import ``colored`` will fail with ``ModuleNotFoundError: No module named 'colored'`` on a fresh install. To fix this, add ``colored`` to your program's requirements or run ``pip install colored``. That installs ``colored`` 2.x, which renamed some 1.x names, such as ``colored.fore.RED`` (now ``colored.Fore.red``), ``colored.style.BOLD`` (now ``colored.Style.bold``), and ``attr('underlined')`` (now ``attr('underline')``). Pin ``colored<2`` or switch to the 2.x names. The rich text console still styles output from ``colored`` 1.x and 2.x.
* Remove unused imports of the wxPython inspection tool, ``wx.lib.inspection``, which is only used for debugging.

**Security:**

* Fixed OS command injection via unquoted ``nargs`` values interpolated into the shell invocation (`#994 <https://github.com/chriskiehl/Gooey/issues/994>`_).


Release notes for 1.0.8.2 and earlier are in `docs/releases <https://github.com/chriskiehl/Gooey/tree/master/docs/releases>`_.
