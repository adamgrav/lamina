# Lamina

Lamina is a pure Blood library for collecting fields from UTF-8 HTML. Start with [README.md](README.md) and the [API contract](API.md).

- Keep the library in `packages/lamina` free of FFI, I/O, network operations and dependencies outside the standard library. The separate comparison executable can link libxml2.
- Use the pinned toolchain, `blood guide`, and the skill next to the compiler. See [environment setup](README.md#optional-nix-setup). Run `BLOOD_NO_VERDICT_CACHE=1 blood test packages/lamina`, `blood check`, and lint the library, article and comparison packages. See [CONTRIBUTING.md](CONTRIBUTING.md) for sanitizers and packaging and [BENCHMARKS.md](BENCHMARKS.md) for differential checks.
- Run `python3 -B check_install.py` for packaging changes. For the [playground](packages/playground/README.md), use `python3 -B packages/playground/build.py` and its `--check` mode. Keep the WebAssembly bridge separate from the library and return user strings as data only.
- The [optional html example](examples/blood-html/README.md) checks interoperability with the upstream Blood package. Keep it outside the library and the source archive.
- Generate `names.blood` using `python3 entities.py`. Check with `python3 entities.py --check`. Preserve the source attribution when redistributing data.
- Use only small, synthetic regression cases. Keep real websites, credentials and private captures out of fixtures and logs.
- Review an output difference before deciding which reader to change. Check all fields before timing any implementation. Report versions, test conditions and coverage alongside results.
- Ask before creating a GitHub repository, publishing or changing visibility. Any new GitHub repository must be private.
