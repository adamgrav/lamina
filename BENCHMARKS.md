# HTML field extraction benchmarks

On an 8,197-byte workshop signup page, Lamina 0.1.0 took **12.81 µs** on
Apple silicon and **11.03 µs** on an x86-64 Linux guest. On the Mac the
libxml2 tree and streaming readers took 134.67 µs and 84.99 µs. The paired
speed ratios were **10.58×** and **6.67×** on macOS and **8.03×** and
**3.80×** on Linux.

This measures a specific job. All three collectors return text and hrefs in
order, the selected image, two form flags and whether the requested subtree
was found. Their parsing and recovery rules differ. Lamina can end its scan
once the selected element closes. It has no document tree, scripting, layout
or general selector engine. These results tell us little about whole browser
workloads, network throughput or end-to-end application latency.

## Reproduce the comparison

The main tables use revision `22ae337`. The final archive at `326992d`
adds four consumer tests. All library, benchmark and build files are
identical. The archive contains the library and example. The comparison
lives in the development repository. The default shell includes headers
for libxml2 and the native time utility. On macOS, install the Xcode
command line tools.

```sh
nix develop
export BLOOD_NO_VERDICT_CACHE=1 BLOOD_OFFLINE=1
blood --version
cc --version
blood test packages/bench
python3 -B -m unittest packages/bench/test_benchmark.py
mkdir -p .work
blood build bench.main --release -o .work/bench-sax
python3 -B benchmark.py .work/bench-sax --variants 4096 --literal 2048 --audit --rounds 12 --memory --records .work/trials.csv
```

Use `--rounds 0` without `--memory` to run only correctness checks. Add
`--variants 0 --literal 0` and omit `--audit` for the shorter timing run.
The optional CSV contains the three batch totals in nanoseconds for each
input and round. Divide by the loop count to obtain per-parse costs.
The generator, input lengths, loop counts and paired medians are in
[benchmark.py](benchmark.py). The comparisons use only synthetic, local
data. There are no website requests.

## How to read the numbers

- [Lamina](packages/lamina) runs `select` on an in-memory UTF-8 string.
  The [DOM collector](packages/bench/src/main.blood) calls
  `htmlReadMemory`, then walks the tree with libxml2’s reader API.
  The [SAX collector](packages/bench/sax.c) receives 64 KiB chunks through
  the HTML push parser. Callbacks append directly to owned C storage and
  join pieces of text split across chunks. Both references use
  recovery with network access disabled.
- Every timed input passes a three-way comparison of the owned fields first.
  Parsing, extraction and freeing the results are timed. Input generation,
  file I/O, process startup and exporting SAX fields for comparison happen
  outside the timer. A checksum of the item count and image length is
  compared after each timed batch.
- Each round runs the three implementations once each, in batches of
  `clamp(floor(250000 / bytes), 1, 1024)` parses. The 12 rounds use all six
  orders twice. Times are the median cost per parse. Ratios are medians of
  the within-round quotients, so dividing the printed times may give a
  slightly different answer. A value above 1 means Lamina finished sooner.
- Four repetitive families exercise Unicode prose, links inside one
  subtree, forms with a preferred image and ignored markup. Their suffixes
  give the number of repeated rows. The mixed form is an independent,
  hand-structured example. Synthetic pages have limited diversity.
- The two machines have different compilers, operating systems, libxml2
  versions and scheduling conditions. Compare implementations within one
  run. These figures are observations, with no speed guarantee.

## Correctness before timing

Both machines agreed across **4,096 generated layouts**, the **61** splits
of multibyte text, references, tags and comments at a 64 KiB boundary, the
24 scaling inputs and the mixed form. All 2,125 complete HTML names,
including 93 two-scalar values, matched Python in text and hrefs. Direct
decoding also matched 64 legacy numeric cases. Both machines matched
libxml2 for the 251 shared names tested apart from the two angle bracket
names. Those two differed on macOS and agreed on Linux.

Additional inputs deliberately explore recovery differences. They never
enter the speed measurements. Review each difference against the
[API contract](API.md) before changing recovery behavior.

| Diagnostic | macOS | Linux |
| --- | ---: | ---: |
| Generated layouts with a literal less-than sign, any mismatch out of 2,048 | 379 | 0 |
| [Recovery corpus](malformed.py), total inputs | 986 | 986 |
| All three agree | 710 | 893 |
| Only DOM and SAX agree | 241 | 83 |
| Only Lamina and DOM agree | 10 | 0 |
| Only Lamina and SAX agree | 2 | 0 |
| Three different results | 13 | 0 |
| Lamina declined the input, both references skipped | 10 | 10 |

