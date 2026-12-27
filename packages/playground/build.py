"""Build the stand-alone Lamina playground with the real reader embedded."""

import argparse
import base64
import gzip
import hashlib
from html import escape
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LIB = ROOT / "packages" / "lamina"


def b64(data):
    return base64.b64encode(data).decode("ascii")


def digest(text):
    return b64(hashlib.sha256(text.encode("utf-8")).digest())


def read(path):
    return path.read_text(encoding="utf-8")


def version(path, key):
    match = re.findall(r'^\s*' + key + r':\s*"([\d.]+)"\s*$', read(path), re.M)
    if len(match) != 1:
        raise SystemExit(f"Cannot read {key} in {path.name}.")
    return match[0]


def licenses(tool):
    notices = [
        ("Lamina", LIB / "LICENSE"),
        ("Character references", LIB / "NOTICE.md"),
        ("Python license", LIB / "licenses/PYTHON.txt"),
        ("WHATWG HTML license", LIB / "licenses/WHATWG.txt"),
        ("Blood", tool / "LICENSE"),
        ("Unicode", tool / "UNICODE-LICENSE.txt"),
        ("Blood third-party notices", tool / "THIRD-PARTY-NOTICES.md"),
    ]
    return "\n\n".join(title + "\n\n" + read(path).strip() for title, path in notices)


def page(module, tool, release, compiler):
    style = read(HERE / "style.css")
    script = "\n".join(read(HERE / filename) for filename in
                       ("reader.mjs", "samples.mjs", "snippet.mjs", "main.mjs"))
    if script.count("@@WASM@@") != 1:
        raise SystemExit("Expected one module slot.")
    script = script.replace("@@WASM@@", b64(module))
    if "</script" in script.lower() or "</style" in style.lower():
        raise SystemExit("Embedded sources contain a closing HTML tag.")
    template = read(HERE / "page.html")
    for key, value in (
        ("VERSION", release), ("BLOOD", compiler), ("NOTICES", escape(licenses(tool))),
        ("CSS_HASH", digest(style)), ("JS_HASH", digest(script)), ("CSS", style), ("JS", script)
    ):
        marker = "@@" + key + "@@"
        if template.count(marker) != 1:
            raise SystemExit(f"Expected one slot for {key}.")
        template = template.replace(marker, value)
    return template.encode("utf-8")


def compile_reader(temp, blood, compiler):
    def run(cwd, *args, wasm=False):
        env = dict(os.environ, BLOOD_NO_VERDICT_CACHE="1", BLOOD_OFFLINE="1",
                   BLOOD_DAEMON="0", BLOOD_CACHE_DIR=str(temp / "cache"),
                   BLOOD_PKG_CACHE=str(temp / "packages"))
        env.pop("BLOOD_DB", None)
        if wasm:
            env["BLOOD_CC"] = env.get("LAMINA_WASM_CC") or "clang"
        subprocess.run(args, cwd=cwd, env=env, check=True, timeout=180)

    wasm = temp / "reader.wasm"
    run(ROOT, blood, "lint", "packages/playground")
    run(ROOT, blood, "build", "playground", "--release", "--target", "wasm32-unknown-unknown",
        "--emit", "cdylib", "-o", str(wasm), wasm=True)

    # Recompile the generated examples in a second, native Blood workspace.
    client = temp / "consumer"
    app = client / "reader"
    app.mkdir(parents=True)
    (client / "workspace.blood").write_text(
        f'Workspace {{ members: ["reader", "lamina"], toolchain: "{compiler}" }}\n')
    (app / "package.blood").write_text(
        'Package { name: "reader", caps: [], deps: [Dep { name: "lamina", caps: [] }] }\n')
    shutil.copytree(LIB, client / "lamina")
    run(ROOT, "node", HERE / "test.mjs", wasm, app / "examples_tests.blood")
    run(client, blood, "test", "reader")
    return wasm.read_bytes()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare with the existing page")
    parser.add_argument("--licenses", type=Path, help="Blood distribution directory with notices")
    args = parser.parse_args()
    blood = shutil.which("blood")
    if not blood or not shutil.which("node"):
        raise SystemExit("Use the playground shell for Blood and Node.")
    tool = args.licenses or Path(blood).resolve().parent
    release = version(LIB / "package.blood", "version")
    compiler = version(ROOT / "workspace.blood", "toolchain")
    with tempfile.TemporaryDirectory(prefix="lamina-wasm-") as directory:
        module = compile_reader(Path(directory).resolve(), blood, compiler)
        html = page(module, tool, release, compiler)
    output = ROOT / "target" / f"lamina-{release}-playground.html"
    if args.check:
        if not output.is_file() or output.read_bytes() != html:
            raise SystemExit("The playground is missing or stale.")
    else:
        output.parent.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=output.parent, prefix=".stage-") as stage:
            path = Path(stage) / "index.html"
            path.write_bytes(html)
            path.replace(output)
    print(f"WebAssembly {len(module)} bytes, {len(gzip.compress(module, mtime=0))} gzip")
    print(hashlib.sha256(html).hexdigest(), output.name, len(html), "bytes")


if __name__ == "__main__":
    main()
