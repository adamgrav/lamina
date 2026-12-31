"""Install the source candidate from a disposable Git tag with no network access."""

import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

import release


def check(git, blood, temp):
    prefix, sources = release.sources()
    version = prefix.removeprefix("lamina-")
    tag = "v" + version
    readme = sources["README.md"].decode()
    example = f"blood pkg add github:adamgrav/lamina@{tag} --path packages/lamina"
    if example not in readme.splitlines():
        raise SystemExit("Check the installation example in the README.")

    # Use temporary Git identity, config, package cache and compiler store.
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("GIT_", "XDG_", "BLOOD_"))
           and k not in ("GH_TOKEN", "GITHUB_TOKEN", "SSH_AUTH_SOCK")}
    env.update(HOME=str(temp / "home"), XDG_CONFIG_HOME=str(temp / "config"),
               XDG_CACHE_HOME=str(temp / "cache"), GIT_ALLOW_PROTOCOL="file",
               GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
               GIT_TERMINAL_PROMPT="0", BLOOD_DAEMON="0", BLOOD_NO_VERDICT_CACHE="1",
               BLOOD_CACHE_DIR=str(temp / "compiler"), BLOOD_PKG_CACHE=str(temp / "pkgs"),
               BLOOD_CC=os.environ.get("BLOOD_CC", "clang"))
    (temp / "home").mkdir()

    def run(cwd, *args):
        return subprocess.check_output(args, cwd=cwd, env=env, timeout=180)

    source = temp / "lamina"
    for filename, data in sources.items():
        path = source / filename
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    run(source, git, "init", "-q")
    run(source, git, "add", "--all")
    run(source, git, "-c", "user.name=Local test", "-c", "user.email=test@example.invalid",
        "commit", "-qm", "Synthetic release")
    run(source, git, "tag", tag)
    commit = run(source, git, "rev-parse", "HEAD").decode().strip()

    # The file protocol exercises the Git resolver and path selection offline.
    run(temp, blood, "new", "reader")
    app = temp / "reader"
    run(app, blood, "pkg", "add", source.as_uri(), "--tag", tag, "--path", "packages/lamina")
    lock_path = app / "package.lock"
    lock = lock_path.read_text()
    for part in ('name: "lamina"', f'version: "{version}"', f'ref: "refs/tags/{tag}"',
                 f'commit: "{commit}"', 'hash: "blake3:', 'path: "packages/lamina"'):
        if part not in lock:
            raise SystemExit(f"Missing package lock field {part}")
    if lock.count("LockedDep {") != 1:
        raise SystemExit("Expected exactly one dependency.")
    packages = [f.parent for f in (temp / "pkgs").rglob("package.blood")
                if f.parent.joinpath("src/reader.blood").is_file()]
    if not packages:
        raise SystemExit("Cannot find the installed library.")
    expected = {name.removeprefix("packages/lamina/"): data
                for name, data in sources.items() if name.startswith("packages/lamina/")}
    for package in packages:
        actual = {f.relative_to(package).as_posix(): f.read_bytes()
                  for f in package.rglob("*") if f.is_file()}
        if missing := expected.keys() - actual.keys():
            raise SystemExit(f"Missing package files: {sorted(missing)}")
        if extra := actual.keys() - expected.keys():
            raise SystemExit(f"Unexpected package files: {sorted(extra)}")
        for name, data in expected.items():
            if actual[name] != data:
                raise SystemExit(f"Installed file differs from source: {name}")

    # Take the original tag away and rebuild from the installed bytes alone.
    source.rename(temp / "unavailable")
    env.update(BLOOD_OFFLINE="1", BLOOD_CACHE_DIR=str(temp / "fresh-compiler"))
    examples = re.findall(r"^```blood\n(.+?)^```$", readme, re.M | re.S)
    if not examples:
        raise SystemExit("No testable README example.")
    (app / "readme_tests.blood").write_text("namespace reader\n\n" + "\n".join(examples))
    main = sources["packages/article/src/main.blood"].decode()
    (app / "main.blood").write_text(main.replace("namespace article", "namespace reader", 1))
    run(app, blood, "pkg", "fetch", "--offline")
    run(app, blood, "check", "--frozen")
    run(app, blood, "test", "--frozen")
    binary = temp / "article"
    run(app, blood, "build", "reader.main", "--release", "--frozen", "-o", str(binary))
    if run(app, binary) != b"text Read\nhref /a?x=1&y=2\ntext more\n":
        raise SystemExit("Installed example returned unexpected output.")
    if lock_path.read_text() != lock:
        raise SystemExit("The rebuild unexpectedly changed the lockfile.")
    print(f"PASS {prefix} from local {tag}, notices, README tests and frozen offline build.")


def main():
    git = shutil.which("git")
    blood = shutil.which("blood")
    if not git or not blood:
        raise SystemExit("The install check needs Git and Blood on PATH.")
    with tempfile.TemporaryDirectory(prefix="lamina-install-") as work:
        check(git, blood, Path(work).resolve())


if __name__ == "__main__":
    main()