A separate [context test](packages/bench/src/contexts.blood) checks incomplete
HTML fragments under several enclosing elements. The generator cuts only at
character boundaries. For each nonempty fragment it compares the fields of
a whole-page scan, a missing selector and a visible target preceded by decoys.
It also requires a closed empty target to stay empty regardless of the suffix.

```sh
blood build bench.fragments.main --release -o .work/fragments
.work/fragments 250000 97
.work/fragments 750000 232477
```

All one million generated cases passed on macOS and Linux. Both machines
also repeated the first 250,000 in development builds and with address and
undefined-behavior sanitizers separately. These cases test Lamina’s field
isolation and trimming. They do not compare a browser’s rendering.

A client relying on a particular version of libxml2 should compare its own
input families before switching. In particular, test text containing a raw
less-than sign and incomplete HTML.

## macOS on Apple silicon

macOS 27.3.1, Apple Clang 21.0, Blood 0.0.25, system libxml2
2.9.13 (`xmlParserVersion` 20913). Measured on 27 December 2026.

| Workload | Bytes | Loops | Lamina µs | DOM µs | SAX µs | DOM / L | SAX / L |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| prose-1 | 180 | 1024 | 0.46 | 6.66 | 3.16 | 14.37 | 6.85 |
| prose-8 | 698 | 358 | 1.97 | 18.81 | 9.70 | 9.55 | 4.93 |
| prose-48 | 3734 | 66 | 12.21 | 79.82 | 47.07 | 6.56 | 3.86 |
| prose-256 | 19854 | 12 | 62.21 | 398.45 | 238.86 | 6.40 | 3.82 |
| prose-1500 | 117886 | 2 | 362.26 | 2320.50 | 1416.30 | 6.40 | 3.87 |
| prose-11500 | 920886 | 1 | 2837.90 | 17692.00 | 10890.52 | 6.25 | 3.84 |
| links-1 | 232 | 1024 | 0.59 | 9.11 | 4.47 | 15.30 | 7.60 |
| links-8 | 771 | 324 | 2.24 | 23.66 | 14.05 | 10.55 | 6.24 |
| links-48 | 3965 | 63 | 11.54 | 104.05 | 68.08 | 9.01 | 5.92 |
| links-256 | 21073 | 11 | 59.96 | 527.79 | 351.49 | 8.81 | 5.89 |
| links-1500 | 125825 | 1 | 331.75 | 3048.83 | 2048.85 | 9.21 | 6.16 |
| links-11500 | 990325 | 1 | 2660.83 | 23311.75 | 15294.60 | 8.73 | 5.72 |
| forms-1 | 246 | 1016 | 0.66 | 8.48 | 4.36 | 12.92 | 6.62 |
| forms-8 | 1226 | 203 | 2.45 | 31.17 | 18.35 | 12.72 | 7.52 |
| forms-48 | 6902 | 36 | 12.25 | 159.57 | 98.92 | 13.05 | 8.04 |
| forms-256 | 36750 | 6 | 64.47 | 841.67 | 514.80 | 13.07 | 8.03 |
| forms-1500 | 216886 | 1 | 376.02 | 4962.10 | 3121.56 | 13.17 | 8.30 |
| forms-11500 | 1679886 | 1 | 2887.31 | 36684.65 | 21980.04 | 12.81 | 7.67 |
| ignored-1 | 345 | 724 | 0.65 | 12.24 | 5.73 | 18.71 | 8.76 |
| ignored-8 | 2018 | 123 | 3.48 | 50.26 | 29.52 | 14.47 | 8.53 |
| ignored-48 | 11616 | 21 | 19.91 | 268.21 | 163.72 | 13.75 | 8.25 |
| ignored-256 | 61692 | 4 | 100.83 | 1410.21 | 857.68 | 14.01 | 8.52 |
| ignored-1500 | 361996 | 1 | 587.02 | 8123.52 | 4945.38 | 13.86 | 8.47 |
| ignored-11500 | 2783496 | 1 | 4399.10 | 62368.17 | 37069.56 | 14.12 | 8.41 |
| mixed-form | 8197 | 30 | 12.81 | 134.67 | 84.99 | 10.58 | 6.67 |

Three further timing passes on the same Mac used the same executable.
The Mac also ran six synthetic download tests during these passes.
Separate background processes and the OS scheduler can affect the measurements.

