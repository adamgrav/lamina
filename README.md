# Lamina

Lamina reads text, links, input flags and an image source from a UTF-8 HTML
string. It walks the markup once, keeps fields in source order and returns
owned strings. The library uses only the Blood standard library and requests
no host capabilities.

**0.1.0 is a release candidate** for Blood 0.0.25. Read the
[change log](CHANGELOG.md) for the transition from the prototype.

## Try it

With Blood 0.0.25 and Clang installed, run `blood run article.main` at the
source root. Alternatively, the pinned Nix shell provides Blood on Apple
silicon macOS and x86-64 Linux. On macOS, install the Xcode command line
tools for Clang.

```sh
nix develop .#library -c blood run article.main
```

The [example](packages/article/src/main.blood) reads the article from a short
synthetic page. It prints a destination before the text of its anchor.

```text
text Read
href /a?x=1&y=2
text more
```

## Use it in another Blood workspace

1. Copy the full [packages/lamina](packages/lamina) directory into a workspace
   with `toolchain: "0.0.25"` and `packages/*` in its members. Keep its
   [MIT license](packages/lamina/LICENSE),
   [data notice](packages/lamina/NOTICE.md) and the `licenses/` directory.
2. Add `Dep { name: "lamina", caps: [] }` to your package’s `deps` list.
   See the [example manifest](packages/article/package.blood).
3. Use the `lamina` namespace in your package. This test runs as part of
   release verification.

```blood
test "read an article with a link" {
    let source = "<nav>Home</nav><main id=article>Read <a href='/a?x=1&amp;y=2'>more</a></main>"
    let page = lamina.select(source, lamina.Selectors { content_id: "article" }) ?? lamina.Page {}
    assert page.matched && page.items.len() == 3
    assert page.items[0].source == .Text && page.items[0].value == "Read"
    assert page.items[1].source == .Href && page.items[1].value == "/a?x=1&y=2"
    assert page.items[2].source == .Text && page.items[2].value == "more"
}
```

The example uses a default value so a missing page fails its first assertion.
In an application, check for `.None` if you need to distinguish a rejected
document from a page with no fields. The library itself needs neither Nix,
Python nor libxml2.

## Choose a reader

| Entry point | Result |
| --- | --- |
| `lamina.read(html)` | Fields from the whole page, excluding `nav`, `noscript`, `script` and `style` |
| `lamina.select(html, fields)` | Fields filtered by subtree, skipped id, input names and image preference |
| `lamina.decode(text)` | One pass over semicolon-terminated named and numeric character references |

**A missing content id falls back to the whole visible page.** Check
`page.matched` before using fields that must come from a specific element. The document
readers return `.None` for empty input, more than 4 MiB of UTF-8 or more
than 128 simultaneously open elements while scanning. The
[API reference](API.md) explains selection, field order, malformed input
and the limits. [Tested recipes](packages/lamina/src/recipes_tests.blood)
show how to collect links, read a form or join text for search. Each text run
is trimmed separately, so a space between runs may add whitespace before
punctuation. Original spacing cannot be recovered.

When an author leaves off `</p>` or `</li>`, the reader can still stop at
the [next sibling](API.md#omitted-paragraph-and-list-item-ends). Selecting
`post` in `<p id=post>read this<p>other links` yields only `read this`.

Use Lamina for known markup when these fields are enough. It does limited
error recovery and cannot reproduce browser layout, tree construction or
script behavior. Treat every value as untrusted. Lamina never fetches a
URL, resolves a relative path or sanitizes HTML.

## Verify the candidate

```sh
nix develop .#library
BLOOD_NO_VERDICT_CACHE=1 blood test packages/lamina
blood test packages/article
python3 -B entities.py --check
python3 -B release.py
```

The last command builds a source archive and SHA-256 file under `target/`,
runs the packaged tests and compiles a fresh consumer offline.
[Contributing](CONTRIBUTING.md) covers sanitizers, reproducibility and the
separate libxml2 comparison in the development checkout.

## License

Lamina’s original code is [MIT licensed](LICENSE) by Countermatter.
See the [data notice](packages/lamina/NOTICE.md) for the generated
character reference table and its accompanying licenses.
