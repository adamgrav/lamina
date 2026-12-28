# Lamina API

This copy describes the development branch. Changes after v0.1.0 are
identified below.

All three functions take a Blood `str`. The caller supplies valid UTF-8.
The result owns its strings and has no lifetime dependency on the input.

## Calls

| Signature | Behavior |
| --- | --- |
| `lamina.read(html: str) -> Option<Page>` | Equivalent to `lamina.select(html, lamina.Selectors {})` |
| `lamina.select(html: str, fields: Selectors) -> Option<Page>` | Return the selected page or `.None` on a document limit |
| `lamina.decode(raw: str) -> str` | Decode character references without parsing markup or trimming whitespace |

The compiler can display these definitions with
`blood show --docs lamina.read lamina.select lamina.decode lamina.Page lamina.Item lamina.Source lamina.Selectors`.

## Page fields

| Field | Type and default | When it changes |
| --- | --- | --- |
| `matched` | `bool`, false | A nonempty `content_id` matched a visible element, including an empty one |
| `items` | `Vec<lamina.Item>`, empty | Each nonblank text run or nonblank anchor destination appends one item |
| `password` | `bool`, false | A retained input has `type=password` or matches `password_name` |
| `code` | `bool`, false | A retained input matches `code_name` |
| `image` | `str`, empty | First nonempty `img src`, replaced by a preferred match if present |

Each `Item` has a `source` of type `lamina.Source` and a string `value`.
`.Text` comes from text and `.Href` from an opening `a` tag. Lamina decodes
the value, applies Blood’s ASCII whitespace trim and drops empty results.
It preserves interior spacing, duplicate links and relative paths. For
`A <a href='/b'>new <b>book</b></a>!`, the items in order are
`.Text "A"`, `.Href "/b"`, `.Text "new"`, `.Text "book"` and `.Text "!"`.
No separators are inserted. Adjacent runs can lose whitespace at the edges.
A destination can be followed by zero, one or several runs from the anchor.
The closing tag leaves no item. For example, an image link followed by a
timestamp has a destination and then the timestamp. The timestamp is outside
the anchor. If a template gives each anchor a distinct id, select the anchor
itself and check `matched` and the leading `.Href` first.

The reader decodes attributes before matching. The first occurrence of
an attribute wins even when empty. Image sources, ids and input names keep
their whitespace. An input may set both flags. Lamina never returns input
values through these flags.

## Selectors

The string fields of `lamina.Selectors` default to `""`, which disables
that match. Comparisons fold ASCII letters only. For example,
`ÉtÉ` matches `ÉTÉ` but `été` does not. Names of tags and attributes follow
the same folding rule.

| Setting | Match |
| --- | --- |
| `content_id` | Exact element id. Select the first visible match and include its own fields |
| `skip_id` | Exact element id. Exclude the element and its descendants, even when it also matches `content_id` |
| `password_name` | Exact input name in addition to the password type check |
| `code_name` | Exact input name |
| `preferred_image` | Substring anywhere in a decoded `img src` |
| `last_preferred` | Boolean, false by default. Choose the last preferred source when true, the first otherwise |

For example, on a page with a logo and two matching thumbnails, set
`preferred_image: "/thumb/"` to choose the first thumbnail. Add
`last_preferred: true` to choose the second. Both settings fall back to
the first nonempty source if no thumbnail matches.

“Visible” here means outside skipped subtrees, `nav`, `noscript`, `script` and
`style`. CSS, the `hidden` attribute and rendered visibility play no role.
A visible match discards all previously collected fields, including image
preference and input flags. Selection ends as soon as the target or one of
its ancestors closes, including the implied closes below. If still open,
it ends at the end of input. A selected void element contributes
only its own fields. If no visible element matches, Lamina returns all
retained fields from the page. To require that subtree, check
`page.matched` before using its fields. It stays false for a missing id,
an empty `content_id` or `lamina.read`.

## Omitted end tags

For `<p id=post>one<p>two`, selecting `post` returns just `one`. For
`<ul><li id=post>A<ul><li>B<li>C</ul>D<li>E</ul>`, the same selection
returns `A`, `B`, `C` and `D`. The inner list stays inside the first item.
If you skip the first item instead, only `E` remains. A new sibling can
neither add a link nor set a flag on a completed selection.

