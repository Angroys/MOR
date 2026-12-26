import random

import xmltodict
import mor_ffi

port = mor_ffi.load("xmltodict")

LIBRARY = {
    "topic": "formats",
    "purpose": "XML as Python dictionaries",
    "license": "MIT",
    "url": "https://github.com/martinblech/xmltodict",
    "covers": "`parse` for text and UTF-8 bytes, with `xml_attribs`, `attr_prefix`, `cdata_key` and `strip_whitespace`",
    "limits": "No `unparse`, no streaming, no namespaces, no `force_list`, `force_cdata`, comments or `postprocessor`. A DOCTYPE, "
              "names with letters outside ASCII, other encodings and more than 400 levels are refused. Errors do not say where "
              "the problem is. The original already reads the XML in C (Expat).",
    "compiled": True,
}


def element(rng, depth):
    name = rng.choice(["a", "b", "item", "x:y", "_n-1.2", "k%d" % rng.randrange(30)])
    space = rng.choice(["", "", " ", "\n"])
    attributes = "".join(f"{rng.choice([' ', '  ', chr(10)])}{k}={space}{rng.choice([chr(34) + 'v' + chr(34), chr(39) + '1 &amp; 2' + chr(39), chr(34) * 2, chr(34) + 'a' + chr(10) + 'é' + chr(34)])}"
                         for k in rng.sample(["id", "xmlns", "x:z", "class"], rng.choice([0, 0, 1, 2])))
    if rng.random() < 0.15:
        return f"<{name}{attributes}{space}/>"
    body = ""
    for _ in range(rng.choice([0, 1, 1, 2, 4, 20]) if depth else 0):
        body += rng.choice(["", "", "\n  ", "text", "\u3000é "]) + element(rng, depth - 1)
    body += rng.choice(["", "", " ", "word", "  a  b ", "1 &lt; 2", "&#233;&#x1F600;", "<![CDATA[<b>&]]>", "a<!-- c -->b", "\r\nq\r",
                        "漢字", "<?pi x?>", "\xa0z\u2003", "\"\\/\t\x7f\x85"])
    return f"<{name}{attributes}>{body}</{name}{space}>"


def cases():
    rng = random.Random(1)
    documents = [rng.choice(["", "", '<?xml version="1.0"?>', "<?xml version='1.0' encoding='UTF-8' standalone=\"yes\" ?>\n", "\n", "<!-- x -->"])
                 + element(rng, rng.randrange(4)) + rng.choice(["", "", "\n", "<!-- end -->\n"]) for _ in range(400)]
    for d in documents:
        k = {} if rng.random() < 0.6 else {"xml_attribs": rng.random() < 0.5, "strip_whitespace": rng.random() < 0.5,
                                           "attr_prefix": rng.choice(["@", "", "-"]), "cdata_key": rng.choice(["#text", "a"])}
        source = d.encode() if rng.random() < 0.3 else d
        yield f"{source!r} {k}", lambda: list_of(xmltodict.parse(source, **k)), lambda: list_of(port.parse(source, **k))
        # one character changed or removed
        i = rng.randrange(len(d))
        broken = d[:i] + rng.choice(["", "<", ">", "&", "\"", " ", "x", "/", "]]>", "\x01", ";", "-", "!", "?", "="]) + d[i + 1:]
        yield f"broken {broken!r}", lambda: list_of(xmltodict.parse(broken)), lambda: list_of(port.parse(broken))
    for bad in ["", " ", "x", "<a>", "</a>", "<a></b>", "<a/><b/>", "<a/>x", "<a b/>", "<a b=c/>", "<a b='1'c='2'/>", "<a b='<'/>",
                "<a b='1' b='2'/>", "<a>&x;</a>", "<a>&#0;</a>", "<a>&#xD800;</a>", "<a>&#x110000;</a>", "<a>&#;</a>", "<a>&</a>",
                "<a>]]></a>", "<a><!-- -- --></a>", "<a><!----></a>", "<a><!--- --></a>", "<a><!-- --->", "<a><?xml x?></a>",
                "<a><?p?></a>", "<a><??></a>", "< a/>", "<a / >", "<1a/>", "<a>\ufffe</a>", "<a>\uffff</a>", "<a>\ud800</a>",
                "<!DOCTYPE a><a/>", "<é/>", "<a><![CDATA[x]]</a>", "<a><![CDATA[]]]]></a>", " <?xml version='1.0'?><a/>",
                "<a>&#x26;lt;</a>", "<a>&#13;&#10;&#9;x</a>", "<a b='&#10;&#13; \t\n'/>", "<![CDATA[x]]><a/>", "<a>&am p;</a>",
                "<a>&amp</a>;", "<a\n>x</a\n>", "<a>&#X41;</a>", "<a><b>&lt</b>;</a>"]:
        yield f"{bad!r}", lambda: list_of(xmltodict.parse(bad)), lambda: list_of(port.parse(bad))


def list_of(x):
    """Keeps the order of the keys in the comparison."""
    if isinstance(x, dict):
        return ["dict", [[k, list_of(v)] for k, v in x.items()]]
    return ["list", [list_of(v) for v in x]] if isinstance(x, list) else x


def benches():
    rows = "".join(f'<book id="{i}" lang="en"><title>Title {i} &amp; more</title><author>Name {i % 7}</author>'
                   f'<price currency="EUR">{i}.50</price><tag>a</tag><tag>b</tag></book>\n' for i in range(500))
    catalog = f'<?xml version="1.0"?>\n<catalog>\n{rows}</catalog>'
    text = "<a>" + "".join(f"<p>{'word ' * 400}</p>" for _ in range(50)) + "</a>"
    yield "A catalogue with 500 books", lambda: xmltodict.parse(catalog), lambda: port.parse(catalog)
    yield "Long texts, 100 KB", lambda: xmltodict.parse(text), lambda: port.parse(text)
    yield "One small element", lambda: xmltodict.parse("<a x='1'>b</a>"), lambda: port.parse("<a x='1'>b</a>")
