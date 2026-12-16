import os
import shlex

import itertools

from gooey.gui.util.quoting import quote


def checkbox(metadata, value):
    return metadata['commands'][0] if value else None


def radioGroup(metadata, value):
    # TODO
    try:
        return self.commands[self._value.index(True)][0]
    except ValueError:
        return None


def multiFileChooser(metadata, value):
    paths = ' '.join(quote(x) for x in value.split(os.pathsep) if x)
    if metadata['commands'] and paths:
        return u'{} {}'.format(metadata['commands'][0], paths)
    return paths or None


def textArea(metadata, value):
    if metadata['commands'] and value:
        return '{} {}'.format(metadata['commands'][0], quote(value.encode('unicode_escape')))
    else:
        return quote(value.encode('unicode_escape')) if value else ''


def commandField(metadata, value):
    if metadata['commands'] and value:
        return u'{} {}'.format(metadata['commands'][0], value)
    else:
        return value or None


def counter(metatdata, value):
    '''
    Returns
      str(option_string * DropDown Value)
      e.g.
      -vvvvv
    '''
    if not str(value).isdigit():
        return None
    command = str(metatdata['commands'][0]).strip()
    return ' '.join(itertools.repeat(command, int(value)))


def dropdown(metadata, value):
    if value == 'Select Option':
        return None
    elif metadata['commands'] and value:
        return u'{} {}'.format(metadata['commands'][0], quote(value))
    else:
        return quote(value) if value else ''


def listbox(meta, value):
    if meta['commands'] and value:
        return u'{} {}'.format(meta['commands'][0], ' '.join(map(quote, value)))
    else:
        return ' '.join(map(quote, value)) if value else ''


def strip_wrapping_quotes(token):
    """
    Remove one layer of surrounding double quotes from a token.

    Needed on Windows, where shlex has to run in non-posix mode
    (so backslashes in paths survive) and therefore keeps quote
    characters as part of the tokens it returns.
    """
    if len(token) >= 2 and token.startswith('"') and token.endswith('"'):
        return token[1:-1]
    return token


def quote_nargs_value(value):
    """
    Quote a (possibly multi-argument) value for safe interpolation
    into the shell command string.

    `nargs` arguments arrive as a single string which may hold several
    space-separated arguments. Split it back into individual arguments
    and quote each one, so shell metacharacters inside any single value
    (e.g. `&` in a filename) can't break out into new commands.
    """
    try:
        # POSIX shells understand quoting, so let shlex honor (and strip)
        # it; cmd.exe doesn't, so split naively there and strip one layer
        # of double quotes ourselves below.
        tokens = shlex.split(str(value), posix=(os.name != 'nt'))
    except ValueError:
        # unbalanced quotes or similar: treat the whole thing as one
        # argument rather than failing
        tokens = [str(value)]
    if os.name == 'nt':
        tokens = [strip_wrapping_quotes(token) for token in tokens]
    return ' '.join(quote(token) for token in tokens)


def general(metadata, value):
    if metadata.get('commands') and value:
        if not metadata.get('nargs'):
            v = quote(value)
        else:
            v = quote_nargs_value(value)
        return u'{0} {1}'.format(metadata['commands'][0], v)
    else:
        if not value:
            return None
        elif not metadata.get('nargs'):
            return quote(value)
        else:
            return quote_nargs_value(value)

