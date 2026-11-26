/* The editor owns each worker and terminates it when the run finishes or times out. */
"use strict";

const runSource = `
import contextlib, io, json, os, sys, traceback, types
from pathlib import Path

class LimitedOutput(io.RawIOBase):
    def __init__(self, budget=128 * 1024):
        super().__init__()
        self.data = bytearray()
        self.budget = budget
        self.truncated = False

    def writable(self):
        return True

    def write(self, data):
        remaining = self.budget - len(self.data)
        if len(data) > remaining:
            self.truncated = True
        self.data.extend(data[:remaining])
        return len(data)

def execute_user_code(code, model, ram, stdin):
    name = "main.py"
    Path(name).write_text(code, encoding="utf-8")
    module = types.ModuleType("pi_profile")
    module.model, module.ram_gb = model, ram
    sys.modules["pi_profile"] = module
    os.environ.update(PI_MODEL=model, PI_RAM_GB=str(ram))
    raw = LimitedOutput()
    stream = io.TextIOWrapper(raw, encoding="utf-8", write_through=True)
    program = types.ModuleType("__main__")
    program.__file__ = name
    old_main, old_stdin, old_argv = sys.modules["__main__"], sys.stdin, sys.argv
    sys.modules["__main__"], sys.stdin, sys.argv = program, io.StringIO(stdin), [name]
    exit_code, line = 0, None
    try:
        with contextlib.redirect_stdout(stream), contextlib.redirect_stderr(stream):
            try:
                exec(compile(code, name, "exec"), program.__dict__)
            except SystemExit as exc:
                if exc.code is None:
                    exit_code = 0
                elif isinstance(exc.code, int):
                    exit_code = exc.code & 255
                else:
                    print(exc.code, file=stream)
                    exit_code = 1
                if exit_code:
                    own = [n for f, n in traceback.walk_tb(exc.__traceback__)
                           if f.f_code.co_filename == name]
                    line = own[-1] if own else None
            except BaseException as exc:
                exit_code = 1
                # Remove only the runner frame. Keep imported-library context.
                tb = exc.__traceback__.tb_next
                own = [n for f, n in traceback.walk_tb(tb) if f.f_code.co_filename == name] if tb else []
                if isinstance(exc, SyntaxError) and exc.filename == name:
                    line = exc.lineno
                else:
                    line = own[-1] if own else None
                traceback.print_exception(type(exc), exc, tb, file=stream)
    finally:
        sys.modules["__main__"], sys.stdin, sys.argv = old_main, old_stdin, old_argv
    output = raw.data.decode("utf-8", errors="replace")
    if raw.truncated:
        output += "\\n[Çıktı 128 KiB ile sınırlandı.]"
    return json.dumps(dict(output=output, exitCode=exit_code, line=line))

execute_user_code(_editor_code, _editor_model, _editor_ram, _editor_stdin)
`;

self.onmessage = async ({data}) => {
  try {
    self.postMessage({phase: "Python başlatılıyor…"});
    importScripts("pyodide.js");
    const py = await loadPyodide({indexURL: new URL("./", self.location.href).href});
    py.globals.set("_editor_code", String(data.code || ""));
    py.globals.set("_editor_model", String(data.model));
    py.globals.set("_editor_ram", Number(data.ram));
    py.globals.set("_editor_stdin", String(data.stdin || ""));
    self.postMessage({phase: "Kod çalışıyor…"});
    self.postMessage(JSON.parse(py.runPython(runSource)));
  } catch (error) {
    self.postMessage({output: "Python çalıştırılamadı. " + String(error?.message || error),
                      exitCode: 1, line: null});
  }
};
