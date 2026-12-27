# HTML field extraction benchmarks

On an 8,197-byte workshop signup page, Lamina 0.1.0 took **13.65 µs** on
Apple silicon and **11.96 µs** on an x86-64 Linux guest. On the Mac the
libxml2 tree and streaming readers took 134.79 µs and 85.37 µs. The paired
speed ratios were **9.96×** and **6.31×** on macOS and **7.40×** and
**3.51×** on Linux.

This measures a specific job. All three collectors return text and hrefs in
order, the selected image, two form flags and whether the requested subtree
was found. Their parsing and recovery rules differ. Lamina can end its scan
once the selected element closes. It has no document tree, scripting, layout
or general selector engine. These results tell us little about whole browser
workloads, network throughput or end-to-end application latency.

## Reproduce the comparison

The Mac tables use revision `4b66b9d`. Linux and the paired comparisons
use the final candidate at `00361c6`. Only the API guide and regression
tests changed between them. The archive contains the library and example. The comparison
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
| All three agree | 711 | 894 |
| Only DOM and SAX agree | 241 | 83 |
| Only Lamina and DOM agree | 10 | 0 |
| Only Lamina and SAX agree | 2 | 0 |
| Three different results | 13 | 0 |
| Lamina declined the input, both references skipped | 9 | 9 |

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
| prose-1 | 180 | 1024 | 0.48 | 6.85 | 3.15 | 14.44 | 6.63 |
| prose-8 | 698 | 358 | 2.04 | 18.72 | 9.96 | 9.22 | 4.91 |
| prose-48 | 3734 | 66 | 11.31 | 79.99 | 48.48 | 7.07 | 4.28 |
| prose-256 | 19854 | 12 | 56.81 | 397.55 | 241.59 | 7.01 | 4.26 |
| prose-1500 | 117886 | 2 | 320.25 | 2287.59 | 1404.40 | 7.16 | 4.37 |
| prose-11500 | 920886 | 1 | 2469.54 | 17465.83 | 10833.77 | 7.06 | 4.39 |
| links-1 | 232 | 1024 | 0.60 | 9.02 | 4.47 | 14.97 | 7.39 |
| links-8 | 771 | 324 | 2.29 | 23.37 | 14.00 | 10.23 | 6.14 |
| links-48 | 3965 | 63 | 12.22 | 103.25 | 68.79 | 8.50 | 5.60 |
| links-256 | 21073 | 11 | 64.51 | 522.81 | 354.71 | 8.14 | 5.51 |
| links-1500 | 125825 | 1 | 364.17 | 3029.73 | 2041.23 | 8.39 | 5.64 |
| links-11500 | 990325 | 1 | 2752.08 | 23248.77 | 15270.77 | 8.47 | 5.60 |
| forms-1 | 246 | 1016 | 0.66 | 8.55 | 4.44 | 13.03 | 6.78 |
| forms-8 | 1226 | 203 | 2.57 | 30.65 | 18.26 | 11.93 | 7.11 |
| forms-48 | 6902 | 36 | 13.00 | 160.56 | 98.16 | 12.42 | 7.53 |
| forms-256 | 36750 | 6 | 66.99 | 833.11 | 514.31 | 12.45 | 7.67 |
| forms-1500 | 216886 | 1 | 383.52 | 4772.29 | 2972.65 | 12.46 | 7.75 |
| forms-11500 | 1679886 | 1 | 2941.63 | 36364.25 | 21888.50 | 12.50 | 7.47 |
| ignored-1 | 345 | 724 | 0.66 | 11.99 | 5.73 | 18.18 | 8.67 |
| ignored-8 | 2018 | 123 | 3.72 | 50.90 | 29.59 | 13.70 | 7.98 |
| ignored-48 | 11616 | 21 | 19.65 | 267.99 | 165.30 | 13.61 | 8.41 |
| ignored-256 | 61692 | 4 | 103.16 | 1396.96 | 866.89 | 13.53 | 8.43 |
| ignored-1500 | 361996 | 1 | 596.46 | 8086.50 | 4997.42 | 13.53 | 8.39 |
| ignored-11500 | 2783496 | 1 | 4552.12 | 62075.38 | 37172.75 | 13.57 | 8.15 |
| mixed-form | 8197 | 30 | 13.65 | 134.79 | 85.37 | 9.96 | 6.31 |