| Mixed form | Lamina µs | DOM µs | SAX µs | DOM / L | SAX / L |
| --- | ---: | ---: | ---: | ---: | ---: |
| Repeat 1 | 12.71 | 135.87 | 85.65 | 10.70 | 6.72 |
| Repeat 2 | 13.18 | 137.48 | 85.66 | 10.42 | 6.51 |
| Repeat 3 | 12.97 | 135.73 | 86.41 | 10.52 | 6.66 |

## Linux on x86-64

Virtualized Linux, Clang 21.1.8, Blood 0.0.25, Nix libxml2
2.15.4. Both compiler builds used the same standard library vintage
`e480e909`.

| Workload | Bytes | Loops | Lamina µs | DOM µs | SAX µs | DOM / L | SAX / L |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| prose-1 | 180 | 1024 | 0.40 | 3.05 | 1.90 | 7.65 | 4.74 |
| prose-8 | 698 | 358 | 1.74 | 9.47 | 5.39 | 5.47 | 3.09 |
| prose-48 | 3734 | 66 | 9.43 | 43.60 | 24.18 | 4.62 | 2.56 |
| prose-256 | 19854 | 12 | 48.52 | 211.49 | 116.20 | 4.35 | 2.40 |
| prose-1500 | 117886 | 2 | 283.46 | 1204.29 | 661.61 | 4.25 | 2.33 |
| prose-11500 | 920886 | 1 | 2222.39 | 9345.80 | 5162.92 | 4.23 | 2.32 |
| links-1 | 232 | 1024 | 0.52 | 4.49 | 2.76 | 8.65 | 5.32 |
| links-8 | 771 | 324 | 1.95 | 12.24 | 7.28 | 6.26 | 3.72 |
| links-48 | 3965 | 63 | 10.23 | 55.03 | 32.62 | 5.38 | 3.18 |
| links-256 | 21073 | 11 | 52.63 | 267.11 | 161.95 | 5.06 | 3.09 |
| links-1500 | 125825 | 1 | 306.04 | 1536.58 | 932.87 | 5.01 | 3.06 |
| links-11500 | 990325 | 1 | 2398.12 | 12062.55 | 7356.19 | 5.04 | 3.07 |
| forms-1 | 246 | 1016 | 0.60 | 4.28 | 2.69 | 7.25 | 4.52 |
| forms-8 | 1226 | 203 | 2.11 | 17.46 | 10.47 | 8.37 | 5.01 |
| forms-48 | 6902 | 36 | 10.56 | 88.17 | 53.81 | 8.39 | 5.11 |
| forms-256 | 36750 | 6 | 55.68 | 471.57 | 279.39 | 8.54 | 5.12 |
| forms-1500 | 216886 | 1 | 313.58 | 2602.58 | 1626.45 | 8.39 | 5.15 |
| forms-11500 | 1679886 | 1 | 2446.66 | 20280.04 | 12432.38 | 8.37 | 5.10 |
| ignored-1 | 345 | 724 | 0.55 | 5.47 | 3.46 | 9.90 | 6.23 |
| ignored-8 | 2018 | 123 | 2.93 | 30.31 | 15.55 | 10.35 | 5.30 |
| ignored-48 | 11616 | 21 | 16.65 | 142.33 | 77.92 | 8.55 | 4.68 |
| ignored-256 | 61692 | 4 | 89.06 | 714.44 | 412.87 | 8.03 | 4.62 |
| ignored-1500 | 361996 | 1 | 515.91 | 4132.27 | 2416.24 | 8.02 | 4.67 |
| ignored-11500 | 2783496 | 1 | 3993.78 | 31914.65 | 18923.59 | 7.95 | 4.72 |
| mixed-form | 8197 | 30 | 11.03 | 89.46 | 42.58 | 8.03 | 3.80 |

## Peak resident memory

Each measurement launches the same executable with one backend and one
input. The table gives the median of six fresh-process peaks from all six
launch orders, including the program, input and loaded libraries. The driver
converts the native time utility’s bytes on macOS or KiB on Linux to MiB.
These values measure whole-process peaks. On the Mac prose input the two
streaming implementations were within 0.04 MiB of one another.

