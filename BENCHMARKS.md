# HTML field extraction benchmarks

On an 8,197-byte workshop signup page, Lamina 0.1.0 took **13.59 µs** on
Apple silicon and **11.52 µs** on an x86-64 Linux guest in the first
run. The libxml2 streaming reader took 91.80 µs and 42.51 µs on those
machines. The median ratios of streaming time to Lamina time were
**6.80×** and **3.73×**. In three more Mac runs the ratios ranged from
**6.60× to 6.82×**.

This measures a specific job. All three collectors return text and hrefs in
order, the selected image, two form flags and whether the requested subtree
was found. Their parsing and recovery rules differ. Lamina can end its scan
once the selected element closes. It has no document tree, scripting, layout
or general selector engine. These results tell us little about whole browser
workloads, network throughput or end-to-end application latency.

## Reproduce the comparison

Both systems used the same exported revision `a1d0b72` with the compact
name table. The timing runs used Blood 0.0.25. To repeat that setup,
check out `a1d0b72` in a separate clone before running the commands
below. The current checkout pins Blood 0.0.28 and includes newer
reader changes. Record new results separately.

Run the comparison from the development checkout. The source archive
contains the library, playground and article example only. Install the
libxml2 headers and the native `time` utility, or use the default Nix
environment. On macOS, install the Xcode command line tools and set
`CPATH` to `$(xcrun --show-sdk-path)/usr/include/libxml2` if Clang
cannot find the headers.

