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
    if (page.password || fields.password_name) lines.push("    assert " + (page.password ? "" : "!") + "page.password")
    if (page.code || fields.code_name) lines.push("    assert " + (page.code ? "" : "!") + "page.code")
    if (page.image || fields.preferred_image) lines.push("    assert page.image == " + quote(page.image))
  }
  lines.push("}")
  return lines.join("\n")
}
