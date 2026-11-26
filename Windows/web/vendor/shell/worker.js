/* Pi Atölyesi — Bashkit's isolated, in-browser shell. */
const MAX_OUTPUT = 128 * 1024;
const SCRIPT = "/home/pi/kod.sh";
const INPUT = "/tmp/standart-girdi";

self.onmessage = async ({ data }) => {
  let shell;
  let result;
  try {
    self.postMessage({ phase: "Bash yorumlayıcısı yükleniyor…" });
    const { initBashkit, Bash } = await import("./index.js");
    await initBashkit();
    shell = new Bash({
      cwd: "/home/pi",
      username: "pi",
      hostname: "pi-atolyesi",
      env: { PI_MODEL: String(data.model), PI_RAM_GB: String(data.ram) },
      files: { [SCRIPT]: String(data.code), [INPUT]: String(data.stdin ?? "") },
      maxMemory: 64 * 1024 * 1024,
      maxCommands: 100000,
      maxLoopIterations: 50000,
      timeoutMs: 15000,
    });

    self.postMessage({ phase: "Kod çalışıyor…" });
    let output = "";
    let stderr = "";
    let truncated = false;
    // Use the guest script file so Bashkit can attach line numbers itself.
    // Keep the user's exit status, shell options, traps and source text intact.
    result = await shell.executeWithOutput("bash " + SCRIPT + " < " + INPUT, (out, err) => {
      const chunk = out + err;
      const space = MAX_OUTPUT - output.length;
      output += chunk.slice(0, space);
      if (chunk.length > space) truncated = true;
      if (err) stderr = (stderr + err).slice(-MAX_OUTPUT);
    });
    if (truncated) output += "\n[Çıktı görüntüleme sınırına ulaşıldı.]\n";
    const diagnostic = /(?:^|\n)\/home\/pi\/kod\.sh: line (\d+):/.exec(stderr);
    self.postMessage({
      output,
      exitCode: result.exitCode,
      line: diagnostic ? Number(diagnostic[1]) : null,
    });
  } catch (e) {
    self.postMessage({
      output: "Bash ortamı hata bildirdi. " + String(e?.message || e),
      exitCode: 1,
      line: null,
    });
  } finally {
    result?.free?.();
    shell?.free?.();
  }
};
