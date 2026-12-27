"""Compare equivalent HTML field extraction against libxml2 DOM and SAX readers."""
import argparse
import csv
import os
import re
import sys
from html import unescape
from html.entities import html5, name2codepoint
from itertools import permutations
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


# libxml2 releases disagree about the HTML 4 angle brackets.
SHARED_NAMES = (set(name2codepoint) | {"apos"}) - {"lang", "rang"}
SHORT_NAMES = {"amp", "lt", "gt", "quot", "apos", "nbsp"}


def name_probes():
    """Equal reference counts for the six shortcuts and the remaining shared names."""
    for label, names in (("short", SHORT_NAMES), ("table", SHARED_NAMES - SHORT_NAMES)):
        keys = sorted(names)
        # 1,470 references in both text and attributes. Each spelling occurs
        # equally often within its group. The byte counts differ.
        values = [f"&{key};" for key in keys] * (1470 // len(keys))
        body = "".join(f'<a href="x{s}z">x{s}z</a>' for s in values)
        yield "names-" + label, PRE + body + END


def mixed_form():
    """Synthetic workshop signup page with a selected form and unrelated markup."""
    sessions = [
        ("Intro to letterpress", "Set a short line of type in the print room."),
        ("Japanese bookbinding", "Fold paper and sew a simple four-hole binding."),
        ("Concert poster design", "Bring an idea for a headline and choose two inks."),
        ("Photograms", "Arrange small objects over light-sensitive paper."),
        ("Café sketchbook", "Meet in the courtyard for a short drawing walk."),
        ("Papermaking", "Form a sheet of paper on a screen and press it dry."),
        ("Linocut", "Make a two-layer image using a hand-carved block."),
        ("Textile repair", "Choose a patch and learn three visible mending stitches."),
        ("Collage", "Build an illustration from the studio’s paper offcuts."),
        ("Open studio", "Reserve time to finish a project with an instructor."),
    ]
    choices = []
    for i, (title, description) in enumerate(sessions, 1):
        choices.append(f"""
        <li class="session available" data-slot="{i}" data-location="room-{i % 3 + 1}">
          <label for="session-{i}">
            <input id="session-{i}" class="choice" type="checkbox" name="sessions"
                   value="{i}" aria-describedby="description-{i}">
            <strong>{title}</strong>
          </label>
          <p id="description-{i}">{description}
            <a class="detail" data-index="{i}" href="/workshop?id={i}&amp;lang=en"
               title="Equipment &amp; supplies">What to bring</a>
          </p>
        </li>""")
    return PRE + """
    <header class="masthead">
      <img src="/images/brand.svg" alt="Workshop house">
      <nav><a href="/schedule">Calendar</a><a href="/faq">Questions</a></nav>
      <p>Spring programme</p>
    </header>
    <!-- Layout and fallback links outside the selected area -->
    <style>.session { padding: 1em; }</style>
    <script>const language = 'en';</script>
    <div id="content" class="registration" lang="en" data-season="spring">
      <h1>Weekend workshops</h1>
      <p>Pick one or more sessions. We supply the tools, paper &amp; ink.
      If you are new to the studio, arrive ten minutes early to meet the
      instructor and find your workbench. Leave time between sessions for
      cleaning up and returning shared tools. The ground-floor entrance is
      on the courtyard side. Signs in English and 日本語 mark the rooms.</p>
      <div id="nav" class="sidebar"><a href="/staff">Staff</a><img src="/staff.png"></div>
      <form method="post" action="/booking" id="signup" autocomplete="off">
        <fieldset><legend>Choose sessions</legend><ol>""" + "".join(choices) + """
        </ol></fieldset>
        <!-- The first image is a placeholder for the full illustration. -->
        <img src="/images/map.png" alt="Studio map" width="320" height="180">
        <fieldset class="account">
          <legend>Confirm your booking</legend>
          <label for="name">Name</label>
          <input id="name" name="attendee" type="text" required maxlength="80">
          <label for="access">Access word</label>
          <input id="access" name="Pass1" type="password" required autocomplete="off">
          <label for="confirm">Confirm access word</label>
          <input id="confirm" name="confirmation" type="password" required autocomplete="off">
          <img alt="Verification" width="144" height="60"
               src="/CaptchaSecurityImages?size=144&amp;theme=light">
          <label for="code">Code</label>
          <input id="code" name="security_code" type="text" inputmode="numeric" required>
        </fieldset>
        <p>Read the <a href="/policy#changes">change policy</a> before booking.</p>
        <button type="submit" class="primary">Reserve</button>
      </form>
      <noscript>Use the <a href="/plain">plain form</a>.</noscript>
    </div>
    <footer><a href="/contact">Contact</a><a href="/about">About</a></footer>
    """ + END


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


def samples_for(output, rounds):
    samples = [list(map(int, row.split())) for row in output.splitlines()]
    if not samples or len(samples) != rounds or any(len(row) != 3 or min(row) <= 0 for row in samples):
        raise RuntimeError("Expected three positive elapsed times in each benchmark round")
    return samples


def summarize(samples, loops):
    """Report each time independently. Pair elapsed times within a round for ratios."""
    times = [median(column) / loops / 1000 for column in zip(*samples)]
    ratios = [median(row[i] / row[0] for row in samples) for i in (1, 2)]
    return (*times, *ratios)


def measure(binary, cases, rounds, compare_only=False, records=None):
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
                samples = samples_for(run.stdout, rounds)
                if records is not None:
                    records.extend((name, size, loops, r, *row) for r, row in enumerate(samples))
                own, dom, sax, dom_ratio, sax_ratio = summarize(samples, loops)
                print(f"{name:<15} {size:>9} {loops:>5} {own:10.2f} {dom:10.2f} "
                      f"{sax:10.2f} {dom_ratio:7.2f} {sax_ratio:7.2f}", flush=True)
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
            for order in permutations(peaks):
                for flag in order:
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

    columns = {
        "all": "All",
        "dom_sax": "DOM+SAX",
        "lamina_dom": "L+DOM",
        "lamina_sax": "L+SAX",
        "all_differ": "Distinct",
        "lamina_rejected": "L reject",
        "dom_rejected": "DOM fail",
        "sax_rejected": "SAX fail",
        "both_refs_rejected": "Refs fail",
    }
    scores = defaultdict(Counter)
    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp) / "markup"
        for family, html in cases():
            path.write_bytes(html.encode())
            got = subprocess.run([binary, "--audit", path], capture_output=True,
                                 timeout=5, check=True, text=True).stdout
            if got not in columns:
                raise RuntimeError(f"Unknown result for {family}: {got!r}")
            scores[family][got] += 1
    print("Recovery diagnostics only. Pair labels mean exactly those two readers agreed.")
    print("L = Lamina. Distinct = three different outputs. L reject skips both references.")
    print(f"{'Family':<22}" + "".join(f"{label:>10}" for label in columns.values()))
    total = sum(scores.values(), Counter())
    for name, result in [*scores.items(), ("total", total)]:
        print(f"{name:<22}" + "".join(f"{result[key]:10}" for key in columns))
    failures = total["dom_rejected"] + total["sax_rejected"] + total["both_refs_rejected"]
    print(f"{total.total()} cases. Lamina rejected {total['lamina_rejected']}. "
          f"Reference failures in {failures}. DOM and SAX agreed on "
          f"{total['all'] + total['dom_sax']}, disagreed on "
          f"{total['lamina_dom'] + total['lamina_sax'] + total['all_differ']}.")


