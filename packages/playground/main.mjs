const get = id => document.getElementById(id)
const html = get("html")
const keys = ["content_id", "skip_id", "password_name", "code_name", "preferred_image"]
const config = () => ({
  ...Object.fromEntries(keys.map(k => [k, get(k).value])),
  last_preferred: get("last_preferred").checked
})
const states = new Map()
const hidden = id => get(id).hidden
let current = 0
let view = "fields"
let reader
let result = null
let explanation = ""
const number = n => n.toLocaleString("en-US")
const span = (cls, value) => {
  const node = document.createElement("span")
  node.className = cls
  node.textContent = value
  return node
}

// Color plain text tokens only. Pasted HTML never enters the DOM as markup.
function colorize() {
  const colors = get("colors")
  const text = html.value
  const on = text.length <= 12000 && !matchMedia("(forced-colors: active)").matches
  colors.replaceChildren()
  html.classList.toggle("highlight", on)
  if (!on) return
  const fragment = document.createDocumentFragment()
  let offset = 0
  const pattern = /<!--[\s\S]*?-->|<\/?[a-zA-Z][^<>]*>|&(?:#(?:x[\da-fA-F]+|\d+)|[a-zA-Z]\w*);/g
  for (const token of text.matchAll(pattern)) {
    const value = token[0]
    fragment.append(text.slice(offset, token.index))
    if (value.startsWith("<!")) fragment.append(span("comment", value))
    else if (value.startsWith("&")) fragment.append(span("entity", value))
    else {
      const tag = span("tag", "")
      let start = 0
      for (const part of value.matchAll(/"[^"]*"|'[^']*'/g)) {
        tag.append(value.slice(start, part.index), span("attribute", part[0]))
        start = part.index + part[0].length
      }
      tag.append(value.slice(start))
      fragment.append(tag)
    }
    offset = token.index + value.length
  }
  fragment.append(text.slice(offset), "\n")
  colors.append(fragment)
  syncScroll()
}

function syncScroll() {
  get("colors").scrollTo(html.scrollLeft, html.scrollTop)
}

function drawRows() {
  const items = result?.items ?? []
  const rows = document.createDocumentFragment()
  for (const [i, item] of items.slice(0, 100).entries()) {
    const row = document.createElement("li")
    if (item.source === "Href") row.className = "href"
    const index = span("num", String(i + 1).padStart(2, "0"))
    index.setAttribute("aria-hidden", "true")
    row.append(index, span("kind", item.source), span("value", item.value))
    rows.append(row)
  }
  get("items").replaceChildren(rows)
  get("items").parentNode.scrollTop = 0
  let message = ""
  if (items.length > 100) message = "Showing 100 items. JSON contains all " + number(items.length) + "."
  if (!items.length) message = explanation || "No text or links in this selection."
  get("empty").textContent = message
  get("flags").hidden = !result
  for (const key of ["password", "code"]) {
    get(key).textContent = result?.[key] ? "true" : "false"
    get(key).className = result?.[key] ? "yes" : ""
  }
  get("image").textContent = result?.image || "—"
  get("image").scrollTop = 0
}

let copyRevision = 0
let copyTimer

function resetCopy() {
  copyRevision++
  clearTimeout(copyTimer)
  const available = view !== "fields" && !explanation
  get("copy").hidden = !available
  get("count").hidden = available
  get("copy-label").textContent = get("copy").disabled
    ? "Copying…" : view === "blood" ? "Copy test" : "Copy JSON"
}

async function copyResult() {
  const button = get("copy")
  if (button.hidden || button.disabled) return
  const revision = ++copyRevision
  const output = get(view)
  clearTimeout(copyTimer)
  // Take a snapshot at the click, and keep later writes in order even if
  // a permission prompt is still open while the input changes.
  button.disabled = true
  get("copy-label").textContent = "Copying…"
  try {
    await navigator.clipboard.writeText(output.textContent)
    if (revision !== copyRevision) return
    get("copy-label").textContent = "Copied"
    copyTimer = setTimeout(resetCopy, 1800)
  } catch {
    // file:// pages can lack clipboard permission. Select just the displayed
    // output so the browser's own Copy command works without a permission.
    if (revision !== copyRevision) return
    const range = document.createRange()
    range.selectNodeContents(output)
    const selection = window.getSelection()
    output.focus({ preventScroll: true })
    selection.removeAllRanges()
    selection.addRange(range)
    get("copy-label").textContent = "Selected"
    get("hint").textContent = "Use your browser’s Copy command on the selection. Remove private details before sharing."
  } finally {
    button.disabled = false
    if (revision !== copyRevision) resetCopy()
  }
}

function show(next) {
  view = next
  resetCopy()
  get("hint").textContent = view === "blood"
    ? "This test includes the original HTML. Remove private details before sharing it."
    : samples[current].hint
  for (const button of get("views").children) {
    const selected = button.dataset.view === next
    button.setAttribute("aria-pressed", String(selected))
    get(button.dataset.view).hidden = !selected
  }
  // Remove old values even from hidden views.
  get("json").textContent = ""
  get("blood").textContent = ""
  if (!hidden("json")) get("json").textContent = explanation || JSON.stringify(result, null, 2)
  if (!hidden("blood")) get("blood").textContent = explanation || asTest(html.value, config(), result)
  if (next !== "fields") get(next).scrollTop = 0
}

function refresh() {
  const fields = config()
  const bytes = new TextEncoder().encode(html.value).length
  get("size").textContent = number(bytes) + (bytes === 1 ? " byte" : " bytes")
  colorize()
  let tone = "plain", status = "Whole page"
  result = null
  explanation = ""
  try {
    result = reader.select(html.value, fields)
    if (!result) {
      status = bytes ? "Nesting exceeds 128 open elements" : "Enter HTML to get started"
      tone = bytes ? "warn" : "plain"
    } else if (result.matched) {
      status = "Matched #" + fields.content_id
      tone = "ok"
    } else if (fields.content_id) {
      status = "No matching ID. Showing the whole page."
      tone = "warn"
    }
  } catch (error) {
    status = "Cannot read this input"
    tone = "warn"
    explanation = error instanceof RangeError ? error.message : "The reader stopped. Reset the example or reload the page."
  }
  get("feedback").dataset.tone = tone
  get("status").textContent = status
  const count = result?.items.length
  get("count").textContent = result ? number(count) + (count === 1 ? " item" : " items") : ""
  drawRows()
  show(view)
}

function useSample(index, reset = false) {
  if (!reset) states.set(current, { html: html.value, fields: config(), open: get("more").open })
  else states.delete(index)
  current = index
  const sample = states.get(index) ?? samples[index]
  html.value = sample.html
  html.scrollTo(0, 0)
  for (const key of keys) get(key).value = sample.fields[key] ?? ""
  get("last_preferred").checked = !!sample.fields.last_preferred
  get("more").open = sample.open ?? !!sample.fields.code_name
  Array.from(get("examples").children).forEach((el, i) => el.setAttribute("aria-pressed", String(i === index)))
  refresh()
}

function start() {
  const bytes = Uint8Array.from(atob("@@WASM@@"), c => c.charCodeAt(0))
  reader = makeReader(bytes)
  for (const [index, sample] of samples.entries()) {
    const button = document.createElement("button")
    button.textContent = sample.name
    button.type = "button"
    button.addEventListener("click", () => useSample(index))
    get("examples").append(button)
  }
  for (const button of get("views").children) button.addEventListener("click", () => show(button.dataset.view))
  html.addEventListener("scroll", syncScroll)
  html.addEventListener("input", refresh)
  for (const key of [...keys, "last_preferred"]) get(key).addEventListener("input", refresh)
  get("copy").addEventListener("click", copyResult)
  get("reset").addEventListener("click", () => useSample(current, true))
  window.addEventListener("resize", syncScroll)
  useSample(0, true)
  get("runtime").textContent = "Local reader"
  get("runtime").dataset.state = "ready"
}

try {
  start()
} catch {
  get("runtime").textContent = "Unavailable"
  get("runtime").dataset.state = "error"
  get("status").textContent = "Could not load WebAssembly. Open this file in a current browser."
  get("feedback").dataset.tone = "warn"
}
