import assert from "node:assert/strict"
import { readFileSync } from "node:fs"
import { makeReader } from "./reader.mjs"
import { samples } from "./samples.mjs"

const binary = readFileSync(process.argv[2])
const { select, memoryBytes } = makeReader(binary)
const notes = { content_id: "notes" }
const values = page => page.items.map(item => item.value)
const pages = samples.map(s => select(s.html, s.fields))
assert.deepEqual(values(pages[0]), ["Field notes", "Visit", "/a?t=1&v=2", "the archive", "for the full series.", "Next stop:", "/b", "Kyoto"])
assert.equal(pages[0].matched, true)
assert.deepEqual(values(pages[1]), ["Northern trails", "/ridge", "Ridge", "/lake", "Lake"])
assert.equal(pages[1].password, false)
assert.deepEqual(pages[2], {
  matched: true, password: true, code: true, image: "/card/front.png",
  items: [{ source: "Text", value: "Member pass" }, { source: "Href", value: "/help" },
          { source: "Text", value: "Get help" }]
})
assert.equal(select(samples[2].html, { ...samples[2].fields, last_preferred: true }).image, "/card/back.png")
assert.equal(pages[3].matched, false)
assert.deepEqual(values(pages[3]), ["Reading list", "/atlas", "Atlas", "Contact"])
assert.deepEqual(values(select(samples[3].html, { content_id: "SHELF" })), ["/atlas", "Atlas"])
assert.equal(select("", notes), null)
assert.equal(select("<b>".repeat(129)), null)
assert.equal(select("<b>".repeat(128)).matched, false)
assert.equal(select("x".repeat(65536)).items[0].value.length, 65536)
assert.throws(() => select("🌲".repeat(16385)), RangeError)
assert.throws(() => select("ok", { skip_id: "x".repeat(1025) }), RangeError)
assert.equal(select("<p id=notes></p><p>Outside", notes).matched, true)
assert.deepEqual(values(select("<p id=notes>À ß 🌲 &amp; ☀<p>Outside", notes)), ["À ß 🌲 & ☀"])
assert.equal(select("<input name=q value=secret>", { password_name: "Q" }).password, true)
assert.equal(JSON.stringify(select("<input name=q value=secret>")).includes("secret"), false)
assert.deepEqual(values(select("<script>bad()</script>&lt;b&gt;\n&amp; 🚲")), ["<b>\n& 🚲"])
const dense = "<b>x</b>".repeat(8192)
assert.equal(select(dense).items.length, 8192) // forces a buffer retry
const warm = memoryBytes()
for (let run = 0; run < 500; run++) {
  for (const [i, sample] of samples.entries()) {
    assert.deepEqual(select(sample.html, sample.fields), pages[i])
  }
}
assert.equal(select(dense).items.length, 8192)
assert.ok(memoryBytes() <= warm + 2 * 65536, "Memory kept growing across identical calls")
console.log("PASS 2,000 repeated calls, ID fallback, image order, limits, UTF-8 and output resizing.")

// Rebuild each generated example as a normal native consumer test.
import { writeFileSync } from "node:fs"
import { asTest } from "./snippet.mjs"
const nested = asTest(samples[1].html, samples[1].fields, pages[1])
assert.ok(nested.includes("assert !page.password"))
assert.ok(nested.includes("assert !page.code"))
assert.ok(nested.includes('assert page.image == ""'))
assert.ok(nested.includes("assert page.items[3].source == .Href"))
assert.ok(nested.includes('assert page.items[3].value == "/lake"'))
for (const n of [0, 1, 8, 9, 10, 8192]) {
  const html = n ? "<b>x</b>".repeat(n) : "<hr>"
  const test = asTest(html, {}, select(html))
  assert.equal((test.match(/\.value ==/g) || []).length, Math.min(n, 9))
  assert.equal(test.includes("Large result"), n > 9)
  if (n) assert.ok(test.includes("page.items[" + (n - 1) + '].value == "x"'))
}
if (process.argv[3]) {
  const checks = [...samples,
    { name: "No document", html: "", fields: {} },
    { name: "Many items", html: "<b>🦋</b>".repeat(32) + "<b>End</b>", fields: {} },
    { name: "Empty match", html: "<p id=notes><p>After", fields: notes },
    { name: "Metacharacters", html: "a \\ b \r\n\t \" $price $1 ${string} \u0000 \u0007 ☾", fields: {} },
    { name: "Quotes", html: "<b id='a$'>a$z</b>", fields: { content_id: "a$" } },
    { name: "Separators", html: "<b>\u0085\u2028\u2029</b><a href='x\u2028y'>z</a>", fields: {} },
    { name: "Last image", html: samples[2].html, fields: { ...samples[2].fields, last_preferred: true } }
  ]
  const tests = checks.map(s => asTest(s.html, s.fields, select(s.html, s.fields), s.name))
  writeFileSync(process.argv[3], "namespace reader\n\n" + tests.join("\n\n") + "\n")
}
