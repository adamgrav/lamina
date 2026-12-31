# Lamina playground

The [Blood entry point](src/bridge.blood) calls `lamina.select` in a
freestanding WebAssembly module and encodes the resulting fields as JSON.
The browser passes UTF-8 bytes to the module and draws the results. There
is no second HTML reader in JavaScript. The colored tokens in the editor
are a visual aid and do not decide what Lamina extracts.

## Run locally

From the checkout or unpacked source archive, use the pinned shell on
Apple silicon macOS or x86-64 Linux. The build needs Clang with a
WebAssembly target, `wasm-ld`, Python, Node and Blood. These extra tools
are for building the page. On macOS, install the Xcode command line
tools for the native example checks. A current browser can open the finished file
directly without a web server, installer or network connection.

```sh
nix develop .#playground -c python3 -B packages/playground/build.py
nix develop .#playground -c python3 -B packages/playground/build.py --check
```

Open `target/lamina-0.1.1-playground.html`. The first command builds the
single file. The second repeats the build and compares every byte.
Outside Nix, set `LAMINA_WASM_CC` and `BLOOD_WASM_LD` if needed. If the
Blood executable is installed separately from its license files, pass
`--licenses /path/to/unpacked-blood`.

- **Article** selects the story and skips the promotion. Clear the skip ID
  to bring that text back.
- **Nested list** shows how the next sibling ends a selected list item even
  with no closing tags. The password field in the sibling stays out.
- **Form** reports inputs and the chosen image source. Switch to the last
  matching image to see the back of the card.
- **Missing ID** shows the whole-page fallback. Change the content ID to
  `shelf` to see the difference.

Use **JSON** to inspect the complete result and **Blood** to get a test
you can paste below the namespace declaration of a consumer test file.
The test checks the match, flags, image, item count and each item's type
and value. For more than nine items it checks the first eight and last
item individually. It includes the full input, including any form values.
Use **Copy JSON** or **Copy test** to copy just the visible output. If
your browser blocks clipboard access, the button selects the output for
you to copy manually. The button copies the output as it was when you
clicked it. Editing while a browser prompt is open cannot change that
snapshot. Lamina never reads the clipboard. The generated test includes
the original input. Remove sensitive data before sharing it.
Examples retain edits in memory until you reset that example or reload.
The page never inserts your input as HTML, never fetches a destination and
has no telemetry. Treat the results and any generated test as sensitive
if the input is sensitive.

## Limits and checks

The editor allows 64 KiB of HTML and 256 UTF-16 code units per selector.
The Fields view shows up to 100 items. JSON contains all returned items.
These are playground choices. The [library limits](../../API.md#bounds-and-recovery)
are independent.

[Reader tests](test.mjs) enforce zero host imports, compare all four samples,
exercise the nesting and byte boundaries, force a resize with 8,192 items
and repeat 2,000 calls on the same module. The build then compiles and
runs the generated Blood tests in a fresh native workspace.

For a browser layout check, paste 8,192 copies of `<b>x</b>` (64 KiB)
into the editor. Switch between Fields, JSON and Blood. On a wide screen
the selectors should stay in place and the results should scroll inside
their pane. On a phone the two panes stack. Try a long image source too,
then reset the example and check the first row is visible.

The browser controls pass user text to the [bridge](reader.mjs) via
`TextEncoder`. The bridge allocates one block for disjoint input and output
slices, retries once when more space is needed and releases the block
after each call. The module has no imports. The build hashes the inline
script and style for the page’s content security policy and embeds the
license notices. There are no external scripts, fonts or stylesheets.