def verify_read_references(binary, file, names):
    # Sentinels keep tabs and newlines inside each trimmed field. Explicit
    # source markers and byte lengths check order and field boundaries too.
    batch = 125
    for start in range(0, len(names), batch):
        chunk = names[start:start + batch]
        file.write_text("".join(f'<a href="x&{name}z">x&{name}z</a>' for name in chunk),
                        encoding="utf-8")
        expected = bytearray()
        for name in chunk:
            value = f"x{html5[name]}z".encode()
            for source in (b"H", b"T"):
                expected.extend(source + str(len(value)).encode() + b":" + value)
        got = subprocess.run([binary, "--read", file], capture_output=True, check=True, timeout=30)
        if got.stdout != expected:
            raise RuntimeError(f"Reader differs from Python for {chunk[0]} through {chunk[-1]}")
    pairs = sum(len(html5[name]) == 2 for name in names)
    print(f"Lamina read matched Python for {len(names)} names, including {pairs} two-scalar "
          f"values, in both hrefs and text.")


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
        verify_read_references(binary, file, names)
    print(f"{len(names)} complete named and 64 legacy numeric references matched Python.")
    # Older libxml2 releases use the historical HTML 4 angle brackets.
    # Require the shared set to agree and report the two version-sensitive
    # mappings separately. Keep every timed workload subject to exact parity.
    brackets = {"lang", "rang"}
    keys = sorted(SHARED_NAMES)
    shared = [f"<p>{x} &{x};.</p>" for x in keys]
    measure(binary, [("entities", PRE + "".join(shared) + END)], 0)
    changed = [(x, PRE + f"<p>{x} &{x};.</p>" + END) for x in sorted(brackets)]
    count = measure(binary, changed, 0, compare_only=True)
    print(f"{len(keys)} shared names matched libxml2. {count}/2 angle bracket names differ.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("--rounds", default=12, type=int,
                        help="timed rounds per input, in blocks of six (0 checks agreement only)")
    parser.add_argument("--audit", "--malformed", action="store_true",
                        help="report agreement and rejection across malformed input families")
    parser.add_argument("--variants", default=256, type=int)
    parser.add_argument("--name-probes", action="store_true",
                        help="also measure common shortcuts and the other 245 shared names")
    parser.add_argument("--memory", action="store_true", help="compare peak RSS for the four largest examples")
    parser.add_argument("--literal", type=int, default=0,
                        help="report differences with an unescaped less-than sign")
    parser.add_argument("--records", type=Path, metavar="PATH",
                        help="save raw per-round nanoseconds to a new CSV file after all comparisons pass")
    args = parser.parse_args()
    records = None
    if args.records:
        if not args.rounds:
            parser.error("--records requires timed rounds")
        if args.records.exists():
            parser.error("--records refuses to overwrite an existing file")
        if not args.records.parent.is_dir():
            parser.error("--records parent directory does not exist")
        records = []
    if not 0 <= args.rounds <= 96 or args.rounds % 6 or min(args.variants, args.literal) < 0:
        parser.error("Use a multiple of six from 0 to 96 rounds and nonnegative layout counts")
    # Path('./bench') stringifies to 'bench', which otherwise triggers a
    # PATH lookup instead of using the file in the working directory.
    args.binary = args.binary.absolute()
    if not args.binary.is_file():
        parser.error(f"No benchmark executable at {args.binary}")
    if args.literal:
        differences = measure(args.binary, variants(args.literal, literal=True), 0, compare_only=True)
        print(f"Literal comparison operator in the generator. {differences}/{args.literal} results differ.")
    verify_references(args.binary)
    if args.audit:
        audit(args.binary)
    edges = list(chunk_edges())
    measure(args.binary, edges, 0)
    print(f"{len(edges)} cases at the 64 KiB chunk boundary matched.")
    measure(args.binary, variants(args.variants), 0)
    print(f"{args.variants} independent layouts matched.")
    if args.rounds:
        print(f"Scaling set. {args.rounds} rounds. Median times and median paired ratios.")
        print("Workload            bytes loops  Lamina µs     DOM µs     SAX µs   DOM/L   SAX/L")
    measure(args.binary, fixtures(), args.rounds, records=records)
    print("24 scaling fixtures matched. Mixed form measured separately." if args.rounds
          else "24 scaling fixtures matched.")
    measure(args.binary, [("mixed-form", mixed_form())], args.rounds, records=records)
    if not args.rounds:
        print("Mixed form matched.")
    if args.name_probes:
        measure(args.binary, name_probes(), args.rounds, records=records)
        print("Both named reference probes matched.")
    if args.memory:
        peak_memory(args.binary)
    if args.records:
        with args.records.open("x", encoding="utf-8", newline="") as out:
            writer = csv.writer(out, lineterminator="\n")
            writer.writerow(("case", "size", "loops", "round", "lamina_ns", "dom_ns", "sax_ns"))
            writer.writerows(records)
