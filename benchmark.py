"""Compare equivalent HTML field extraction against libxml2 DOM and SAX readers."""
import argparse
import os
import re
import sys
from html import unescape
from html.entities import html5, name2codepoint
from pathlib import Path
import random
from statistics import median
import subprocess
import tempfile


PRE = '<!doctype html><html lang="en"><head><meta charset="UTF-8"><title>Sample</title></head><body>'
END = '</body></html>'
HIDDEN = """<!-- no <img> --><script>if (x > 0) { y = '<a href="/unused">'; }</script>
<style>p { color: red }</style><nav><a href="/nav">Ignore</a></nav>
<noscript><p>not selected</p></noscript><div ID=Nav><input type=password></div>"""
ROWS = {
    "prose": '<p>  日本語 café {0} &amp; text &#169; <b>Grüße&nbsp;{0}</b> today.</p>',
    "links": '<section><h2>Section {0}</h2><a href=" /{0}/x?a=1&amp;b=2 ">View {0}</a></section>',
    "forms": '<form><label>Form {0}</label><input NAME=Pass1><input name="security_code"><img src="logo.png"><img src="/CaptchaSecurityImages?id={0}"></form>',
    "ignored": '<p>Visible {0}</p>' + HIDDEN.replace("{", "{{").replace("}", "}}"),
}


def fixtures():
    for kind, row in ROWS.items():
        for size in (1, 8, 48, 256, 1500, 11500):
            body = "\n".join(row.format(n) for n in range(size))
            if kind == "links":
                body = f'<p>before</p><div ID="CONTENT">{body}</div><p>after</p>'
            yield f"{kind}-{size}", PRE + body + END


def variants(total, literal=False):
    rng = random.Random(418)
    blocks = list(ROWS.values()) + [
        "<p>Small numbers are &lt; 10. Our sample is 2 " + ("<" if literal else "&lt;") + " 5.</p>",
        "<div><div>two</div> levels</div>", "<span>  a &#x1F31E; &quot; &#x20AC; </span>",
        "<div id=nav><div ID=content>hidden</div></div>",
        '<input type="passWORD"><input name=Security_Code>',
        '<img src="preface.png"><img src="/captchasecurityimages.png">',
        '<a href="/dir/page/?id=1&amp;foo=2">Café</a>', '<p>line<br>break</p>',
        '<div ID="con&#116;ent">only <b>this</b><a href="/choose">here</a></div>',
    ]
    for n in range(total):
        rows = [rng.choice(blocks).format(index) for index in range(rng.randint(1, 28))]
        yield f"variant-{n:03}", PRE + "\n".join(rows) + END


