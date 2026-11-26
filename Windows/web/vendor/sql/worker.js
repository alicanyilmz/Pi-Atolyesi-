const MAX_OUTPUT = 128 * 1024;
const encode = new TextEncoder();
const decode = new TextDecoder();

function valueText(c, stmt, index) {
  switch (c.sqlite3_column_type(stmt, index)) {
    case c.SQLITE_NULL: return "NULL";
    case c.SQLITE_BLOB: return "[BLOB · " + c.sqlite3_column_bytes(stmt, index) + " bayt]";
    default: return c.sqlite3_column_text(stmt, index);
  }
}

function lineForByte(bytes, offset) {
  let line = 1;
  for (let i = 0; i < offset; i++) if (bytes[i] === 10) ++line;
  return line;
}

function statementStart(bytes, offset) {
  const remaining = decode.decode(bytes.subarray(offset));
  const leading = /^(?:(?:\s+|;+)|--[^\n]*(?:\n|$)|\/\*[\s\S]*?\*\/)+/u.exec(remaining);
  return offset + (leading ? encode.encode(leading[0]).length : 0);
}

self.onmessage = async ({data}) => {
  let db;
  let sql;
  let scope;
  let stmt = 0;
  let output = "";
  let clipped = false;
  let line = null;
  let exitCode = 0;
  function append(text) {
    const left = MAX_OUTPUT - output.length;
    if (text.length > left) clipped = true;
    output += text.slice(0, left);
  }
  try {
    self.postMessage({phase: "SQLite yükleniyor…"});
    const {default: init} = await import("./index.mjs");
    sql = await init();
    const {capi: c, wasm} = sql;
    db = new sql.oo1.DB(":memory:", "c");
    db.exec("PRAGMA hard_heap_limit = 67108864");
    db.createFunction("pi_model", () => String(data.model));
    db.createFunction("pi_ram_gb", () => Number(data.ram));
    const source = String(data.code);
    const bytes = encode.encode(source);
    const nul = bytes.indexOf(0);
    if (nul !== -1) {
      line = lineForByte(bytes, nul);
      throw new Error("SQL metninde sıfır baytı var.");
    }
    scope = wasm.scopedAllocPush();
    const start = wasm.scopedAllocCString(source);
    const [stmtPtr, tailPtr] = wasm.scopedAllocPtr(2);
    const end = start + bytes.length;
    let cursor = start;
    self.postMessage({phase: "Sorgu çalışıyor…"});
    function fail() {
      const error = c.sqlite3_errmsg(db.pointer);
      const byte = c.sqlite3_error_offset(db.pointer);
      const position = cursor - start;
      line = lineForByte(bytes, byte >= 0 ? position + byte : statementStart(bytes, position));
      throw new Error(error + (byte < 0 ? " (İlgili ifadenin başlangıcı: satır " + line + ".)" : ""));
    }
    while (cursor < end) {
      wasm.pokePtr([stmtPtr, tailPtr], 0);
      // SQLite itself splits statements, including multi-statement trigger bodies.
      if (c.sqlite3_prepare_v2(db.pointer, cursor, end - cursor, stmtPtr, tailPtr) !== c.SQLITE_OK) fail();
      stmt = wasm.peekPtr(stmtPtr);
      const next = wasm.peekPtr(tailPtr);
      if (stmt) {
        const columns = c.sqlite3_column_count(stmt);
        if (columns && !clipped) {
          if (output) append("\n");
          append(Array.from({length: columns}, (_, i) => c.sqlite3_column_name(stmt, i)).join(" | ") + "\n");
        }
        let status;
        while ((status = c.sqlite3_step(stmt)) === c.SQLITE_ROW) {
          if (!clipped) append(Array.from({length: columns}, (_, i) => valueText(c, stmt, i)).join(" | ") + "\n");
        }
        if (status !== c.SQLITE_DONE) fail();
        c.sqlite3_finalize(stmt);
        stmt = 0;
      }
      if (next <= cursor) throw new Error("SQLite sonraki ifadeye geçemedi.");
      cursor = next;
    }
  } catch (e) {
    exitCode = 1;
    output += (output && !output.endsWith("\n") ? "\n" : "") + "SQLite: " + String(e?.message || e);
  } finally {
    if (stmt) sql.capi.sqlite3_finalize(stmt);
    if (scope !== undefined) sql.wasm.scopedAllocPop(scope);
    db?.close();
  }
  if (clipped) output += "\n[Çıktı görüntüleme sınırına ulaşıldı.]";
  self.postMessage({output, exitCode, line});
};
