# HTML field extraction benchmarks

On an 8,197-byte workshop signup page, Lamina 0.1.0 took **16.14 µs** on
Apple silicon and **14.59 µs** on an x86-64 Linux guest. On the Mac the
libxml2 tree and streaming readers took 144.58 µs and 91.44 µs. The paired
speed ratios were **9.02×** and **5.74×** on macOS and **6.04×** and
**2.87×** on Linux.

This measures a specific job. All three collectors return text and hrefs in
order, the selected image, two form flags and whether the requested subtree
was found. Their parsing and recovery rules differ. Lamina can end its scan
once the selected element closes. It has no document tree, scripting, layout
or general selector engine. These results tell us little about whole browser
workloads, network throughput or end-to-end application latency.

## Reproduce the comparison

These numbers use the source at revision `ad29d79`. The source
archive contains the library and example. The comparison lives here in the
development repository. The default shell includes headers for libxml2
and the native time utility. On macOS, install the Xcode command line tools.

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

macOS 27.3.1, Apple Clang 21.0, Blood 0.0.23 `d1b78d0b`, system libxml2
2.9.13 (`xmlParserVersion` 20913). First run on 27 December 2026.

| Workload | Bytes | Loops | Lamina µs | DOM µs | SAX µs | DOM / L | SAX / L |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| prose-1 | 180 | 1024 | 0.59 | 7.20 | 3.28 | 12.19 | 5.60 |
| prose-8 | 698 | 358 | 2.82 | 20.78 | 11.41 | 7.33 | 4.05 |
| prose-48 | 3734 | 66 | 15.15 | 87.42 | 50.44 | 5.73 | 3.37 |
| prose-256 | 19854 | 12 | 76.46 | 419.35 | 253.12 | 5.53 | 3.31 |
| prose-1500 | 117886 | 2 | 433.09 | 2419.86 | 1478.29 | 5.59 | 3.41 |
| prose-11500 | 920886 | 1 | 3292.54 | 18131.56 | 11196.79 | 5.54 | 3.40 |
| links-1 | 232 | 1024 | 0.72 | 9.52 | 4.70 | 13.32 | 6.58 |
| links-8 | 771 | 324 | 2.77 | 24.62 | 14.54 | 8.89 | 5.28 |
| links-48 | 3965 | 63 | 14.72 | 115.39 | 77.95 | 7.85 | 5.29 |
| links-256 | 21073 | 11 | 75.12 | 558.59 | 370.05 | 7.49 | 4.92 |
| links-1500 | 125825 | 1 | 437.75 | 3207.19 | 2167.62 | 7.45 | 4.96 |
| links-11500 | 990325 | 1 | 3651.62 | 28213.83 | 17229.06 | 7.48 | 4.71 |
| forms-1 | 246 | 1016 | 0.83 | 9.20 | 4.69 | 11.07 | 5.64 |
| forms-8 | 1226 | 203 | 3.76 | 33.03 | 19.21 | 8.76 | 5.09 |
| forms-48 | 6902 | 36 | 20.72 | 168.71 | 102.82 | 8.17 | 4.98 |
| forms-256 | 36750 | 6 | 109.97 | 896.93 | 551.49 | 8.12 | 4.94 |
| forms-1500 | 216886 | 1 | 637.96 | 5168.54 | 3168.12 | 8.22 | 4.97 |
| forms-11500 | 1679886 | 1 | 4820.60 | 40755.46 | 24058.29 | 8.45 | 5.01 |
| ignored-1 | 345 | 724 | 0.82 | 13.27 | 6.04 | 16.19 | 7.35 |
| ignored-8 | 2018 | 123 | 4.52 | 53.71 | 30.65 | 11.94 | 6.79 |
| ignored-48 | 11616 | 21 | 25.32 | 308.05 | 179.73 | 11.85 | 6.84 |
| ignored-256 | 61692 | 4 | 135.55 | 1520.88 | 892.44 | 11.20 | 6.60 |
| ignored-1500 | 361996 | 1 | 805.79 | 10433.29 | 6095.10 | 13.31 | 6.64 |
| ignored-11500 | 2783496 | 1 | 5847.27 | 66548.40 | 38813.31 | 11.26 | 6.61 |
| mixed-form | 8197 | 30 | 16.14 | 144.58 | 91.44 | 9.02 | 5.74 |

Three further timing passes on the same Mac used the same executable.
All the Mac runs shared the machine with other processes, including two
lightweight endurance tests. A small end-to-end transfer suite ran during
the first three passes. The last pass followed those checks.

| Mixed form | Lamina µs | DOM µs | SAX µs | DOM / L | SAX / L |
| --- | ---: | ---: | ---: | ---: | ---: |
| Repeat 1 | 15.41 | 139.85 | 87.75 | 9.08 | 5.65 |
| Repeat 2 | 16.02 | 144.76 | 91.09 | 9.08 | 5.70 |
| Repeat 3 | 15.48 | 138.43 | 87.50 | 8.91 | 5.69 |

## Linux on x86-64

Virtualized Linux, Clang 21.1.8, Blood 0.0.23 `304e45c1`, Nix libxml2
2.15.4. Both compiler builds used the same standard library vintage
`ce5d0f30`.