def measure(binary, cases, rounds, compare_only=False):
    failed = []
    with tempfile.TemporaryDirectory() as temp:
        file = Path(temp) / "page.html"
        for name, html in cases:
            size = file.write_bytes(html.encode())
            assert 0 < size <= 4194304
            loops = max(1, min(1024, 250000 // size))
            run = subprocess.run([binary, file, str(loops), str(rounds)],
                                 capture_output=True, timeout=30, text=True)
            if run.returncode:
                if run.returncode != 2 or not run.stdout.startswith("Mismatch in "):
                    raise RuntimeError(f"{name} exited with {run.returncode}")
                failed.append(name)
                if not compare_only and len(failed) < 6:
                    print(name, run.returncode, run.stdout, run.stderr)
                continue
            if rounds:
                times = [list(map(int, row.split())) for row in run.stdout.splitlines()]
                assert len(times) == rounds
                own, dom, sax = (median(values) / loops for values in zip(*times))
                print(f"{name:<15} {size:>9} {loops:>5} {own/1000:10.2f} {dom/1000:10.2f} "
                      f"{sax/1000:10.2f} {dom/own:7.2f} {sax/own:7.2f}", flush=True)
    if failed and not compare_only:
        raise SystemExit(f"{len(failed)} results did not agree")
    return len(failed)


def peak_memory(binary):
    # The four largest inputs have already passed differential checks.
    # Measure each backend in a fresh process with identical executable,
    # input bytes and loader dependencies. RSS includes the process itself.
    if sys.platform not in ("darwin", "linux"):
        raise SystemExit("RSS units only checked on macOS and Linux")
    # A direct wait4 from Python can include its pre-exec address space
    # in Linux ru_maxrss. Let a small native time process start the child.
    mac = sys.platform == "darwin"
    timer = ["/usr/bin/time", "-lp"] if mac else ["time", "-f", "%M"]
    pattern = rb"(?m)^\s*(\d+)\s+maximum resident set size" if mac else rb"(?m)^(\d+)$"
    unit = 1024**2 if mac else 1024
    print("Workload            bytes  Lamina MiB  DOM MiB  SAX MiB")
    with tempfile.TemporaryDirectory() as temp:
        file = Path(temp) / "page.html"
        for name, html in fixtures():
            if not name.endswith("-11500"):
                continue
            size = file.write_bytes(html.encode())
            peaks = {"--lamina": [], "--xml": [], "--sax": []}
            for repeat in range(6):
                for flag in reversed(peaks) if repeat % 2 else peaks:
                    result = subprocess.run([*timer, binary, flag, file], check=True,
                                            env={**os.environ, "LC_ALL": "C"},
                                            capture_output=True, timeout=30)
                    match = re.search(pattern, result.stderr)
                    if not match or not int(match[1]):
                        raise RuntimeError(f"Bad RSS measurement for {name} {flag}")
                    peaks[flag].append(int(match[1]) / unit)
            own, dom, sax = (median(values) for values in peaks.values())
            print(f"{name:<15} {size:>9} {own:11.2f} {dom:8.2f} {sax:8.2f}")


def chunk_edges():
    """Split multibyte text, character references and quoted tags at 64 KiB."""
    for token in ("é💡日本", "&amp;&#169;", '<a href="x&amp;y">link</a>', "<!--x-->"):
        for split in range(len(token.encode()) + 1):
            space = "x" * (65536 - len(PRE.encode()) - 3 - split)
            yield f"edge-{split}", PRE + "<p>" + space + token + "end</p>" + END


def audit(binary):
    from collections import Counter, defaultdict
    from malformed import cases

    scores = defaultdict(Counter)
    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp) / "markup"
        for family, html in cases():
            path.write_bytes(html.encode())
            got = subprocess.run([binary, "--audit", path], capture_output=True,
                                 timeout=5, check=True, text=True).stdout
            if got not in ("both", "tree", "push", "neither", "rejected"):
                raise RuntimeError(f"Unknown result for {family}")
            scores[family][got] += 1
    print("Recovery cases, by matching reference (diagnostic only)")
    total = sum(scores.values(), Counter())
    for name, result in [*scores.items(), ("total", total)]:
        print(f"{name:<22} both {result['both']:4}   DOM only {result['tree']:4}   "
              f"SAX only {result['push']:4}   neither {result['neither']:4}   "
              f"Lamina rejected {result['rejected']:4}")


def verify_references(binary):
    # Compare one exact byte stream, including tabs and newlines, without
    # depending on the installed parser's particular HTML dialect.
    names = sorted(name for name in html5 if name.endswith(";"))
    with tempfile.TemporaryDirectory() as temp:
        file = Path(temp) / "entities.txt"
        file.write_bytes(" ".join("&" + name for name in names).encode())
        expected = " ".join(html5[name] for name in names).encode()
        got = subprocess.run([binary, "--decode", file], capture_output=True, check=True, timeout=30)
        if got.stdout != expected:
            raise RuntimeError("Named characters differed from Python's HTML data")
        numeric = " ".join(f"&#{n};&#x{n:X};" for n in range(128, 160))
        file.write_bytes(numeric.encode())
        got = subprocess.run([binary, "--decode", file], capture_output=True, check=True, timeout=30)
        if got.stdout != unescape(numeric).encode():
            raise RuntimeError("Legacy numeric references differed from Python")
    print(f"{len(names)} complete named and 64 legacy numeric references matched Python.")
    # Older libxml2 releases use the historical HTML 4 angle brackets.
    # Require the shared set to agree and report the two version-sensitive
    # mappings separately. Keep every timed workload subject to exact parity.
    brackets = {"lang", "rang"}
    keys = sorted((set(name2codepoint) | {"apos"}) - brackets)
    shared = [f"<p>{x} &{x};.</p>" for x in keys]
    measure(binary, [("entities", PRE + "".join(shared) + END)], 0)
    changed = [(x, PRE + f"<p>{x} &{x};.</p>" + END) for x in sorted(brackets)]
    count = measure(binary, changed, 0, compare_only=True)
    print(f"{len(keys)} shared names matched libxml2. {count}/2 angle bracket names differ.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("--rounds", default=12, type=int)
    parser.add_argument("--malformed", action="store_true", help="compare recovery across malformed families")
    parser.add_argument("--variants", default=256, type=int)
    parser.add_argument("--memory", action="store_true", help="compare peak RSS for the four largest examples")
    parser.add_argument("--literal", type=int, default=0,
                        help="report differences with an unescaped less-than sign")
    args = parser.parse_args()
    if args.rounds < 0 or args.rounds > 100 or min(args.variants, args.literal) < 0:
        parser.error("Use 0–100 rounds and nonnegative layout counts")
    if args.literal:
        differences = measure(args.binary, variants(args.literal, literal=True), 0, compare_only=True)
        print(f"Literal comparison operator in the generator. {differences}/{args.literal} results differ.")
    verify_references(args.binary)
    if args.malformed:
        audit(args.binary)
    measure(args.binary, chunk_edges(), 0)
    print("64 KiB boundary cases matched.")
    measure(args.binary, variants(args.variants), 0)
    print(f"{args.variants} independent layouts matched.")
    print("Workload            bytes loops  Lamina µs     DOM µs     SAX µs   DOM/L   SAX/L")
    measure(args.binary, fixtures(), args.rounds)
    if args.memory:
        peak_memory(args.binary)
