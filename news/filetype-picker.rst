**Added:**

* <news item>

**Changed:**

* <news item>

**Deprecated:**

* <news item>

**Removed:**

* <news item>

**Fixed:**

* Fix the wrong file picker showing for arguments that read a file. Arguments with a read mode ``argparse.FileType``, such as ``type=argparse.FileType('r')``, now use the ``FileChooser`` widget, which opens an existing file, instead of the ``FileSaver`` widget, which warned that the file would be overwritten. Write modes still use ``FileSaver``, and a widget set by the user is kept.

**Security:**

* <news item>
