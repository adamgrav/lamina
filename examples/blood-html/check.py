"""Check composition with a local copy of Blood v0.0.25's html package."""

import argparse
import hashlib
from html.entities import html5
import os
from pathlib import Path
import shutil
import subprocess
import tempfile


HERE = Path(__file__).resolve().parent
LIB = HERE.parents[1] / "packages" / "lamina"
# Relative names and contents of the .blood files under upstream pkg/html.
HTML_DIGEST = "eaae2053b5cd50ced005a36b04a0ee508902a782eae7e1ff013aae5ee147d127"


def copy_html(source, target):
    digest = hashlib.sha256()
    for path in sorted(source.rglob("*.blood")):
        name = path.relative_to(source)
        data = path.read_bytes()
        digest.update(name.as_posix().encode() + b"\0" + hashlib.sha256(data).digest())
        (target / name).parent.mkdir(parents=True, exist_ok=True)
        (target / name).write_bytes(data)
    if digest.hexdigest() != HTML_DIGEST:
        raise SystemExit("Expected the unmodified pkg/html sources from Blood v0.0.25.")


def cases():
    names = sorted(html5)
    complete = "".join("&" + k for k in names if k.endswith(";"))
    legacy = "".join("&" + k + ";" for k in names if not k.endswith(";"))
    values = [*range(256), 0x7ff, 0x800, 0xd7ff, 0xd800, 0xdfff, 0xe000, 0xffff,
              0x10000, 0x1f98b, 0x10ffff, 0x110000, 10**70]
    numeric = "".join(f"&#{n};&#x{n:x};&#X{n:X};" for n in values)
    return (f'namespace sample\n\nconst COMPLETE_REFERENCES: str = "{complete}"\n'
            f'const LEGACY_NAMES: str = "{legacy}"\n'
            f'const NUMERIC_REFERENCES: str = "{numeric}"\n')


def check(work, html):
    copy_html(html, work / "pkg" / "html")
    shutil.copytree(LIB, work / "lamina")
    app = work / "sample"
    app.mkdir()
    (work / "workspace.blood").write_text(
        'Workspace { members: ["sample", "lamina", "pkg/html"], toolchain: "0.0.25" }\n')
    (app / "package.blood").write_text(
        'Package { name: "sample", caps: [], deps: [Dep { name: "html", caps: [] }, '
        'Dep { name: "lamina", caps: [] }] }\n')
    for test in ("article_tests.blood", "entity_tests.blood"):
        shutil.copyfile(HERE / test, app / test)
    (app / "cases.blood").write_text(cases())
    env = dict(os.environ, BLOOD_OFFLINE="1", BLOOD_NO_VERDICT_CACHE="1",
               BLOOD_DAEMON="0", BLOOD_CACHE_DIR=str(work.parent / "cache"),
               BLOOD_PKG_CACHE=str(work.parent / "pkgs"))
    env.pop("BLOOD_DB", None)
    for args in (["check"], ["lint", "sample"], ["test", "sample"],
                 ["test", "sample", "--release"]):
        subprocess.run(["blood", *args], cwd=work, env=env, check=True, timeout=180)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html", type=Path, help="Blood v0.0.25 pkg/html directory")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="lamina-html-") as temp:
        check(Path(temp) / "work", args.html)
