# Lamina

Extract text, links and form fields from HTML in pure Blood. Choose an
element by id, skip a subtree and get the remaining fields in source order.
The reader uses only the standard library, needs no host capabilities and
returns owned strings. It never opens a URL.

```blood
test "read only the article" {
    let source = "<p id=article>Read <a href='/a?x=1&amp;y=2'>more</a><p>Outside"
    let fields = lamina.Selectors { content_id: "article" }
    let page = lamina.select(source, fields) ?? lamina.Page {}
    assert page.matched && page.items.len() == 3
    assert page.items[0].value == "Read"
    assert page.items[1].source == .Href && page.items[1].value == "/a?x=1&y=2"
    assert page.items[2].value == "more"
}
```

The second paragraph ends the selection even with the missing `</p>`.
**Check `page.matched` when you require a specific element.** A missing id
returns the visible fields of the whole page. An empty or oversized document,
or excessive nesting, returns `.None`. The test uses an empty page on
rejection so the assertion fails.

**0.1.0** · Blood 0.0.25 · [API](API.md) · [Playground](packages/playground/README.md) · [Changes](CHANGELOG.md)

## Try it

The [offline playground](packages/playground/README.md) runs the actual
reader in WebAssembly. Edit a sample, compare the extracted fields and
JSON, then use **Copy test** to take the generated Blood test back to your project.
Open `lamina-0.1.0-playground.html` if you have the built page.

With Blood 0.0.25 and Clang installed, run `blood run article.main` at the
source root. Alternatively, the pinned Nix shell provides Blood on Apple
silicon macOS and x86-64 Linux. On macOS, install the Xcode command line
tools for Clang.

```sh
nix develop .#library -c blood run article.main
```

The [example](packages/article/src/main.blood) requires an article, then
prints each link destination before its label. If the ID is missing, it
exits without printing unrelated fields.

```text
text Read
href /a?x=1&y=2
text more
```

## Install with Git

From a Blood 0.0.25 project, add the library and verify the locked build.

```sh
blood pkg add github:adamgrav/lamina@v0.1.0 --path packages/lamina
blood check --frozen
```

The [package](packages/lamina/package.blood) lives in a workspace alongside
its example. Keep the path in the command. The project’s `package.lock`
records the selected revision and content hash. Commit it with your
manifest. After the first fetch, run `blood pkg fetch --offline` to
check that the package is available locally.

## Use a local copy

1. Copy the full [packages/lamina](packages/lamina) directory into a workspace
   with `toolchain: "0.0.25"` and `packages/*` in its members. Keep its
   [MIT license](packages/lamina/LICENSE),
   [data notice](packages/lamina/NOTICE.md) and the `licenses/` directory.
2. Add `Dep { name: "lamina", caps: [] }` to your package’s `deps` list.
   See the [example manifest](packages/article/package.blood).
3. Use the `lamina` namespace in your package. See the example above.

## Choose a reader

| Entry point | Result |
| --- | --- |
| `lamina.read(html)` | Fields from the whole page, excluding `nav`, `noscript`, `script` and `style` |
| `lamina.select(html, fields)` | Fields from a chosen subtree, with options for another id to skip, input names and image preference |
| `lamina.decode(text)` | A single pass over semicolon-terminated named and numeric character references |

Use Lamina for known markup when you want a list of links, a search excerpt
or the presence of a form field. The reader reports input flags without
returning input values. [Tested recipes](packages/lamina/src/recipes_tests.blood)
show each use. Text runs are trimmed separately, so you cannot reconstruct
the original spacing.

Document readers accept up to 4 MiB of UTF-8 and 128 simultaneous open
elements. The [API reference](API.md) describes the exact limits and
[handling of omitted tags](API.md#omitted-paragraph-and-list-item-ends).
Lamina does limited error recovery. It does not construct a browser DOM,
render CSS, run scripts, resolve relative paths or sanitize HTML.
Treat the output as untrusted.

## Performance

For an 8,197-byte synthetic form, a release build on Apple silicon took
13.65 µs at the median. On x86-64 Linux it took 11.96 µs. A streaming
libxml2 collector doing the same work took 6.31× and 3.51× as long,
respectively. These are two machines and one workload. The readers can
disagree on malformed pages. The development checkout’s `BENCHMARKS.md`
reports the comparison with both streaming and document readers,
including disagreements, controls and reproducible commands.

## Verification

```sh
nix develop .#library
BLOOD_NO_VERDICT_CACHE=1 blood test packages/lamina
blood test packages/article
python3 -B entities.py --check
python3 -B check_install.py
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
