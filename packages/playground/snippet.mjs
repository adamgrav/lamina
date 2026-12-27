// Produce a standalone test, including the distinction between no match
// and no page. Blood treats a doubled dollar as a literal dollar sign.
function quote(text) {
  return '"' + text.replace(/[$"\\\x00-\x1f\x7f]/g, ch => {
    if (ch === "$") return "$$"
    if (ch === '"' || ch === "\\") return "\\" + ch
    if (ch === "\n") return "\\n"
    if (ch === "\r") return "\\r"
    if (ch === "\t") return "\\t"
    return "\\x" + ch.charCodeAt(0).toString(16).padStart(2, "0")
  }) + '"'
}

export function asTest(html, fields, page, title = "check the selected fields") {
  const options = Object.entries(fields).filter(([, value]) => value)
  const lines = ["test " + quote(title) + " {", "    let html = " + quote(html)]
  let call = "lamina.read(html)"
  if (options.length) {
    lines.push("    let fields = lamina.Selectors {")
    for (const [k, v] of options) {
      lines.push("        " + k + ": " + (v === true ? "true" : quote(v)))
    }
    lines.push("    }")
    call = "lamina.select(html, fields)"
  }
  if (page === null) {
    lines.push("    assert " + call + ".is_none()")
  } else {
    lines.push("    let result = " + call,
               "    assert result.is_some()",
               "    let page = result ?? lamina.Page {}")
    if (!page.matched && fields.content_id) lines.push("    // The requested ID was missing. These are whole-page results.")
    lines.push("    assert " + (page.matched ? "" : "!") + "page.matched",
               "    assert page.items.len() == " + page.items.length)
    // A false flag is also significant. A sibling outside the selected
    // element can contain a password input or an image.
    lines.push("    assert " + (page.password ? "" : "!") + "page.password",
               "    assert " + (page.code ? "" : "!") + "page.code",
               "    assert page.image == " + quote(page.image))
    // Keep a dense document from producing thousands of assertions.
    const count = page.items.length
    const check = i => {
      const item = page.items[i]
      const path = "page.items[" + i + "]"
      lines.push("    assert " + path + ".source == ." + item.source,
                 "    assert " + path + ".value == " + quote(item.value))
    }
    for (let i = 0; i < Math.min(8, count); i++) check(i)
    if (count > 9) lines.push("    // Large result. Checking the first eight items and the last.")
    if (count > 8) check(count - 1)
  }
  lines.push("}")
  return lines.join("\n")
}