| Environment | Workload | Lamina MiB | DOM MiB | SAX MiB |
| --- | --- | ---: | ---: | ---: |
| macOS | prose-11500 | 5.67 | 17.80 | 5.63 |
| macOS | links-11500 | 5.00 | 19.59 | 6.48 |
| macOS | forms-11500 | 3.89 | 31.48 | 7.28 |
| macOS | ignored-11500 | 4.91 | 48.03 | 8.64 |
| Linux | prose-11500 | 5.34 | 17.22 | 7.50 |
| Linux | links-11500 | 4.99 | 19.50 | 7.87 |
| Linux | forms-11500 | 4.99 | 33.12 | 8.12 |
| Linux | ignored-11500 | 5.99 | 48.62 | 9.62 |

## Measuring the change since the prototype

The first prototype report gave a median DOM ratio of 7.38× on Mac and
4.15× on Linux. A separate experiment rebuilt both the 0.0.1 prototype
and the 0.1.0 package with the **original** comparison executable from
`e3cb1e6`, its unmodified libxml2 walker and its 24 structured inputs.
Both workspaces used Blood 0.0.25. Only the library package differed.
Both agreed with the walker on every original field before timing.
The original harness predates the match flag. The three-reader test
above covers that field.

In this comparison Lamina used **24.1% less time on Mac** and **19.4%
less on Linux** at the median across inputs. The control walker changed
by −0.1% and +0.0%, respectively, rounded to one decimal place. All 24
inputs had lower paired median times for Lamina on each machine. A first pass before
the four new consumer tests gave 24.6% and 19.4% on the same hosts.
The median DOM ratios with the old harness went from 7.93× to 13.21×
on Mac and from 5.07× to 7.91× on Linux. Dividing two medians can give
a different answer from taking the median of paired changes. Workload,
software and host load matter. Comparing those ratios directly with the single signup
page at the top would mix different inputs and readers.

Each of eight blocks shuffled the inputs and ran both binaries consecutively
per input, with each binary going first in four of the eight blocks. Each binary
took twelve rounds alternating which reader went first. For the time change,
divide the new median cost by the old one within each pair, take the median
of eight such ratios per input, then the median across inputs. For historical
DOM ratios use the ratio of the two readers’ medians across the eight
processes per input and take the median across inputs.

## Blood and reader changes

To isolate the upgrade, we ran the previous and revised readers on each
of Blood 0.0.23 and 0.0.25. We kept both reference readers, the Nix package
set and the input generator fixed. The paired changes below use the median
across the 25 workloads, including the signup page. Negative means less
elapsed time. The compiler comparison includes the standard library,
optimizations and linker settings shipped with each toolchain.

| Change, holding the other factor fixed | Mac | Linux |
| --- | ---: | ---: |
| 0.0.23 → 0.0.25 on previous reader | −9.1% | −10.4% |
| 0.0.23 → 0.0.25 on revised reader | −22.6% | −30.0% |
| Previous → revised reader on 0.0.23 | +10.3% | −5.5% |
| Previous → revised reader on 0.0.25 | −7.7% | −23.1% |
| Previous on 0.0.23 → revised on 0.0.25 | −18.5% | −31.5% |

The revised reader keeps tag names as byte ranges into the document and
classifies each opening tag once. It skips work for empty attribute lists
and already satisfied form flags. On 0.0.25 these changes reduced time on
20 of 25 Mac inputs and all 25 Linux inputs. Five Mac link-heavy cases took
0.9–3.6% longer in this pass. The combined change reduced time on all 25
inputs on both hosts. The two libxml2 controls moved by at most 0.6% at
the median across workloads. The reader and compiler effects interact.
Adding the percentages would be misleading.

To repeat this comparison, start with the packages in `6f2c8b2` and
`22ae337`. For each set, take the build environment and workspace from
`6f2c8b2` for 0.0.23 and `ff12b35` for 0.0.25. Use fresh home and cache
directories. Check the release tests and build `bench.main` for each.
For each workload, run eight blocks of four builds in a balanced order.
Each build goes in each position twice. Each ordered pair appears in
adjacent positions twice. Each process runs the field checks and twelve
rounds as above. Take the median time per extraction per process, divide
the two process medians in the same block, then take medians first across
blocks and then across workloads. The private timing kit includes the
scripts, raw 19,200 rows and individual results.

A second check built `ff12b35` under a separate namespace and compared
it with `22ae337` on Blood 0.0.25. On both platforms all 1,000,000
generated inputs agreed on acceptance, match status, form flags, image
source, and each item’s source and value in order. The generator varied
selector combinations, mixed-case and non-ASCII names, repeated
attributes, nesting and truncation at UTF-8 boundaries. The same builds
also agreed on a separate 25,000 examples in development, release and
both sanitizer modes. Agreement with the previous version can miss a
shared bug. The libxml2 and independent contract tests remain important.
