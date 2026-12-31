# Contributing to Lamina

Keep the public interface small. The library uses no host access, FFI or
dependencies outside the standard library. Put executable examples in their own packages. Keep local work
and generated measurements under `.work/`.

## Change the reader

Start with the [API contract](API.md) and a small synthetic example. Add
a focused regression to [the tests](packages/lamina/src) for the returned
fields and order. Include missing, duplicate and truncated values when they
affect the change. Never put real websites, credentials or private captures
into fixtures or logs.

- `lex.blood` locates token boundaries and consumes raw text.
  `attrs.blood` shares value scanning with the lexer.
- `reader.blood` classifies opening tags and manages nesting, visibility
  and selection. Each frame stores a name span into the input and the
  paragraph depth to restore when popping it. Apply sibling boundaries
  before reading the next id or enforcing depth. Test both a selected and
  a skipped subtree, plus their ancestors, in `omitted_tests.blood`.
  Cover omitted description-list ends in `term_tests.blood`.
  Compare names with ASCII case folding even for custom elements.
  `model.blood` defines the spans and public types. Only the collected
  fields need to outlive the input.
- `entity.blood` decodes references. Generate `names.blood` with
  `python3 -B entities.py` and review the diff. Preserve the
  [data notice](packages/lamina/NOTICE.md) and accompanying text.
- The [article reader](packages/article) depends on the public package,
  as an application would. Update its tests and the README example for
  any public API change.

## Run the checks

Run from the source root with Blood 0.0.28, Clang, Git and Python 3.12
or newer. On macOS, install the Xcode command line tools. On Linux,
the archive check needs `readelf` or `llvm-readelf`. Run `blood guide`
and consult the skill shipped with Blood.

The [optional Nix setup](README.md#optional-nix-setup) includes the
comparison tools. For just the library, use `nix develop .#library`.
On NixOS enable `nix-ld` for the upstream compiler.

```sh
export BLOOD_NO_VERDICT_CACHE=1 BLOOD_OFFLINE=1
python3 -B entities.py --check
blood test packages/lamina
blood test packages/lamina --asan
blood test packages/lamina --ubsan
blood test packages/lamina --release
blood test packages/article
blood check
blood lint packages/lamina
blood lint packages/article
blood run article.main
```

The development checkout also contains `BENCHMARKS.md`, `benchmark.py`,
`malformed.py` and `packages/bench`. With the libxml2 headers installed,
run `blood lint packages/bench` and follow the comparison procedure in
`BENCHMARKS.md`. Check all fields before timing. Review differences against
each reader’s intended behavior. Keep host versions, input sets,
timing conditions and exclusions with the results. The source archive
excludes this comparison and its libxml2 code.

## Continuous integration

The Linux workflow runs on pushes to main and pull requests. It checks the
pinned compiler archive against its SHA-256, runs the reader and consumer
tests, compares extracted fields on shared fixtures and checks one million
synthetic fragments. Timing measurements run separately.
It also tests a temporary Git installation and rebuilds the source archive
and playground twice. Run the same checks on Apple silicon before a release.
Use the pinned Nix shells for cross-platform artifact comparisons.
The hosted runner uses its own Python and LLVM toolchains.

## Check installation

Run `python3 -B check_install.py` with Git installed.
The test snapshots the same files as the source archive, tags a temporary
repository and installs from its local Git URL with `--path packages/lamina`.
Only the file protocol is enabled in the test. It checks the package files
and notices, takes the source offline and runs the README test and release
example against the cached package. It leaves the original checkout and
its tags alone. This checks package resolution and offline use. It does
not exercise a remote Git host.

## Check the examples

The [playground guide](packages/playground/README.md) covers the optional
WebAssembly build. Keep browser-specific code in that package. Its
adapter must keep using the normal library and build without host imports.
Run both the build and its `--check` mode after changing the page.

## Build and verify a local candidate

Update the manifest in `packages/lamina`, the change log and the version
in the docs together. Review `FILES` in [release.py](release.py) for
source additions. Check the working tree before assembling a candidate.
The script reads the files on disk, including edits to listed paths.

```sh
python3 -B release.py
python3 -B release.py --check
(cd target && shasum -a 256 -c lamina-0.1.1.tar.gz.sha256)
```

On Linux, `sha256sum -c` also accepts the checksum file. The two artifacts
are `target/lamina-0.1.1.tar.gz` and `target/lamina-0.1.1.tar.gz.sha256`.
Use the pinned toolchain for byte-for-byte reproduction. The script sorts the
file list and fixes tar ownership, mode, timestamps, gzip filename and
compression level. It excludes local build products, the compiler store
and Git metadata.

Both commands run the generator check and library tests from an unpacked
archive. A fresh workspace then receives just the library and consumer,
under different member paths, with no inherited package lock or compiler
store. Blood runs offline. The script tests the README snippet, builds and
runs the optimized consumer, compares its output and inspects direct links
with `otool` or `readelf`. The build writes the artifacts only after these
checks pass. The `--check` form compares both existing files byte for byte
with a new in-memory build and leaves them untouched.

Lamina’s original code uses the [MIT license](LICENSE). Keep the package
copy identical so vendored copies carry the terms. The generated reference
table also carries the [data notices](packages/lamina/NOTICE.md).
