# HTML field extraction benchmarks

The 0.1.0 candidate reads an 8,197-byte workshop signup page in **14.67 µs**
on Apple silicon and **14.70 µs** on an x86-64 Linux guest. On the Mac the
libxml2 tree and streaming readers took 135.68 µs and 86.44 µs. A second
Mac run put all three within 2% of those times.

This measures a specific job. All three collectors return text and hrefs in
order, the selected image, two form flags and whether the requested subtree
was found. Their parsing and recovery rules differ. Lamina can end its scan
once the selected element closes. It has no document tree, scripting, layout
or general selector engine. These results tell us little about whole browser
workloads, network throughput or end-to-end application latency.

## Reproduce the comparison

These numbers use the source at revision `0a230fb`. The source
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
python3 -B benchmark.py .work/bench-sax --variants 4096 --literal 2048 --audit --rounds 12 --memory
```

Use `--rounds 0` without `--memory` to run only correctness checks. Add
`--variants 0 --literal 0` and omit `--audit` for the shorter timing run.
The generator, input lengths, loop counts and paired medians are in
[benchmark.py](benchmark.py). The comparisons use only synthetic, local
data. There are no website requests.

## How to read the numbers

- [Lamina](packages/lamina) runs `select` on an in-memory UTF-8 string.
  The [DOM collector](packages/bench/src/main.blood) calls
  `htmlReadMemory`, then walks the tree with libxml2’s reader API.
  The [SAX collector](packages/bench/sax.c) receives 64 KiB chunks through
  the HTML push parser and retains owned values in C. Both references use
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

A client relying on a particular version of libxml2 should compare its own
input families before switching. In particular, test text containing a raw
less-than sign and incomplete HTML.

## macOS on Apple silicon

macOS 27.3.1, Apple Clang 21.0, Blood 0.0.23 `d1b78d0b`, system libxml2
2.9.13 (`xmlParserVersion` 20913). First run on 27 December 2026.

| Workload | Bytes | Loops | Lamina µs | DOM µs | SAX µs | DOM / L | SAX / L |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| prose-1 | 180 | 1024 | 0.55 | 6.87 | 3.30 | 12.49 | 6.01 |
| prose-8 | 698 | 358 | 2.60 | 19.39 | 10.26 | 7.54 | 3.96 |
| prose-48 | 3734 | 66 | 13.95 | 79.95 | 49.57 | 5.74 | 3.56 |
| prose-256 | 19854 | 12 | 73.86 | 395.98 | 252.75 | 5.39 | 3.44 |
| prose-1500 | 117886 | 2 | 428.66 | 2277.73 | 1472.09 | 5.32 | 3.44 |
| prose-11500 | 920886 | 1 | 3200.94 | 17565.52 | 11349.29 | 5.45 | 3.58 |
| links-1 | 232 | 1024 | 0.69 | 9.25 | 4.64 | 13.28 | 6.63 |
| links-8 | 771 | 324 | 2.60 | 24.05 | 14.37 | 9.29 | 5.51 |
| links-48 | 3965 | 63 | 14.12 | 106.20 | 71.79 | 7.54 | 5.07 |
| links-256 | 21073 | 11 | 69.03 | 521.32 | 365.89 | 7.57 | 5.29 |
| links-1500 | 125825 | 1 | 391.48 | 3006.04 | 2103.48 | 7.64 | 5.37 |
| links-11500 | 990325 | 1 | 3142.00 | 23052.29 | 15713.48 | 7.35 | 4.97 |
| forms-1 | 246 | 1016 | 0.79 | 8.84 | 4.45 | 11.16 | 5.66 |
| forms-8 | 1226 | 203 | 3.64 | 31.95 | 18.37 | 8.79 | 5.05 |
| forms-48 | 6902 | 36 | 19.05 | 159.62 | 97.88 | 8.38 | 5.14 |
| forms-256 | 36750 | 6 | 99.00 | 844.00 | 518.39 | 8.48 | 5.21 |
| forms-1500 | 216886 | 1 | 583.88 | 4729.69 | 2984.71 | 8.15 | 5.13 |
| forms-11500 | 1679886 | 1 | 4448.69 | 36327.12 | 22145.50 | 8.20 | 5.00 |
| ignored-1 | 345 | 724 | 0.77 | 12.45 | 5.76 | 16.06 | 7.51 |
| ignored-8 | 2018 | 123 | 4.20 | 51.08 | 29.38 | 12.18 | 7.00 |
| ignored-48 | 11616 | 21 | 24.21 | 274.01 | 163.92 | 11.29 | 6.79 |
| ignored-256 | 61692 | 4 | 128.51 | 1406.24 | 859.52 | 10.96 | 6.71 |
| ignored-1500 | 361996 | 1 | 738.58 | 8131.40 | 4988.96 | 11.14 | 6.83 |
| ignored-11500 | 2783496 | 1 | 5518.42 | 62450.21 | 37121.88 | 11.29 | 6.73 |
| mixed-form | 8197 | 30 | 14.67 | 135.68 | 86.44 | 9.26 | 5.89 |

The shorter repeat measured the mixed form at 14.82 µs, 135.89 µs and
86.29 µs respectively, with paired ratios of 9.15 and 5.82.

## Linux on x86-64

Virtualized Linux, Clang 21.1.8, Blood 0.0.23 `304e45c1`, Nix libxml2
2.15.4. Both compiler builds used the same standard library vintage
`ce5d0f30`.

| Workload | Bytes | Loops | Lamina µs | DOM µs | SAX µs | DOM / L | SAX / L |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| prose-1 | 180 | 1024 | 0.56 | 3.04 | 1.97 | 5.46 | 3.54 |
| prose-8 | 698 | 358 | 2.55 | 9.46 | 5.77 | 3.73 | 2.25 |
| prose-48 | 3734 | 66 | 13.93 | 43.91 | 27.07 | 3.16 | 1.93 |
| prose-256 | 19854 | 12 | 71.28 | 216.48 | 133.42 | 3.01 | 1.86 |
| prose-1500 | 117886 | 2 | 421.45 | 1243.49 | 750.15 | 2.94 | 1.79 |
| prose-11500 | 920886 | 1 | 3259.86 | 10071.77 | 5873.50 | 3.13 | 1.81 |
| links-1 | 232 | 1024 | 0.72 | 4.63 | 2.77 | 6.48 | 3.87 |
| links-8 | 771 | 324 | 2.79 | 12.64 | 7.83 | 4.54 | 2.82 |
| links-48 | 3965 | 63 | 14.49 | 56.26 | 36.56 | 3.89 | 2.51 |
| links-256 | 21073 | 11 | 74.91 | 268.55 | 176.99 | 3.59 | 2.37 |
| links-1500 | 125825 | 1 | 430.84 | 1552.11 | 1008.45 | 3.60 | 2.33 |
| links-11500 | 990325 | 1 | 3345.99 | 11957.45 | 7870.81 | 3.58 | 2.37 |
| forms-1 | 246 | 1016 | 0.83 | 4.53 | 2.83 | 5.46 | 3.39 |
| forms-8 | 1226 | 203 | 3.70 | 18.27 | 10.63 | 4.91 | 2.86 |
| forms-48 | 6902 | 36 | 19.78 | 90.54 | 55.79 | 4.59 | 2.81 |
| forms-256 | 36750 | 6 | 104.97 | 460.20 | 283.83 | 4.41 | 2.71 |
| forms-1500 | 216886 | 1 | 614.68 | 2773.67 | 1682.27 | 4.47 | 2.70 |
| forms-11500 | 1679886 | 1 | 4736.26 | 20800.91 | 12626.33 | 4.39 | 2.67 |
| ignored-1 | 345 | 724 | 0.81 | 5.69 | 3.52 | 7.04 | 4.41 |
| ignored-8 | 2018 | 123 | 4.40 | 30.54 | 15.58 | 7.00 | 3.54 |
| ignored-48 | 11616 | 21 | 25.88 | 147.55 | 81.36 | 5.69 | 3.15 |
| ignored-256 | 61692 | 4 | 136.35 | 742.35 | 426.46 | 5.46 | 3.13 |
| ignored-1500 | 361996 | 1 | 793.14 | 4197.34 | 2484.36 | 5.31 | 3.16 |
| ignored-11500 | 2783496 | 1 | 6040.74 | 32881.12 | 19119.61 | 5.36 | 3.16 |
| mixed-form | 8197 | 30 | 14.70 | 89.50 | 44.80 | 6.07 | 3.03 |

## Peak resident memory

Each measurement launches the same executable with one backend and one
input. The table gives the median of six fresh-process peaks from all six
launch orders, including the program, input and loaded libraries. The driver
converts the native time utility’s bytes on macOS or KiB on Linux to MiB.
This is a process high-water mark. SAX used less memory than Lamina on
the Mac prose sample.

| Environment | Workload | Lamina MiB | DOM MiB | SAX MiB |
| --- | --- | ---: | ---: | ---: |
| macOS | prose-11500 | 5.69 | 17.81 | 4.33 |
| macOS | links-11500 | 5.02 | 19.61 | 5.69 |
| macOS | forms-11500 | 3.91 | 31.50 | 7.05 |
| macOS | ignored-11500 | 4.92 | 48.06 | 8.41 |
| Linux | prose-11500 | 5.34 | 17.27 | 7.84 |
| Linux | links-11500 | 4.99 | 19.59 | 7.96 |
| Linux | forms-11500 | 4.99 | 33.21 | 8.09 |
| Linux | ignored-11500 | 5.99 | 48.71 | 9.59 |
