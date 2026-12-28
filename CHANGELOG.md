# Lamina changes

## Unreleased

- A selected table cell, row, row group, caption or column group now
  stops at the next sibling even when an end tag is omitted. This keeps
  adjacent links and form fields separate. Nested tables stay inside
  the enclosing selection.

- A new `dt` or `dd` ends the previous term or description in a description
  list, even if its end tag was omitted. A selection stops at its sibling
  and a long list now uses the same depth as its fully closed equivalent.
  This change is on the development branch only.

## 0.1.0

This is the first standalone version under the MIT license.
The earlier 0.0.1 manifest identified a local prototype.

- Keep the existing `read`, `select` and `decode` calls and field types.
  Add `Page.matched` so readers can distinguish a selected element from
  the whole-page fallback. The library declares zero host capabilities.
  The example uses its own output capability.
- End selected or skipped paragraphs and list items at implicit sibling
  boundaries. Preserve nested lists and ignore out-of-scope paragraph
  and list-item closes. Count simultaneous depth after each implicit close.
- Choose the first or last image matching a preferred substring. Both
  options keep the first nonempty source as the fallback.
- Resume after abrupt or `--!>` comment endings. Keep apostrophes and
  quotes in unquoted attributes from hiding following markup. Preserve a
  trailing slash that belongs to an unquoted URL.
- Avoid redundant string copies when trimming text and links. Skip id
  and input-name lookups when the corresponding selectors are empty.
  Keep tag names as byte ranges into the input and stop checking input
  attributes once both flags are set in the current scope. Skip the
  initial run of raw text with the standard library’s byte search.
- Exercise truncated UTF-8 snippets, selection precedence, void elements,
  depth and byte limits, and recipes for links, forms and excerpts.
- Check a tagged install with an empty package cache and a frozen offline
  rebuild. Verify the licenses and installed bytes as well as the example.
- Add a [local playground](packages/playground/README.md) built from the
  same reader. Inspect the fields, copy JSON or take a generated Blood
  test back to a project.
- Index all 2,125 complete named references in a compact table. Check
  the full spelling within a bucket of at most seven names. Keep the 93
  two-scalar results intact. Compare common names directly.
- Include the character reference data notice and generator, a pinned
  library shell, a sample consumer and a reproducible source archive check.

See the [API reference](API.md) before relying on recovery from malformed
input. See the [data notice](packages/lamina/NOTICE.md) for the source of
the generated table.
