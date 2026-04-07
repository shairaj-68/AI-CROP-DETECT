const { spawn } = require("node:child_process");
const path = require("node:path");

const rootDir = path.resolve(__dirname, "..");
const pythonExe = path.join(rootDir, ".venv", "Scripts", "python.exe");

const child = spawn(pythonExe, ["-m", "app.main"], {
  cwd: rootDir,
  stdio: "inherit",
  shell: false,
});

child.on("exit", (code) => {
  process.exit(code ?? 0);
});
