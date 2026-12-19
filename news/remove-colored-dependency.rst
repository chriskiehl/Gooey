**Added:**

* <news item>

**Changed:**

* <news item>

**Deprecated:**

* <news item>

**Removed:**

* Remove ``colored`` from Gooey's dependencies. Gooey no longer uses it, so installing Gooey no longer installs ``colored``. Programs that import ``colored`` will fail with ``ModuleNotFoundError: No module named 'colored'`` on a fresh install. To fix this, add ``colored`` to your program's requirements or run ``pip install colored``. That installs ``colored`` 2.x, which renamed some 1.x names, such as ``colored.fore.RED`` (now ``colored.Fore.red``), ``colored.style.BOLD`` (now ``colored.Style.bold``), and ``attr('underlined')`` (now ``attr('underline')``). Pin ``colored<2`` or switch to the 2.x names. The rich text console still styles output from ``colored`` 1.x and 2.x.

**Fixed:**

* <news item>

**Security:**

* <news item>
