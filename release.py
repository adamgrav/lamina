"""Build or verify the Lamina source archive in the pinned library shell."""

import argparse
import gzip
import hashlib
import io
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile


ROOT = Path(__file__).resolve().parent
# An explicit list keeps benchmark code, compiler stores and local files out.
FILES = """
    LICENSE README.md API.md CHANGELOG.md CONTRIBUTING.md
    workspace.blood package.lock flake.nix flake.lock nix/blood.nix
    entities.py check_install.py release.py
    packages/article/package.blood
    packages/article/src/main.blood
    packages/article/src/main_tests.blood
    packages/playground/README.md
    packages/playground/package.blood
    packages/playground/src/bridge.blood
    packages/playground/build.py
    packages/playground/page.html
    packages/playground/style.css
    packages/playground/main.mjs
    packages/playground/reader.mjs
    packages/playground/samples.mjs
    packages/playground/snippet.mjs
    packages/playground/test.mjs
    packages/lamina/LICENSE
    packages/lamina/NOTICE.md
    packages/lamina/licenses/PYTHON.txt
    packages/lamina/licenses/WHATWG.txt
    packages/lamina/package.blood
""".split()
FILES += [f"packages/lamina/src/{name}.blood" for name in """
    attrs entity lex model names reader
    attrs_tests boundary_tests comment_tests entity_tests examples_tests fuzz_tests
    lex_tests malformed_tests omitted_tests quotes_tests recipes_tests scope_tests table_tests term_tests
""".split()]


def sources():
    files = {}
    for name in sorted(FILES):
        path = ROOT / name
        if not path.is_file() or path.resolve() != path:
            raise SystemExit(f"Expected a regular release file at {name}")
        files[name] = path.read_bytes()
    # Detect accidental removal from the file list as well as missing
    # files on disk. A successful build alone cannot check attribution.
    for name in ("LICENSE", "NOTICE.md", "licenses/PYTHON.txt", "licenses/WHATWG.txt"):
        if not files.get("packages/lamina/" + name, b"").strip():
            raise SystemExit(f"Missing package attribution: {name}")
    if files["LICENSE"] != files["packages/lamina/LICENSE"]:
        raise SystemExit("The workspace and package MIT licenses differ.")
    for package in ("article", "lamina", "playground"):
        for path in (ROOT / "packages" / package / "src").rglob("*.blood"):
            if path.relative_to(ROOT).as_posix() not in files:
                raise SystemExit(f"Unlisted source {path.name}. Review FILES in release.py.")
    # Blood installs the entire package directory from Git. A local tag
    # made from FILES alone would silently hide extra tracked files.
    for path in (ROOT / "packages/lamina").rglob("*"):
        if path.is_file() and path.relative_to(ROOT).as_posix() not in files:
            raise SystemExit(f"Unlisted package file: {path.relative_to(ROOT)}")
    manifest = files["packages/lamina/package.blood"].decode()
    version = re.findall(r'^\s*version:\s*"([0-9]+\.[0-9]+\.[0-9]+)"\s*$', manifest, re.M)
    if len(version) != 1 or files["CHANGELOG.md"].decode().splitlines().count(f"## {version[0]}") != 1:
        raise SystemExit("Expected one package version and a matching change log heading.")
    return f"lamina-{version[0]}", files


def pack(prefix, files):
    out = io.BytesIO()
    with gzip.GzipFile(fileobj=out, filename="", mode="wb", mtime=0, compresslevel=9) as gz:
        with tarfile.open(fileobj=gz, mode="w", format=tarfile.USTAR_FORMAT) as tar:
            for name, data in sorted(files.items()):
                # Fresh headers give every file uid, gid and mtime zero and mode 0644.
                header = tarfile.TarInfo(f"{prefix}/{name}")
                header.size = len(data)
                tar.addfile(header, io.BytesIO(data))
    return out.getvalue()