For paragraphs and lists, Lamina implements a small subset of the HTML
[in-body rules](https://html.spec.whatwg.org/multipage/parsing.html#parsing-main-inbody).

- A new `p` or block start such as `div`, `h2`, `hr` or `ul` closes the
  paragraph in button scope. A button can contain its own paragraph.
  Lamina always treats `table` and `form` as paragraph boundaries. It
  has no quirks mode or browser form pointer.
- A new `li` closes the preceding item through unclosed formatting,
  `address`, `div`, `p` and `dialog`. In the HTML [special element
  list](https://html.spec.whatwg.org/multipage/parsing.html#special),
  `dialog` is absent even though it closes a paragraph. The item search
  stops at containers such as `ul`, `ol`, `menu` and `section`.
  An explicit `</li>` uses list item
  scope instead. A nested `ul` or `ol` shields the outer item from that
  end tag. A `menu` does not.
- **After v0.1.0**, a new `dt` or `dd` ends a preceding term or description
  in the same list. For `<dl><dt>Depth<dd id=d>15 m<dt>Time<dd>06:30</dl>`,
  selecting `d` returns just `15 m`. A nested `dl` shields the outer entry
  from new terms. Explicit `</dt>` and `</dd>` close a matching element
  in ordinary element scope. See the [description-list tests](packages/lamina/src/term_tests.blood)
  and the [HTML rules for terms](https://html.spec.whatwg.org/multipage/grouping-content.html#the-dt-element).
- **After v0.1.0**, selecting `x` in
  `<table><tr><th id=x>Port<td>17<tr><td>Bay</table>` returns only
  `Port`. A new cell ends the last cell, a new row also ends the
  previous row, and a new row group ends the preceding group. A row
  or a row group can also end a caption or column group. An inner table
  has its own boundaries. See the [examples](packages/lamina/src/table_tests.blood)
  and the [HTML table model](https://html.spec.whatwg.org/multipage/tables.html).
  The reader does not insert missing elements or move stray text out
  of tables.

These rules apply before reading the new element’s attributes or checking
its depth. They end the selected or skipped descendants that are popped.
An enclosing selection or exclusion remains active. Suppressed `noscript`
contents cannot close a term, list item or paragraph outside them.

Other optional ends, formatting reconstruction and browser tree
construction remain outside this reader. The
[boundary tests](packages/lamina/src/omitted_tests.blood) include mixed
case, empty siblings, stray end tags and examples at the nesting limit.

## Character references

Lamina accepts the 2,125 complete, case-sensitive names in its
[generated table](packages/lamina/NOTICE.md). A name can produce one or two
Unicode scalars. Decimal `&#65;` and hexadecimal `&#x41;` or `&#X41;` produce
`A`. Numeric zero, surrogate values and numbers above U+10FFFF become U+FFFD.
Numeric references in U+0080–U+009F use the HTML legacy replacements,
including the five unchanged gaps.

Decoding happens once. For example, `&amp;lt;` becomes `&lt;`. Unknown
names, malformed references and missing semicolons stay literal. This also
applies inside retained text and attribute values. Decoded angle brackets
never re-enter the tokenizer. The standalone `decode` call accepts the
empty string and has no document size or nesting limit.

## Bounds and recovery

- The document must contain 1 through 4,194,304 UTF-8 bytes. Total size
  is checked up front, even if a selected subtree ends early.
- Up to 128 open non-void elements are allowed at once. This includes
  skipped subtrees, raw blocks, `title` and `textarea`. Nodes after a
  completed selection are never scanned. The reader can buffer earlier
  fields until it finds a match. Memory also depends on the number and
  size of returned strings.
- Whitespace-only input and comments can yield `.Some` with an empty
  page. Malformed markup can produce partial results without diagnostics.
  Outside the paragraph and list-item rules above, an explicit close pops
  through the nearest matching open tag. Unmatched closes are ignored.
- `area base br col embed hr img input link meta param source track wbr`
  are void. A slash on another opening tag does not close it. A slash
  in an unquoted attribute, including the last slash in `src=/path/>`,
  stays part of the value. Only a quote at the start of an attribute
  value protects `>`.
- `script` and `style` consume raw content up to their matching close.
  `title` and `textarea` each preserve nested markup as a single text run.
  A missing raw or text close consumes the remaining input. Script escape
  states, foreign content and other browser tokenizer modes are outside
  this reader’s scope.
- Comments close at `-->` or `--!>`. The abrupt endings `<!-->` and
  `<!--->` also resume the reader. A missing terminator consumes the rest.
  Literal comparisons such as `2 < 5` stay in one text run.

For a concrete example of each boundary, see the
[selection](packages/lamina/src/scope_tests.blood),
[malformed input](packages/lamina/src/malformed_tests.blood) and
[UTF-8 prefix](packages/lamina/src/fuzz_tests.blood) tests.
