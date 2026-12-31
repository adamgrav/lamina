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

**0.1.1** · Blood 0.0.28 · [API](API.md) · [Playground](packages/playground/README.md) · [Changes](CHANGELOG.md)

## Try it

The [offline playground](packages/playground/README.md) runs the actual
reader in WebAssembly. Edit a sample, compare the extracted fields and
JSON, then use **Copy test** to take the generated Blood test back to your project.
After a local build, open `target/lamina-0.1.1-playground.html`.

Install Blood 0.0.28 and Clang, then run the example from the source
root. On macOS, the Xcode command line tools provide Clang.

```sh
blood run article.main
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

For a reproducible installation of 0.1.1, run the following in a Blood
0.0.28 project with Git installed. This revision contains the same
library files as the 0.1.1 source archive.

```sh
blood pkg add github:adamgrav/lamina --rev 1837ec9bfee43d855d8722b9ebd314ee991e9604 --path packages/lamina
blood check --frozen
```

Once the `v0.1.1` tag is available, you can use the shorter form instead.

```sh
blood pkg add github:adamgrav/lamina@v0.1.1 --path packages/lamina
blood check --frozen
```

The [package](packages/lamina/package.blood) lives in a workspace alongside
its example. Keep the path in the command. The project’s `package.lock`
records the selected revision and content hash. Commit it with your
manifest. After the first fetch, run `blood pkg fetch --offline` to
check that the package is available locally.

## Use a local copy

1. Copy the full [packages/lamina](packages/lamina) directory into a workspace
   with `toolchain: "0.0.28"` and `packages/*` in its members. Keep its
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
[handling of omitted tags](API.md#omitted-end-tags).
Lamina does limited error recovery. It does not construct a browser DOM,
render CSS, run scripts, resolve relative paths or sanitize HTML.
Treat the output as untrusted.

## Performance in 0.1.0

On one 8,197-byte synthetic form, Lamina 0.1.0 took **13.59 µs**
on Apple silicon and **11.52 µs** on x86-64 Linux. A libxml2 streaming
collector returning the same fields took 6.80× and 3.73× as long in
paired comparisons. These numbers measure parsing a string in memory.
They say little about download speed or the time to load a web page.

The [benchmark notes](https://github.com/adamgrav/lamina/blob/main/BENCHMARKS.md)
include all 27 workloads, repeated Mac runs, separate timing for common
and uncommon names, and cases where the readers disagree. Compare your
own pages first, especially if you rely on recovery from malformed HTML.

## Optional Nix setup

The flake supplies the pinned tools on Apple silicon macOS and x86-64
Linux. In a Git checkout with direnv configured, review `.envrc` and run
`direnv allow` once. Otherwise, enter `nix develop` once per shell.
Use the same commands below with either setup.

## Verification

The verification scripts also use Git and Python 3.12 or newer.
On Linux, install `readelf` or `llvm-readelf` for the archive check.

```sh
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