| Workload | Bytes | Loops | Lamina µs | DOM µs | SAX µs | DOM / L | SAX / L |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| prose-1 | 180 | 1024 | 0.57 | 3.03 | 1.93 | 5.37 | 3.40 |
| prose-8 | 698 | 358 | 2.52 | 9.09 | 5.35 | 3.60 | 2.13 |
| prose-48 | 3734 | 66 | 13.80 | 43.11 | 23.65 | 3.09 | 1.71 |
| prose-256 | 19854 | 12 | 70.82 | 209.86 | 116.82 | 2.97 | 1.65 |
| prose-1500 | 117886 | 2 | 413.44 | 1196.82 | 650.21 | 2.89 | 1.58 |
| prose-11500 | 920886 | 1 | 3169.45 | 9170.76 | 5022.20 | 2.89 | 1.59 |
| links-1 | 232 | 1024 | 0.73 | 4.55 | 2.69 | 6.30 | 3.72 |
| links-8 | 771 | 324 | 2.77 | 12.29 | 7.39 | 4.43 | 2.68 |
| links-48 | 3965 | 63 | 14.42 | 54.89 | 32.39 | 3.81 | 2.25 |
| links-256 | 21073 | 11 | 73.59 | 260.04 | 159.26 | 3.53 | 2.16 |
| links-1500 | 125825 | 1 | 428.06 | 1491.14 | 913.92 | 3.49 | 2.14 |
| links-11500 | 990325 | 1 | 3274.10 | 11534.29 | 7123.77 | 3.53 | 2.17 |
| forms-1 | 246 | 1016 | 0.82 | 4.41 | 2.73 | 5.34 | 3.32 |
| forms-8 | 1226 | 203 | 3.68 | 17.24 | 10.29 | 4.71 | 2.79 |
| forms-48 | 6902 | 36 | 19.62 | 86.75 | 53.17 | 4.43 | 2.70 |
| forms-256 | 36750 | 6 | 104.40 | 455.24 | 274.39 | 4.33 | 2.62 |
| forms-1500 | 216886 | 1 | 601.87 | 2654.09 | 1595.74 | 4.40 | 2.63 |
| forms-11500 | 1679886 | 1 | 4593.68 | 20204.88 | 12259.47 | 4.38 | 2.67 |
| ignored-1 | 345 | 724 | 0.80 | 5.44 | 3.43 | 6.78 | 4.27 |
| ignored-8 | 2018 | 123 | 4.46 | 29.76 | 15.33 | 6.66 | 3.43 |
| ignored-48 | 11616 | 21 | 24.83 | 142.01 | 78.93 | 5.72 | 3.17 |
| ignored-256 | 61692 | 4 | 134.24 | 713.77 | 410.13 | 5.34 | 3.04 |
| ignored-1500 | 361996 | 1 | 769.14 | 4058.97 | 2386.57 | 5.27 | 3.09 |
| ignored-11500 | 2783496 | 1 | 5981.96 | 31237.04 | 18304.50 | 5.23 | 3.07 |
| mixed-form | 8197 | 30 | 14.59 | 88.26 | 41.98 | 6.04 | 2.87 |

## Peak resident memory

Each measurement launches the same executable with one backend and one
input. The table gives the median of six fresh-process peaks from all six
launch orders, including the program, input and loaded libraries. The driver
converts the native time utility’s bytes on macOS or KiB on Linux to MiB.
These values measure whole-process peaks. On the Mac prose input the two
streaming implementations were within 0.05 MiB of one another.

| Environment | Workload | Lamina MiB | DOM MiB | SAX MiB |
| --- | --- | ---: | ---: | ---: |
| macOS | prose-11500 | 5.69 | 17.81 | 5.64 |
| macOS | links-11500 | 5.02 | 19.61 | 6.47 |
| macOS | forms-11500 | 3.91 | 31.51 | 7.28 |
| macOS | ignored-11500 | 4.92 | 48.05 | 8.58 |
| Linux | prose-11500 | 5.34 | 17.33 | 7.59 |
| Linux | links-11500 | 4.99 | 19.59 | 7.96 |
| Linux | forms-11500 | 4.99 | 33.21 | 8.21 |
| Linux | ignored-11500 | 5.99 | 48.71 | 9.71 |

## Measuring the change since the prototype

The first prototype report gave a median DOM ratio of 7.38× on Mac and
4.15× on Linux. A separate experiment rebuilt both the 0.0.1 prototype
and the 0.1.0 package with the **original** comparison executable from
`e3cb1e6`, its unmodified libxml2 walker and its 24 structured inputs.
Only the library package differed between the two builds. Both agreed with
the walker on every original field before timing. The original harness
predates the match flag and the three-reader test above covers that field.

In this rerun each extraction took **12.4% less time on Mac** and **6.9%
less on Linux** at the median across inputs. The control walker changed
by −0.6% and −0.4%, respectively. All 24 inputs had lower paired median
times for Lamina on each machine. Some individual changes are small enough
to be noise. The median DOM ratios with the old harness went from 8.43×
to 9.82× on Mac and from 4.12× to 4.55× on Linux. Workload, software and
host load matter. Comparing those ratios directly with the single signup
page at the top would mix different inputs and readers.

Each of eight blocks shuffled the inputs and ran both binaries consecutively
per input, with each binary going first in four of the eight blocks. Each binary
took twelve rounds alternating which reader went first. For the time change,
divide the new median cost by the old one within each pair, take the median
of eight such ratios per input, then the median across inputs. For historical
DOM ratios use the ratio of the two readers’ medians across the eight
processes per input and take the median across inputs.
