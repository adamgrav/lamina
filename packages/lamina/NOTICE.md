# Character reference data

Lamina’s `src/names.blood` contains a lookup table generated from the
[CPython 3.14.10 html.entities module](https://github.com/python/cpython/blob/v3.14.10/Lib/html/entities.py).
CPython credits its HTML5 table to the WHATWG
[entities data](https://html.spec.whatwg.org/entities.json) and
[named character references](https://html.spec.whatwg.org/multipage/named-characters.html).

Copyright (c) 2001 Python Software Foundation; All Rights Reserved

The [CPython license text](licenses/PYTHON.txt) accompanies this package.
Keep both files with the generated table. They describe the data source.
No project license has been selected for Lamina. Review the upstream data
terms and project licensing before any public distribution.

## How the table was made

The repository’s `entities.py` selects the 2,125 semicolon-terminated
entries from `html.entities.html5`. It drops the final semicolon from
each key, groups names by their first two bytes and emits Blood comparisons.
The values are Unicode scalar numbers. There are 2,032 single-scalar results
and 93 pairs. The parser checks the terminator before lookup. CPython code
does not run when Lamina reads a page.

The table header fingerprints the selected data before stripping
semicolons. To reproduce that SHA-256, serialize the mapping with
`json.dumps(complete, sort_keys=True, ensure_ascii=True, separators=(",", ":"))`
and hash its ASCII bytes without a trailing newline. Run
`python3 -B entities.py --check` at the source root to verify the generated
file byte for byte.
