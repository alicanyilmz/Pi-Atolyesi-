/* Wasmoon runs the upstream Lua VM in this worker's private filesystem. */
const LIMIT = 128 * 1024;
self.onmessage = async ({data}) => {
  let engine;
  const capture = new Uint8Array(LIMIT);
  let captured = 0;
  let clipped = false;
  let message = "";
  let exitCode = 0;
  let line = null;
  try {
    self.postMessage({phase: "Lua yorumlayıcısı yükleniyor…"});
    importScripts("index.js");
    const factory = new wasmoon.LuaFactory(new URL("glue.wasm", self.location.href).href, {
      PI_MODEL: String(data.model), PI_RAM_GB: String(data.ram),
    });
    const fs = (await factory.getLuaModule()).module.FS;
    fs.writeFile("/tmp/girdi", String(data.stdin ?? ""));
    fs.close(fs.streams[0]);
    fs.open("/tmp/girdi", "r");
    const stdout = fs.streams[1];
    const stderr = fs.streams[2];
    const write = fs.write.bind(fs);
    fs.write = (stream, buffer, offset, length, ...rest) => {
      if (stream !== stdout && stream !== stderr) return write(stream, buffer, offset, length, ...rest);
      const n = Math.min(length, LIMIT - captured);
      capture.set(buffer.subarray(offset, offset + n), captured);
      captured += n;
      if (n < length) clipped = true;
      return length;
    };
    engine = await factory.createEngine({enableProxy: false, traceAllocations: true});
    engine.global.setMemoryMax(64 * 1024 * 1024);
    engine.doStringSync('io.stdout:setvbuf("no"); io.stderr:setvbuf("no")');
    await factory.mountFile("/kod.lua", String(data.code));
    self.postMessage({phase: "Kod çalışıyor…"});
    await engine.doFile("/kod.lua");
  } catch (error) {
    if (Number.isInteger(error?.status)) {
      exitCode = error.status;
    } else {
      message = String(error?.message || error);
      const where = /(?:^|\s)\/?kod\.lua:(\d+):/.exec(message);
      line = where ? Number(where[1]) : null;
      exitCode = 1;
    }
  } finally {
    let output = new TextDecoder().decode(capture.subarray(0, captured));
    if (clipped) output += "\n[Çıktı görüntüleme sınırına ulaşıldı.]\n";
    if (message) output += (output && !output.endsWith("\n") ? "\n" : "") + message;
    self.postMessage({output, exitCode, line});
    engine?.global.close();
  }
};