Three further timing passes on the same Mac used the same executable.
Five paced synthetic download runs were active during these passes.
Separate background processes and the OS scheduler can affect the measurements.

| Mixed form | Lamina µs | DOM µs | SAX µs | DOM / L | SAX / L |
| --- | ---: | ---: | ---: | ---: | ---: |
| Repeat 1 | 13.63 | 134.41 | 84.99 | 9.86 | 6.24 |
| Repeat 2 | 13.31 | 135.74 | 85.70 | 10.26 | 6.44 |
| Repeat 3 | 13.35 | 137.15 | 86.28 | 10.31 | 6.44 |

## Linux on x86-64

Virtualized Linux, Clang 21.1.8, Blood 0.0.25, Nix libxml2
2.15.4. Both compiler builds used the same standard library vintage
`e480e909`.

| Workload | Bytes | Loops | Lamina µs | DOM µs | SAX µs | DOM / L | SAX / L |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| prose-1 | 180 | 1024 | 0.42 | 3.02 | 1.91 | 7.34 | 4.61 |
| prose-8 | 698 | 358 | 1.74 | 9.23 | 5.44 | 5.28 | 3.12 |
| prose-48 | 3734 | 66 | 9.41 | 43.47 | 24.03 | 4.61 | 2.57 |
| prose-256 | 19854 | 12 | 47.32 | 210.42 | 118.01 | 4.44 | 2.50 |
| prose-1500 | 117886 | 2 | 280.83 | 1200.36 | 661.11 | 4.30 | 2.36 |
| prose-11500 | 920886 | 1 | 2193.62 | 9156.08 | 5055.92 | 4.16 | 2.31 |
| links-1 | 232 | 1024 | 0.54 | 4.52 | 2.70 | 8.37 | 4.94 |
| links-8 | 771 | 324 | 2.06 | 12.22 | 7.37 | 5.94 | 3.57 |
| links-48 | 3965 | 63 | 10.84 | 55.20 | 32.72 | 5.11 | 3.03 |
| links-256 | 21073 | 11 | 54.78 | 260.30 | 157.20 | 4.77 | 2.89 |
| links-1500 | 125825 | 1 | 320.77 | 1486.80 | 900.78 | 4.63 | 2.81 |
| links-11500 | 990325 | 1 | 2468.33 | 11449.36 | 6985.99 | 4.65 | 2.82 |
| forms-1 | 246 | 1016 | 0.62 | 4.24 | 2.72 | 6.82 | 4.36 |
| forms-8 | 1226 | 203 | 2.27 | 17.24 | 10.14 | 7.60 | 4.46 |
| forms-48 | 6902 | 36 | 11.44 | 87.54 | 51.75 | 7.69 | 4.53 |
| forms-256 | 36750 | 6 | 59.81 | 447.81 | 266.98 | 7.51 | 4.46 |
| forms-1500 | 216886 | 1 | 344.63 | 2619.66 | 1584.31 | 7.58 | 4.57 |
| forms-11500 | 1679886 | 1 | 2673.74 | 20463.88 | 12222.74 | 7.69 | 4.58 |
| ignored-1 | 345 | 724 | 0.58 | 5.49 | 3.46 | 9.38 | 5.96 |
| ignored-8 | 2018 | 123 | 3.03 | 29.76 | 15.25 | 9.88 | 5.02 |
| ignored-48 | 11616 | 21 | 16.86 | 143.98 | 79.10 | 8.48 | 4.68 |
| ignored-256 | 61692 | 4 | 90.38 | 715.82 | 411.99 | 7.93 | 4.56 |
| ignored-1500 | 361996 | 1 | 516.68 | 4004.58 | 2359.06 | 7.76 | 4.58 |
| ignored-11500 | 2783496 | 1 | 3994.82 | 31792.70 | 19238.97 | 7.96 | 4.83 |
| mixed-form | 8197 | 30 | 11.96 | 88.31 | 41.63 | 7.40 | 3.51 |

## Peak resident memory

Each measurement launches the same executable with one backend and one
input. The table gives the median of six fresh-process peaks from all six
launch orders, including the program, input and loaded libraries. The driver
converts the native time utility’s bytes on macOS or KiB on Linux to MiB.
These values measure whole-process peaks. On the Mac prose input the two
streaming implementations were within 0.08 MiB of one another.

