"""Deterministic malformed-markup corpus for offline parser comparisons.

Each item is a (family_name, html) pair. Inputs are small synthetic UTF-8
strings chosen to expose recovery differences between Lamina and libxml2,
not to prescribe one tree-repair outcome. Only data is produced here; no
I/O, network access or third-party modules are used.
"""

MAX_CASES = 1000


def _slices(templates):
    # Truncating representative pages exposes tag, attribute, quote, comment,
    # entity, raw-text and selector paths that stop mid-construct.
    for template in templates:
        for end in range(1, len(template) + 1):
            yield template[:end]


def _families():
    # Tag-open boundaries: literal less-than signs, control/Unicode spacing
    # and partial openers that browsers, libxml2 and one-pass scanners split.
    yield "tag-open", (
        "<", "< ", "<\t", "<\n", "<<", "<>", "< >", "</>", "</ >", "< /div>",
        "<1a>", "<3", "a < b", "2 < 5", "x<y>z", "<p>2 < 5</p>", "<a<b>",
        "<div<", "<!>", "<?>", "< p>", "<\u00a0div>", "<p class=x", "<p/",
        "<p//>", "<=>", "<a <b>", "</<div>", "<\rdiv>", "<\fdiv>", "<\vdiv>",
        "<\u2003div>", "<\ufeffdiv>", "<p>1 < 2 > 0</p>", "<p><<b>x</p>",
        "<a href=/x <b>y</a>", "<div<!---->>x</div>", "<!--<", "<?<",
    )

    # Unclosed start tags and unterminated attribute quotes at EOF or before
    # another construct, covering tag names, attributes and whitespace runs.
    opens = (
        "<div", "<div ", "<div id", "<div id=", '<div id="', "<div id='",
        "<a href=", '<a href="', "<a href='", "<img src=",
        "<input type=password", "<p><b>", "<script", "<style",
    )
    for opener in opens:
        for suffix in ("", ">", "x", "/>", '">', " x", "\n"):
            yield "unclosed-tag", (opener + suffix,)

    # Stray, mismatched and malformed end tags, including void elements and
    # attributes illegally attached to closing tags.
    yield "stray-end-tag", (
        "</>", "</ >", "</1>", "</-x>", "</ div>", "</div attr>", "</div/>",
        "</div//>", "</div attr=1>", "</script", "</script foo>",
        "</STYLE/>", "</p></p>", "<div>a</div></span>", "text</div>more",
        "<!--x--></>", "</\u00e9>", "</\u00a0div>", "</\tdiv>", "</\n>",
        "</", "</ ", "</a", "</img", "</br/ >", "</input x>", "</table x>",
    )
    for name in ("div", "p", "a", "br", "img", "script", "style", "table"):
        for suffix in ("", " attr", "/", ">"):
            yield "stray-end-tag", (f"</{name}{suffix}",)

    # Misnested and implicitly closed elements where tree builders rewrite
    # ancestry and one-pass readers merely see token order.
    yield "misnested-tags", (
        "<b><i>x</b></i>", "<p><div>x</div></p>", "<p>a<p>b",
        "<a href=/a><a href=/b>x</a></a>", "<ul><li>a<li>b</ul>",
        "<ol><li>one<ul><li>two</ol>", "<table><tr><td>a<td>b</table>",
        "<table><tr><td>x</td></tr></table>",
        "<table>text<tr><td>x</table>",
        "<table><p>x</p><tr><td>y</table>",
        "<select><option>a<option>b</select>",
        "<dl><dt>a<dd>b</dl>", "<form>a<form>b</form>",
        "<button>a<button>b</button>", "<h1>a<h2>b</h2>",
        "<div><span>a</div>b</span>", "<b>a<i>b</b>c</i>",
        "<i><b><u>x</i></b></u>", "<em><strong>x</em></strong>",
        "<nobr>a<nobr>b", "<section><p>a</section>",
        "<article><div><p>x</article>", "<span><b>x</span></b>",
        "<p><span>x<div>y</span></div></p>", "<a href=/x><b>y</a></b>",
        "<ul><p>x<li>y</ul>", "<table><a href=/x>y</a></table>",
        "<select><div><option>x</select>",
        "<ruby><rt>a<rp>b</ruby>", "<frameset><frame></frameset>",
        "<p><p><p>x", "<b><b><b>x", "<div><div><span>x</div>",
        "<a><table><tr><td>x</a></table>", "<form><input><form><input>",
        "<option>a<optgroup label=x><option>b",
        "<colgroup><col><colgroup><col>", "<thead><tr><th>a<tbody><tr><td>b",
        "<caption>a<caption>b", "<marquee><p>x</marquee>",
        "<map><area><area></map>", "<object><param><embed></object>",
    )

    # Attribute syntax: missing separators, empty/unquoted values, duplicate
    # names, slashes, stray quotes and control characters inside names/values.
    yield "attribute-syntax", (
        "<div a>", "<div a=>", "<div a= >", "<div a = b>", '<div a = "b">',
        '<div a="1"b="2">', "<div a=1 b=2>", "<div a=1/ b=2>", "<div a=1/>",
        "<div /a=1>", "<div a/b=1>", "<div a==1>", "<div =1>", '<div ""=1>',
        '<div a="1" a="2">', "<div id=content id=nav>",
        "<input type=password type=text>", "<a href=/a href=/b>x</a>",
        "<div a='x'b='y'>", "<div a=x/>", "<div a=x//>", "<div a\n=1>",
        "<div a=\f1>", "<div a=\v1>", "<div a=\x001>", '<div a="x\ny">',
        "<div a='x>", "<div a=\"x'y\">", "<div a='x\"y'>", "<div a=\\x>",
        "<a href=>x</a>", "<a href= >x</a>", "<a href=/>x</a>", "<img src=>",
        "<img src= />", '<a href="?a=1&amp;b=2">x</a>',
        '<a href="javascript:x">x</a>', "<input name=Pass1/>",
        "<input type=password/>", "<div id=content/>", "<div title=caf\u00e9>",
        "<div data-x=\u65e5\u672c\u8a9e>", '<div a="\u2028">',
        "<div a\x00=1>", "<div a=1\x00b=2>", '<div a=1"" b=2>', "<div a'=1>",
        '<div a"=1>', "<div a<=1>", "<div a>=1>", "<div a=1 b>",
        "<div a=1 =2>", "<div a=1 / >", "<div a=1/ >x",
        "<a href='/x'>y</a>", "<img src=/x/>", "<input checked disabled>",
        "<div a=1\tb=2\nc=3>", "<div a = '1' b = \"2\">", "<div a=\"1\" / b=2>",
        '<div a="x" /b="y">', "<div a=\r\n1>", "<div a=\u00a01>",
        "<div a=1 b==2>", "<div a=1 \"b\"=2>", "<div a=1 ''=2>",
    )

    # Comments, bogus comments, doctypes, CDATA and processing instructions
    # with EOF truncation, odd dashes and embedded markup.
    yield "comment-declaration", (
        "<!-->", "<!--->", "<!---->", "<!----->", "<!-- unclosed",
        "<!-- unclosed --", "<!-- unclosed -", "<!-- a -- b -->",
        "<!-- -- -->", "<!--x--!>", "<!--x--->", "<!--<!-- nested -->",
        "<!-- <p>hidden</p> -->visible", "<!--<script>x</script>-->",
        "<!-x>", "<!->", "<!--", "<!--\x00-->", "<!--\r\n-->",
        "<!-- caf\u00e9 -->", "<!-- \U0001f4a1 -->", "text<!--cut",
        "<!--x-->text<!--y", "<! bogus >", "<!bogus>", "<![CDATA[x]]>",
        "<![CDATA[unclosed", "<![CDATA[<p>x</p>]]>",
        '<?xml version="1.0"?>', "<?xml", "<?php echo 1 ?>", "<? bogus >",
        "<!DOCTYPE html>", "<!DOCTYPE html", "<!doctype>",
        '<!DOCTYPE html PUBLIC "x">', '<!DOCTYPE html [ <!ENTITY x "y"> ]>',
        "<!DOCTYPE html [", '<!ENTITY x "y">', "</enabled>", "<?", "<!", "<!x",
        "<![", "<![CDATA[", "<!-- --!>", "<!--\t-->\x00", "<!--x--!---->",
        "<!DOCTYPE>", "<!DOCTYPE html SYSTEM 'x'>", "<![CDATA[a]]b>",
        "<?xml-stylesheet href='x'?>", "<!foo bar>",
    )

    # Named and numeric character references: missing semicolons, unknown
    # names, legacy controls, surrogates, overflow and mixed attr/raw contexts.
    yield "character-reference", (
        "&", "&;", "&&", "&amp", "&amp;", "&ampx", "&ampx;", "&notit;",
        "&not;it", "&unknown;", "&AMP;", "&amp;amp;", "&lang;", "&rang;",
        "&#", "&#;", "&#x", "&#x;", "&#X;", "&#+65;", "&#-65;", "&# 65;",
        "&#x 41;", "&#x1F31E;", "&#128512;", "&#x1f31e", "&copy", "&copy;text",
        "&copy text", "&#38;lt;", "&#38;amp;", "&lt;script&gt;", "&lt;p&gt;",
        "&NewLine;", "&Tab;", "&nbsp;", "&nbsp", "&ZeroWidthSpace;",
        "&CounterClockwiseContourIntegral;", "&NotEqualTilde;", "&notin;",
        "&notit", "&#00065;", "&#x000041;", "&#x00;", "&#000;",
        '<a href="?a=1&amp;b=2">x</a>', '<a href="?a=1&b=2">x</a>',
        '<a href="&amp">x</a>', '<div title="&#x22;">x</div>',
        "<script>&lt;/script&gt;</script>", "&#38;#38;", "&#x26;",
    )
    numbers = (
        0, 1, 9, 10, 11, 13, 31, 32, 127, 128, 129, 159, 160, 0xD800,
        0xDFFF, 0xFFFE, 0xFFFF, 0x10000, 0x10FFFF, 0x110000, 0xFFFFFFFF,
        0xFFFFFFFFFF,
    )
    for number in numbers:
        yield "character-reference", (f"&#{number};", f"&#x{number:X};", f"&#{number}")

    # Raw-text and escapable raw-text elements with missing or mismatched end
    # tags, embedded markup, scripts/styles/noscript and case variations.
    yield "raw-text", (
        "<script>x</script>", "<script>unclosed",
        "<script>if (a < b) {}</script>", "<script>x</script",
        "<script>x</script ", "<script>x</scriptx>y", "<script/>x</script>",
        "<script src=x>x", "<SCRIPT>x</script>", "<ScRiPt>x</sCrIpT>",
        "<script>a<!--b-->c</script>", "<script><!--</script>-->",
        "<script><script></script>", "<style>a{color:red}</style>",
        "<style>a < b {}</style", "<style>x</stylex>", "<style/>x</style>",
        "<STYLE>x</style>", "<noscript><p>no</p></noscript>",
        "<noscript><p>no", "<noscript>x</noscriptx>",
        "<noscript/>x</noscript>", "<title>a < b</title>", "<title>unclosed",
        "<title>a</titlex>", "<textarea><b>x</b></textarea>",
        "<textarea>unclosed", "<textarea>a</textarea x>", "<xmp><b>x</b></xmp>",
        "<iframe><p>x</p></iframe>", "<iframe>unclosed", "<plaintext>a<b>c",
        "<plaintext><p>x</p></plaintext>", "<noembed><b>x</b></noembed>",
        "<noframes><p>x</p></noframes>", "<listing><b>x</b></listing>",
        "<script>\x00</script>", "<style>\x00</style>",
        "<script>\u65e5\u672c\U0001f4a1</script>",
        "<script>a</script><p>after</p>",
        "<style>x</style><a href=/a>link</a>",
        "<noscript><a href=/n>x</a></noscript>", "<script><a href=/x>",
        "</script>after", "</style>after", "<script><style>x</style></script>",
        "<style><script>x</script></style>", "<script>a</script><!--x-->",
        "<script>a</script><script>b</script>", "<script>x</script\n>",
        "<script>x</script/>", "<style>x</style\n>", "<noscript>x</noscript\n>",
        "<title>x</title/>", "<textarea>x</textarea/>", "<script>\"'`</script>",
        "<style>\"'`</style>", "<script>a\r\nb</script>",
        "<script\x00>x</script>", "<style\x00>x</style>",
        "<script attr='>'>x</script>", "<style attr='>'>x</style>",
    )

    # NUL, controls, BOM, CR/LF variants and Unicode whitespace or invisible
    # characters that affect token boundaries and terminated values.
    yield "null-control", (
        "\x00", "a\x00b", "<p>a\x00b</p>", "<div\x00>", "<div a\x00=b>",
        "<div a=\x00>", "</div\x00>", "<!--\x00-->", "\ufeff<p>bom</p>",
        "\ufeff", "<p>\ufeffx</p>", "a\r\nb", "<p>a\rb</p>", "<p>a\r\nb</p>",
        "<div\r\nid=content>", "a\tb", "a\fb", "a\vb", "<div\fclass=x>",
        "<p>\u00a0x\u00a0</p>", "<div\u00a0id=content>", "a\u2028b", "a\u2029b",
        "\x01\x02\x03", "<p>\x01x\x02</p>", "\x7f", "\u0080", "\ufffd",
        "\uffff", "\U0001f4a1", "\u200btext", "\u200d", "\u202eabc",
        '<p title="\x01">x</p>', '<div a="\ufeff">x</div>', "<p>\x00</p>\n",
        "<a href=\x00>/x</a>", "<img src=\x00>", "<input\fname=Pass1>",
        "<div\v id=content>x</div>", "&#\x00;", "&\x00amp;",
    )

    # Non-ASCII tag/attribute names, values and selector-bearing ids/names,
    # exposing encoding or case-folding differences on UTF-8 markup.
    yield "unicode-markup", (
        "<\u00e9>x</\u00e9>", "<div \u00e9=1>x</div>", "<p>caf\u00e9</p>",
        "<p>\u00abx\u00bb</p>", "<p>\U0001f4a1</p>", "<div>caf\u00e9",
        "<div id=co\u00adntent>x</div>", "<div id=Content>x</div>",
        "<div ID='CONTENT'>x</div>", "<div id=content\u00a0>x</div>",
        "<div id=content/x>x</div>", "<div id=content>\u00e9</div>",
        "<div title=Gr\u00fc\u00dfe>x</div>",
        "<a href=/caf\u00e9?q=\u65e5\u672c\u8a9e>link</a>",
        "<a href=/x>\u65e5\u672c\u8a9e</a>", "<img src=/\U0001f4a1.png>",
        "<input name=passwords>", "<input name=Pass1>",
        "<input type=PASSWORD>", "<input type='password'>",
        "<input type=passwordx>", '<div id="content">x<div id="content">y',
        "<div id=nav><div id=content>x</div></div>",
        "<nav><div id=content>x</div></nav>",
        "<div ID=NAV>x</div><div ID=Content>y</div>",
        "<div id=content", "<nav><a href=/x>x</a>", "<div id=nav",
        '<div id="nav"><b>unclosed', "<div id=content><b>truncated",
        "<img src=first><img src=CaptchaSecurityImages>",
        "<img src=CaptchaSecurityImages><img src=second>", '<img src="/">',
        "<img src= >", "<img src>",
        "<input type=password><input name=security_code>",
        "<input name=security_code value='x'", "<input type=password <",
        "<div id=content><input type=password",
        "<div id=content><noscript>x</noscript>y</div>",
        "<div id=content><a href=' /x?a=1&amp;b=2 '>t</a></div>",
        "<DIV ID=content><IMG SRC=logo.png><IMG SRC=CaptchaSecurityImages>",
        "<div id=content><img src=''>",
    )

    # Bounded deep nesting, unclosed stacks, self-closing non-void tags and
    # mixed open/close counts around Lamina's documented depth limit.
    for depth in (1, 2, 3, 8, 16, 64, 127, 128, 129):
        yield "nesting-depth", (
            "<div>" * depth + "x",
            "<div>" * depth + "x" + "</div>" * (depth - 1),
            "<div>" * depth + "x" + "</div>" * depth,
            "<p>" * depth + "x" + "</p>" * (depth - 1),
            "<b><i>" * depth + "x",
            "<div><span>" * depth + "x</div>",
        )

    # Selector-specific malformed forms for content, nav, password, code and
    # image priority, where differences are directly observable fields.
    yield "selector-fields", (
        "<div id=nav><div id=content>x</div></div>",
        "<div id=content><div id=nav>x</div>y</div>",
        "<div id=content><div id=nav>x",
        "<div id=nav><div id=content>x",
        "<nav><div id=content>x",
        "<div id=content>",
        "<div id=content",
        "<div id=contentid=content>x",
        "<div id=content class=x>x</div>",
        "<div class=x id=content>x</div>",
        "<div id='content' id='nav'>x</div>",
        "<div id='nav' id='content'>x</div>",
        "<div id=content><a href=/a>a</a><a href=/b>b</a></div>",
        "<div id=content><a href=''>a</a><a>b</a></div>",
        "<div id=content><a href=' /a '>a</a></div>",
        "<div id=content><a href=/a>x",
        "<div id=content><img src=one><img src=two></div>",
        "<div id=content><img src=CaptchaSecurityImages><img src=two></div>",
        "<div id=content><img src=one><img src=CaptchaSecurityImages></div>",
        "<div id=content><img src=one><img src=CaptchaSecurityImages",
        "<div id=content><img src>",
        "<div id=content><input type=password><input name=Pass1></div>",
        "<div id=content><input name=security_code></div>",
        "<div id=content><input type=password name=security_code></div>",
        "<div id=content><input type=password",
        "<div id=content><input name=Pass1",
        "<div id=content><input type=password name=security_code",
        "<div id=content><input type=pass1 value=x><input type=password>",
        "<div id=content><img src=CaptchaSecurityImages/><input type=password/>",
        "<div id=content><!-- <a href=/hidden>x</a> -->visible</div>",
        "<div id=content><script><a href=/hidden>x</a></script>visible</div>",
        "<div id=content><style><a href=/hidden>x</a></style>visible</div>",
        "<div id=content><noscript><a href=/hidden>x</a></noscript>visible</div>",
        "<div id=content><nav><a href=/hidden>x</a></nav>visible</div>",
        "<div id=content><p>one<p>two</div>",
    )

    # Malformed table and optional-end-tag structures: foster parenting,
    # implied tbody/tr/cells, unclosed sections and misplaced form/media.
    yield "table-optional", (
        "<table><b>x</b><tr><td>y</table>", "<table>text</table>",
        "<table><div>x</div></table>", "<table><tr>text<td>x</table>",
        "<table><caption>x<tr><td>y</table>",
        "<table><colgroup><col><tr><td>x</table>",
        "<table><td>x</table>", "<table><tbody><tr><td>x</tbody></table>",
        "<table><tr><td><table><tr><td>nested</table></td></tr></table>",
        "<table><form><tr><td>x</table>",
        "<table><input type=hidden><tr><td>x</table>",
        "<table><img src=x><tr><td>y</table>", "<table></td></tr></table>",
        "<table><tr><td>a<td>b<tr><td>c</table>",
        "<table><thead><tr><th>a<tbody><tr><td>b<tfoot><tr><td>c",
        "<table><tr><th>a<td>b<th>c</table>",
        "<table><tr><td>x</tr>y</table>", "<table><p>a<table><td>b</table>",
        "<table><script>x</script><tr><td>y</table>",
        "<table><style>x</style><tr><td>y</table>",
        "<table><nobr>a<tr><td>b</table>",
        "<table><caption><p>x</caption><tr><td>y</table>",
        "<table><tr><td>x</td></tr><tr><td>y",
        "<table><tbody><tr><td>x<tbody><tr><td>y</table>",
        "<ul><li>a<li>b</ul>", "<ol><li>one<ul><li>two</ol>",
        "<dl><dt>a<dd>b<dt>c", "<select><option>a<optgroup label=x><option>b",
        "<select><option>a</select></option>", "<p>a<div>b</div>",
        "<p>a<h1>b</h1>", "<p><a href=/x>y</a>", "<p><a href=/x>y<div>z",
        "<p>a</p></p>", "<li>a</li></li>", "<option>a<option>b",
        "<optgroup><option>a<optgroup><option>b", "<head><title>x<body>y",
        "<body>a<head>b</head>c", "<html><body>x</html>y",
    )

    # Truncated prefixes across combined construct classes; duplicates already
    # emitted by earlier families are skipped while preserving first-seen order.
    yield "truncated-input", _slices((
        "<a href='/x?y=1&amp;z=2'>caf\u00e9</a>",
        '<div id="content" class=\'a b\'>x</div>',
        '<script>if (a < b) x = "&amp;";</script>',
        "<!-- comment --!><p>text</p>",
        "<input type=password name=Pass1/>",
        "<img src='/x.png' alt=\"\u00e9\">",
        "&#x1F31E; &copy; &amp",
        "<table><tr><td>a<td>b</table>",
        "<textarea><b>&lt;x</b></textarea>",
    ))


def cases():
    """Yield deterministic (family_name, html) tuples up to MAX_CASES."""
    seen = set()
    for family, values in _families():
        for html in values:
            if html in seen:
                continue
            seen.add(html)
            yield family, html
            if len(seen) == MAX_CASES:
                return


__all__ = ["MAX_CASES", "cases"]
