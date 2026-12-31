# Read a page built with Blood’s html package

The [article example](article_tests.blood) uses Blood’s
[html interpolator](https://github.com/anomalyco/blood/blob/v0.0.28/pkg/html/README.md)
to render a title containing an ampersand and angle brackets. Lamina reads
the article back. The output contains the original title, the decoded
destination and the text of the link. The footer stays outside the selection.

The two packages are dependencies of this temporary example only. Both
declare zero host capabilities. Lamina itself still uses only the standard
library. This optional comparison lives in the development checkout.

## Run locally

Use a checkout of [Blood v0.0.28](https://github.com/anomalyco/blood/tree/v0.0.28/pkg/html).
With Blood 0.0.28, Clang and Python 3 available, run this from the Lamina repository root.

```sh
python3 -B examples/blood-html/check.py /path/to/blood/pkg/html
```

The [runner](check.py) verifies the upstream source fingerprint, copies both
packages into a temporary workspace and checks the example with fresh,
offline Blood caches in development and release modes. It never writes to
either checkout. It generates test inputs from the same
[reference data](../../packages/lamina/NOTICE.md) as Lamina’s table.

## When the decoders agree

The [comparison](entity_tests.blood) checks all 2,125 complete named
references, including the 93 that decode to two scalars, against both
upstream contexts and `html.named_entity_into`. It also compares 804
decimal and hexadecimal references, including invalid scalar values.

For each of 106 legacy names without a semicolon, the test expects a
difference. For example, `html.decode_entities("&copy")` returns © and
`lamina.decode("&copy")` returns the literal `&copy`. Lamina requires the
terminator in both text and attributes. Use the upstream decoder directly
when you need its context-specific rules. Decoding the page before passing
it to Lamina could turn text into markup or decode a value twice. See the
[reader contract](../../API.md#character-references) for details.