```sh
export BLOOD_NO_VERDICT_CACHE=1 BLOOD_OFFLINE=1
blood --version
cc --version
blood test packages/bench
python3 -B -m unittest packages/bench/test_benchmark.py
mkdir -p .work
blood build bench.main --release -o .work/bench-sax
python3 -B benchmark.py .work/bench-sax --variants 4096 --literal 2048 --audit --rounds 12 --name-probes --memory --records .work/trials.csv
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
  hand-structured example. In these 25 pages the only named references
  are `&amp;` and `&nbsp;`, both handled by direct comparisons.
- With `--name-probes`, two more pages put 1,470 references in link
  destinations and the same 1,470 in link text. `names-short` cycles the
  six direct spellings. `names-table` cycles the other 245 names shared
  by all three readers on both machines. The longer spellings add bytes.
  Compare each reader on the same row. The time difference between rows
  includes those extra bytes and the different output strings.
- The two machines have different compilers, operating systems, libxml2
  versions and scheduling conditions. Compare implementations within one
  run. These figures are observations, with no speed guarantee.

## Correctness before timing

Both machines agreed across **4,096 generated layouts**, the **61** splits
of multibyte text, references, tags and comments at a 64 KiB boundary, the
24 scaling inputs, mixed form and both name probes. All 2,125 complete HTML names,
including 93 two-scalar values, matched Python in text and hrefs. Direct
decoding also matched 64 legacy numeric cases. Both machines matched
libxml2 for the 251 shared names tested apart from the two angle bracket
names. Those two differed on macOS and agreed on Linux.

The `--literal 2048` run adds a paragraph containing `2 < 5` to the
generator’s choices. The fixed seed places it in 1,256 of the 2,048
layouts. The mismatch counts below cover the entire mixed set.

Additional inputs deliberately explore recovery differences. They never
enter the speed measurements. Review each difference against the
[API contract](API.md) before changing recovery behavior.

| Diagnostic | macOS | Linux |
| --- | ---: | ---: |
| Mixed layouts from the literal comparison generator, any mismatch out of 2,048 | 379 | 0 |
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
| prose-1 | 180 | 1024 | 0.48 | 7.18 | 3.55 | 15.10 | 7.37 |
| prose-8 | 698 | 358 | 2.01 | 20.23 | 10.57 | 10.04 | 5.33 |
| prose-48 | 3734 | 66 | 11.00 | 86.12 | 51.88 | 7.87 | 4.76 |
| prose-256 | 19854 | 12 | 53.98 | 419.96 | 256.12 | 7.79 | 4.78 |
| prose-1500 | 117886 | 2 | 311.52 | 2456.92 | 1503.65 | 7.94 | 4.89 |
| prose-11500 | 920886 | 1 | 2450.92 | 19341.98 | 12009.23 | 7.98 | 4.95 |
| links-1 | 232 | 1024 | 0.60 | 9.93 | 4.94 | 16.76 | 8.36 |
| links-8 | 771 | 324 | 2.36 | 25.56 | 15.99 | 10.75 | 6.56 |
| links-48 | 3965 | 63 | 12.46 | 117.14 | 76.20 | 9.40 | 5.99 |
| links-256 | 21073 | 11 | 62.24 | 585.39 | 383.77 | 8.99 | 6.09 |
| links-1500 | 125825 | 1 | 389.52 | 3301.79 | 2226.15 | 8.22 | 5.70 |
| links-11500 | 990325 | 1 | 2635.19 | 24832.06 | 16443.83 | 9.47 | 6.22 |
| forms-1 | 246 | 1016 | 0.67 | 9.08 | 4.93 | 13.36 | 7.13 |
| forms-8 | 1226 | 203 | 2.49 | 33.41 | 19.98 | 13.34 | 8.12 |
| forms-48 | 6902 | 36 | 13.62 | 190.52 | 120.49 | 13.33 | 9.08 |
| forms-256 | 36750 | 6 | 75.36 | 899.85 | 575.27 | 11.85 | 7.59 |
| forms-1500 | 216886 | 1 | 377.38 | 5213.83 | 3215.17 | 13.44 | 8.31 |
| forms-11500 | 1679886 | 1 | 2824.06 | 40602.02 | 24352.00 | 14.53 | 8.56 |
| ignored-1 | 345 | 724 | 0.65 | 13.30 | 6.30 | 20.31 | 9.60 |
| ignored-8 | 2018 | 123 | 3.55 | 55.35 | 31.86 | 15.71 | 8.98 |
| ignored-48 | 11616 | 21 | 25.45 | 377.69 | 213.43 | 15.02 | 9.02 |
| ignored-256 | 61692 | 4 | 100.57 | 1611.34 | 964.70 | 15.71 | 9.57 |
| ignored-1500 | 361996 | 1 | 596.15 | 8780.69 | 5501.88 | 14.93 | 9.05 |
| ignored-11500 | 2783496 | 1 | 4364.77 | 66424.02 | 39680.10 | 15.22 | 9.14 |
| mixed-form | 8197 | 30 | 13.59 | 142.34 | 91.80 | 10.53 | 6.80 |
| names-short | 43227 | 5 | 196.49 | 1152.93 | 727.42 | 5.84 | 3.72 |
| names-table | 47609 | 5 | 220.70 | 1740.22 | 1357.54 | 7.91 | 6.10 |

Three further timing passes on the same Mac used the same executable.
Background tasks and scheduling varied. The last repeat was particularly
slow on the two name probes. For example, Lamina took 502.44 µs on
`names-table`, compared with 220.70 µs in the first pass. The libxml2
readers also slowed down on that input. All repeats are retained.

| Mixed form | Lamina µs | DOM µs | SAX µs | DOM / L | SAX / L |
| --- | ---: | ---: | ---: | ---: | ---: |
| Repeat 1 | 13.51 | 142.81 | 92.42 | 10.78 | 6.80 |
| Repeat 2 | 13.37 | 143.20 | 90.83 | 10.61 | 6.82 |
| Repeat 3 | 14.54 | 163.96 | 102.12 | 10.20 | 6.60 |

## Linux on x86-64

Virtualized Linux, Clang 21.1.8, Blood 0.0.25, Nix libxml2
2.15.4. Both compiler builds used the same standard library vintage
`e480e909`.

| Workload | Bytes | Loops | Lamina µs | DOM µs | SAX µs | DOM / L | SAX / L |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| prose-1 | 180 | 1024 | 0.37 | 2.99 | 1.91 | 8.16 | 5.23 |
| prose-8 | 698 | 358 | 1.50 | 9.29 | 5.38 | 6.22 | 3.62 |
| prose-48 | 3734 | 66 | 7.83 | 42.69 | 23.74 | 5.49 | 3.03 |
| prose-256 | 19854 | 12 | 40.58 | 210.34 | 114.28 | 5.17 | 2.80 |
| prose-1500 | 117886 | 2 | 235.88 | 1222.98 | 667.84 | 5.16 | 2.80 |
| prose-11500 | 920886 | 1 | 1881.32 | 9616.88 | 5237.19 | 5.15 | 2.74 |
| links-1 | 232 | 1024 | 0.49 | 4.50 | 2.74 | 9.04 | 5.54 |
| links-8 | 771 | 324 | 1.85 | 12.14 | 7.43 | 6.60 | 4.03 |
| links-48 | 3965 | 63 | 9.50 | 54.41 | 32.53 | 5.74 | 3.43 |
| links-256 | 21073 | 11 | 47.82 | 263.09 | 161.36 | 5.51 | 3.37 |
| links-1500 | 125825 | 1 | 278.43 | 1500.24 | 935.95 | 5.40 | 3.34 |
| links-11500 | 990325 | 1 | 2208.05 | 11647.87 | 7124.59 | 5.29 | 3.24 |
| forms-1 | 246 | 1016 | 0.57 | 4.33 | 2.75 | 7.53 | 4.81 |
| forms-8 | 1226 | 203 | 2.02 | 17.83 | 10.35 | 8.71 | 5.08 |
| forms-48 | 6902 | 36 | 9.91 | 87.55 | 53.02 | 8.99 | 5.39 |
| forms-256 | 36750 | 6 | 50.55 | 456.64 | 272.63 | 9.06 | 5.40 |
| forms-1500 | 216886 | 1 | 295.33 | 2651.93 | 1595.77 | 8.96 | 5.42 |
| forms-11500 | 1679886 | 1 | 2283.08 | 20295.24 | 11918.79 | 8.85 | 5.24 |
| ignored-1 | 345 | 724 | 0.50 | 5.58 | 3.44 | 11.09 | 7.06 |
| ignored-8 | 2018 | 123 | 2.60 | 29.61 | 15.33 | 11.43 | 5.87 |
| ignored-48 | 11616 | 21 | 14.73 | 143.99 | 80.63 | 10.04 | 5.56 |
| ignored-256 | 61692 | 4 | 75.93 | 724.56 | 410.88 | 9.59 | 5.41 |
| ignored-1500 | 361996 | 1 | 441.73 | 4135.58 | 2393.67 | 9.25 | 5.39 |
| ignored-11500 | 2783496 | 1 | 3414.05 | 31482.30 | 18720.47 | 9.21 | 5.46 |
| mixed-form | 8197 | 30 | 11.52 | 96.25 | 42.51 | 8.18 | 3.73 |
| names-short | 43227 | 5 | 185.69 | 747.82 | 389.46 | 4.02 | 2.10 |
| names-table | 47609 | 5 | 214.02 | 807.51 | 443.34 | 3.81 | 2.06 |

## Peak resident memory

Each measurement launches the same executable with one backend and one
input. The table gives the median of six fresh-process peaks from all six
launch orders, including the program, input and loaded libraries. The driver
converts the native time utility’s bytes on macOS or KiB on Linux to MiB.
These values measure whole-process peaks. On the Mac prose input the two
streaming implementations both measured 5.62 MiB at the precision shown.

| Environment | Workload | Lamina MiB | DOM MiB | SAX MiB |
| --- | --- | ---: | ---: | ---: |
| macOS | prose-11500 | 5.62 | 17.80 | 5.62 |
| macOS | links-11500 | 4.97 | 19.62 | 6.47 |
| macOS | forms-11500 | 3.88 | 31.48 | 7.26 |
| macOS | ignored-11500 | 4.89 | 48.07 | 8.62 |
| Linux | prose-11500 | 5.35 | 17.23 | 7.51 |
| Linux | links-11500 | 4.88 | 19.51 | 7.88 |
| Linux | forms-11500 | 4.88 | 33.13 | 8.13 |
| Linux | ignored-11500 | 5.88 | 48.51 | 9.63 |

## What changed in the name table

The generated reader used to branch on each spelling. At `9d9e1fd`
we packed the same 2,125 names into one string and indexed 2,048
buckets. No bucket has more than seven entries. After choosing a bucket
we compare the full length and spelling. We also compare six names
directly. The generator verifies the original data fingerprint and
bounds before emitting the table.

The generated source shrank from 138,836 to 61,167 bytes. The release
playground module shrank from 164,818 to 119,649 bytes (27.4%) with the
same Blood 0.0.25 and LLVM 21 tools. These are uncompressed WebAssembly
sizes. The HTML file also includes the interface and license text.

## Earlier measurements

The following three experiments predate the compact table. Their earlier
versions of the reader, harness and compiler are part of each comparison.
The tables above measure the current implementation.

### Measuring the change since the prototype

The first prototype report gave a median DOM ratio of 7.38× on Mac and
4.15× on Linux. A separate experiment rebuilt both the 0.0.1 prototype
and the earlier 0.1.0 candidate with the **original** comparison executable from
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

### Blood and reader changes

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

### Cost and correctness of omitted ends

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
16 of the 100 library tests available at that revision and one of six
consumer tests. A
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
