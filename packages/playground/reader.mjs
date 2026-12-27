// Input and output have separate regions in a single allocation. Reacquire
// memory after every call into Blood because memory.grow invalidates views.
export function makeReader(binary) {
  const wasm = new WebAssembly.Module(binary)
  if (WebAssembly.Module.imports(wasm).length) throw new Error("Unexpected host import")
  const e = new WebAssembly.Instance(wasm).exports
  e.__wasm_call_ctors?.()
  const encode = new TextEncoder()
  const decode = new TextDecoder("utf-8", { fatal: true })

  function select(html, fields = {}) {
    const source = encode.encode(html)
    if (source.length > 65536) throw new RangeError("The playground accepts up to 64 KiB of HTML.")
    const keys = ["content_id", "skip_id", "password_name", "code_name", "preferred_image"]
    const values = keys.map(key => encode.encode(fields[key] ?? ""))
    if (values.some(value => value.length > 1024)) throw new RangeError("Selector is too long.")
    const inputs = [source, ...values]
    const size = inputs.reduce((n, value) => n + value.length, 0)
    let capacity = Math.max(512, 2 * source.length)
    for (let attempt = 0; attempt < 2; attempt++) {
      const total = size + capacity
      const start = e.blood_alloc(total, 16) >>> 0
      if (!start) throw new Error("Allocation failed")
      try {
        const ram = new Uint8Array(e.memory.buffer)
        const args = []
        let at = start
        for (const value of inputs) {
          ram.set(value, at)
          args.push(at, value.length)
          at += value.length
        }
        const count = e.read_fields(...args, fields.last_preferred ? 1 : 0, at, capacity)
        if (!count) return null
        if (count < 0 && count >= -2 * 1024 * 1024) {
          capacity = -count
          continue
        }
        if (count < 0 || count > capacity) throw new Error("Invalid result size")
        const result = new Uint8Array(e.memory.buffer, at, count)
        return JSON.parse(decode.decode(result))
      } finally {
        e.blood_free(start, total)
      }
    }
    throw new Error("Result size changed during extraction")
  }

  return { select, memoryBytes: () => e.memory.buffer.byteLength }
}