def smoke(temp, prefix, payload):
    """Test the archive, then use its library in a second, empty workspace."""
    with tarfile.open(fileobj=io.BytesIO(payload), mode="r:gz") as tar:
        tar.extractall(temp, filter="data")
    tree = temp / prefix
    env = dict(os.environ, BLOOD_OFFLINE="1", BLOOD_NO_VERDICT_CACHE="1", BLOOD_DAEMON="0")
    env.pop("BLOOD_DB", None)
    env.update(BLOOD_PKG_CACHE=str(temp / "pkgs"), BLOOD_CACHE_DIR=str(temp / "compiler"))

    def run(cwd, *args, capture=False):
        result = subprocess.run(args, cwd=cwd, env=env, check=True,
                                stdout=subprocess.PIPE if capture else None)
        return result.stdout

    run(tree, sys.executable, "-B", "entities.py", "--check")
    run(tree, "blood", "check")
    run(tree, "blood", "lint", "packages/lamina")
    run(tree, "blood", "test", "packages/lamina")

    # Use different member paths and no existing store, lockfile or bench.
    consumer = temp / "consumer"
    env.update(BLOOD_CACHE_DIR=str(temp / "consumer-compiler"),
               BLOOD_PKG_CACHE=str(temp / "consumer-packages"))
    shutil.copytree(tree / "packages/lamina", consumer / "deps/lamina")
    shutil.copytree(tree / "packages/article", consumer / "app")
    # The consumer must use the toolchain shipped in the candidate.
    workspace = (tree / "workspace.blood").read_text(encoding="utf-8")
    pins = re.findall(r'^\s*toolchain:\s*"([0-9]+\.[0-9]+\.[0-9]+)"\s*$', workspace, re.M)
    if len(pins) != 1:
        raise SystemExit("Expected one toolchain version in the packaged workspace.")
    (consumer / "workspace.blood").write_text(
        f'Workspace {{ members: ["app", "deps/*"], toolchain: "{pins[0]}" }}\n', encoding="utf-8"
    )
    readme = (tree / "README.md").read_text(encoding="utf-8")
    samples = re.findall(r"^```blood\n(.+?)^```$", readme, re.M | re.S)
    if not samples:
        raise SystemExit("The README must contain a runnable Blood example.")
    (consumer / "app/src/readme_tests.blood").write_text(
        "namespace article\n\n" + "\n".join(samples), encoding="utf-8"
    )
    run(consumer, "blood", "test", "app")
    run(consumer, "blood", "lint", "app")
    program = consumer / "article"
    run(consumer, "blood", "build", "article.main", "--release", "-o", str(program))
    actual = run(consumer, program, capture=True)
    if actual != b"text Read\nhref /a?x=1&y=2\ntext more\n":
        raise SystemExit(f"Unexpected example output: {actual!r}")
    if sys.platform == "darwin":
        links = run(consumer, "/usr/bin/otool", "-L", str(program), capture=True)
    else:
        tool = "readelf" if shutil.which("readelf") else "llvm-readelf"
        links = run(consumer, tool, "-d", str(program), capture=True)
    if b"libxml2." in links:
        raise SystemExit("The example unexpectedly links libxml2.")
    print("Fresh workspace passed offline, with no direct link to libxml2.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true",
                        help="compare against existing target files without replacing them")
    args = parser.parse_args()
    prefix, files = sources()
    payload = pack(prefix, files)
    digest = hashlib.sha256(payload).hexdigest()
    archive = ROOT / "target" / f"{prefix}.tar.gz"
    sidecar = archive.with_suffix(".gz.sha256")
    checksum = f"{digest}  {archive.name}\n".encode("ascii")
    outputs = [(archive, payload), (sidecar, checksum)]
    if args.check:
        for path, data in outputs:
            if not path.is_file() or path.read_bytes() != data:
                raise SystemExit(f"Missing or stale {path.name}. Rebuild with python3 -B release.py.")

    # Blood forbids a cache inside a checkout. Exercise the unpacked tree
    # outside the repository, then stage output on its destination volume.
    with tempfile.TemporaryDirectory(prefix="lamina-release-") as directory:
        smoke(Path(directory).resolve(), prefix, payload)
    if not args.check:
        archive.parent.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=archive.parent, prefix=".stage-") as directory:
            for path, data in outputs:
                staged = Path(directory) / path.name
                staged.write_bytes(data)
                staged.replace(path)
    print(checksum.decode("ascii"), end="")


if __name__ == "__main__":
    main()
