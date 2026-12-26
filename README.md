# Lamina

A small HTML field reader for [Blood](https://blood-lang.org/). Give it UTF-8 text and get back an ordered list of text fragments and link destinations, along with a few form and image fields. It reads a page in one pass without building a document tree. The library uses only the Blood standard library.

This is a private experiment. The immediate use case is reading a handful of fields from a page that a client already has in memory.

## Read a page

Add `Dep { name: "lamina" }` to a package in this workspace. The following example is a [compiled test](packages/lamina/src/examples_tests.blood).

```blood
test "read an article with a link" {
    let source = "<nav>Home</nav><main id=article>Read <a href='/a?x=1&amp;y=2'>more</a></main>"
    let page = lamina.select(source, lamina.Selectors { content_id: "article" }) ?? lamina.Page {}
    assert page.items.len() == 3
    assert page.items[0].source == .Text && page.items[0].value == "Read"
    assert page.items[1].source == .Href && page.items[1].value == "/a?x=1&y=2"
    assert page.items[2].source == .Text && page.items[2].value == "more"
}
```

- `lamina.read(html)` scans the page. It skips navigation, scripts, style blocks and `noscript`. Text inside `title` and `textarea` stays text. Each fragment is trimmed. An anchor with a destination produces a `.Href` before its label.
- `lamina.select(html, selectors)` can limit the result to the first visible `content_id`. If no match exists, it returns the whole visible page. `skip_id` skips a subtree. Supplying `password_name` or `code_name` enables name matching on inputs. A password type always sets `page.password`. `page.image` holds the first nonempty image source, with priority for the first source containing `preferred_image`. Selector values use ASCII case-insensitive matching. Empty settings turn off those matches.
- `lamina.decode(text)` decodes complete character references once. The checked-in table covers the [2,125 semicolon-terminated HTML names](https://html.spec.whatwg.org/multipage/named-characters.html), including 93 two-scalar results. Decimal and hexadecimal references use the [HTML numeric reference rules](https://html.spec.whatwg.org/multipage/parsing.html#numeric-character-reference-end-state). Unknown or incomplete references remain literal.

The reader returns `.None` on empty input, input above 4 MiB or a nesting limit above 128 open elements. Memory depends on the number and length of fields returned. A selected subtree can finish before the end of the document.

## Where to use it

Use it when the required fields and the expected markup are well understood. The parser does limited error recovery. Browser tree construction, implicit closing rules, script execution, CSS visibility, encodings other than UTF-8, XML namespaces, queries and URL resolution are outside its scope. Treat values as untrusted text. A caller must decide whether to accept a URL, resolve it or request it. This library never fetches resources and cannot sanitize HTML for rendering.

## Reproduce the checks

The Nix shell pins Blood 0.0.23 on Apple silicon macOS and x86-64 Linux. macOS needs Xcode or the command line developer tools. Only the comparison executable uses libxml2.

```sh
nix develop
export BLOOD_NO_VERDICT_CACHE=1
python3 -B entities.py --check
blood test packages/lamina
blood test packages/lamina --asan
blood test packages/lamina --ubsan
blood check
blood lint packages/lamina
blood lint packages/bench
mkdir -p .work
blood build bench.main --release -o .work/bench
python3 -Bu benchmark.py .work/bench --variants 4096 --literal 2048 --rounds 12 --memory
```

[The generator](entities.py) uses the [Python standard library’s HTML data](https://docs.python.org/3/library/html.entities.html). Regenerate with `python3 entities.py` and review any table changes. Applications using the library do not need Python.

## Measurements

The [comparison executable](packages/bench/src/main.blood) reads the same bytes with both implementations. The reference builds a recovered HTML document with `htmlReadMemory` and walks it with `xmlReaderWalker`. Both implementations construct the same owned output. The [driver](benchmark.py) checks all fields in document order before timing. Twelve release rounds alternate which algorithm runs first. Timings exclude process startup, file I/O and the correctness check. Each ratio divides the reference median by the Lamina median for one synthetic document.

| System | Timed inputs | Median ratio | Range |
| --- | ---: | ---: | ---: |
| Apple silicon, system libxml2 2.9.13 | 24 | 7.38× | 5.25–14.37× |
| Linux x86-64, libxml2 2.15.4 | 24 | 4.15× | 2.86–6.68× |

The four largest inputs on each host are shown below. The time columns give milliseconds per document. Memory is the median peak resident size of four fresh processes per implementation, including the executable and input. Both paths use the same binary.

| Host and input | Bytes | Lamina ms | Reference ms | Lamina MiB | Reference MiB |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mac, prose | 920,886 | 3.40 | 18.08 | 5.68 | 17.80 |
| Mac, links | 990,325 | 3.77 | 23.90 | 5.02 | 19.59 |
| Mac, forms | 1,679,886 | 5.53 | 38.77 | 3.91 | 32.73 |
| Mac, skipped markup | 2,783,496 | 6.50 | 65.77 | 4.92 | 50.70 |
| Linux, prose | 920,886 | 3.37 | 9.64 | 5.39 | 18.21 |
| Linux, links | 990,325 | 3.59 | 11.89 | 4.91 | 20.48 |
| Linux, forms | 1,679,886 | 5.19 | 21.27 | 4.91 | 34.48 |
| Linux, skipped markup | 2,783,496 | 6.50 | 31.90 | 5.91 | 50.98 |

The speedup is specific to these field reads versus building and walking a tree. The reference also pays for FFI calls during traversal. A streaming libxml2 reader or a different workload could change the result. No comparison here measures network latency, whole-app performance or a general XML parser.

### Agreement and differences

Each host matched all 4,096 generated layouts and 24 timed documents. A separate set includes literal comparisons such as `2 < 5`. The two readers differed on 379 of 2,048 examples on macOS and zero on Linux. Lamina preserves the literal less-than sign under the [HTML tag-open rule](https://html.spec.whatwg.org/multipage/parsing.html#tag-open-state). The Mac reference also gave older code points for `&lang;` and `&rang;`. The 251 other shared names checked agreed. The separate Python comparison verified every complete name and 64 legacy numeric cases.

Before replacing a shipping parser, compare representative consented, redacted inputs and more malformed markup. Keep these cases separate from the timing set and document intentional differences. Check the provenance of the generated table and make a licensing decision before public distribution.