| Environment | Workload | Lamina MiB | DOM MiB | SAX MiB |
| --- | --- | ---: | ---: | ---: |
| macOS | prose-11500 | 5.69 | 17.80 | 5.61 |
| macOS | links-11500 | 5.02 | 19.59 | 6.47 |
| macOS | forms-11500 | 3.91 | 31.48 | 7.26 |
| macOS | ignored-11500 | 4.92 | 48.05 | 8.62 |
| Linux | prose-11500 | 5.34 | 17.23 | 7.50 |
| Linux | links-11500 | 4.99 | 19.50 | 7.88 |
| Linux | forms-11500 | 4.99 | 33.13 | 8.12 |
| Linux | ignored-11500 | 5.99 | 48.50 | 9.62 |

## Measuring the change since the prototype

The first prototype report gave a median DOM ratio of 7.38× on Mac and
4.15× on Linux. A separate experiment rebuilt both the 0.0.1 prototype
and the 0.1.0 package with the **original** comparison executable from
`e3cb1e6`, its unmodified libxml2 walker and its 24 structured inputs.
Both workspaces used Blood 0.0.25. Only the library package differed.
Both agreed with the walker on every original field before timing.
The original harness predates the match flag. The three-reader test
above covers that field.

In this comparison Lamina used **20.7% less time on Mac** and **17.9%
less on Linux** at the median across inputs. The control walker changed
by −0.5% and +0.0%, respectively, rounded to one decimal place. All 24
inputs had lower paired median times for Lamina on each machine.
The median DOM ratios with the old harness went from 8.03× to 12.85×
on Mac and from 5.08× to 7.70× on Linux. Dividing two medians can give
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
| 0.0.23 → 0.0.25 on previous reader | −8.7% | −8.5% |
| 0.0.23 → 0.0.25 on revised reader | −27.0% | −28.2% |
| Previous → revised reader on 0.0.23 | +12.8% | +0.3% |
| Previous → revised reader on 0.0.25 | −7.7% | −23.4% |
| Previous on 0.0.23 → revised on 0.0.25 | −18.5% | −30.5% |

The revised reader keeps tag names as byte ranges into the document,
skips work for empty attribute lists and already satisfied form flags,
and handles omitted paragraph and list-item ends. On 0.0.25, the revised
reader took less time on all 25 workloads on both hosts. The two libxml2
controls moved by at most 1.2% at the median across workloads. The reader
and compiler effects interact. Adding the percentages would be misleading.

To repeat this comparison, start with the packages in `6f2c8b2` and
`00361c6`. For each set, take the build environment and workspace from
`6f2c8b2` for 0.0.23 and `ff12b35` for 0.0.25. Use fresh home and cache
directories. Check the release tests and build `bench.main` for each.
For each workload, run eight blocks of four builds in a balanced order.
Each build goes in each position twice. Each ordered pair appears in
adjacent positions twice. Each process runs the field checks and twelve
rounds as above. Take the median time per extraction per process, divide
the two process medians in the same block, then take medians first across
blocks and then across workloads. The private timing kit includes the
scripts, raw 19,200 rows and individual results.

## Cost and correctness of omitted ends

To measure the cost of the new rules alone we paired `82eef67` with
`00361c6` on Blood 0.0.25. We kept both reference readers, build settings
and the same 25 ordinary workloads fixed. Each reader went first in four of
eight shuffled blocks per input, with twelve rounds per process. Using the
same paired medians as above, the correction added **2.6% on Mac** and
**5.6% on Linux**. The unchanged DOM and SAX controls shifted by at most
0.4% at the median. On the signup form alone the change was +5.8% on
Mac and +6.7% on Linux. These samples cover parsing and field extraction.
They exclude transfers and application work.

The [omitted-end tests](packages/lamina/src/omitted_tests.blood) check
the selection, skip, form and depth rules. The previous reader failed
16 of the 100 final library tests and one of six consumer tests. A
temporary version with only the scope checks on explicit closes disabled
failed three tests, including two that expose a hidden password field.

A paired generator compared the earlier reader on explicitly closed
siblings with the revised reader on the corresponding omitted ends. Each
document must be accepted. Both sides must agree on every field and the
source, value and order of each item. On each host 1,000,000 pairs passed
with seed 149281. A further 25,000 pairs with seed 6113423 passed in
development, release and both sanitizer modes. Using the earlier reader
on both sides failed on the second example of the latter sequence.
These are the same inputs on both machines. This checks equivalence under
a specific change in markup. A bug common to both readers could still pass.
