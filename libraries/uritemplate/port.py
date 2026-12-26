"""uritemplate in Blood: `expand`, `partial`, `variables` and `URITemplate`."""
import marshal

import mor_ffi

_lib = mor_ffi.Library("uritemplate")
_expand = _lib.bytes_out("uritemplate_expand", "[u8] [u8] bool")
_variables = _lib.bytes_out("uritemplate_variables", "[u8]")


def _fill(uri, var_dict, overrides, partial):
    if var_dict:
        values = var_dict.copy()
        values.update(overrides)
    else:
        values = overrides
    try:
        data = marshal.dumps(values, 2)
        text = uri.encode()
    except ValueError:
        raise mor_ffi.Unsupported("lone surrogates or values that are not plain Python types") from None
    if data[:1] != b"{":
        raise mor_ffi.Unsupported("the variables must be a dictionary")
    return _expand(text, data, len(data), partial).decode()


def variables(uri):
    """The names of the variables in order, as a list."""
    try:
        text = uri.encode()
    except UnicodeEncodeError:
        raise mor_ffi.Unsupported("lone surrogates") from None
    return marshal.loads(_variables(text))


class URITemplate:
    def __init__(self, uri):
        self.uri = uri
        self.variable_names = variables(uri)

    def __str__(self):
        return self.uri

    def __repr__(self):
        return f'URITemplate("{self.uri}")'

    def __eq__(self, other):
        return self.uri == other.uri if isinstance(other, URITemplate) else NotImplemented

    def __hash__(self):
        return hash(self.uri)

    def expand(self, var_dict=None, **kwargs):
        return _fill(self.uri, var_dict, kwargs, False)

    def partial(self, var_dict=None, **kwargs):
        return URITemplate(_fill(self.uri, var_dict, kwargs, True))


def expand(uri, var_dict=None, **kwargs):
    return _fill(uri, var_dict, kwargs, False)


def partial(uri, var_dict=None, **kwargs):
    return URITemplate(uri).partial(var_dict, **kwargs)
