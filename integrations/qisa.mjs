// Local Node.js bridge. Preserve the exact Python number representation on replay.
import { spawn } from "node:child_process";

export function audit(command, input, { python = "python", expected, timeout = 15000 } = {}) {
  if (!["run", "verify", "replay"].includes(command)) throw new Error("Unknown QISA command");
  if (command !== "run" && typeof input !== "string")
    throw new Error("Pass the original JSON text");
  const raw = typeof input === "string" ? input : JSON.stringify(input);
  if (Buffer.byteLength(raw) > 1048576) throw new Error("Document exceeds 1 MiB");
  const args = ["-I", "-m", "qisa", command, "-"];
  if (expected !== undefined) {
    if (command === "run" || !/^[0-9a-f]{64}$/.test(expected)) throw new Error("Invalid reference");
    args.push("--expect", expected);
  }
  return new Promise((resolve, reject) => {
    const child = spawn(python, args, { shell: false, timeout, windowsHide: true });
    let output = "";
    child.on("error", reject);
    child.stdout.setEncoding("utf8").on("data", (chunk) => {
      output += chunk;
      if (output.length > 8388608) child.kill();
    });
    child.stderr.resume();
    child.stdin.on("error", reject);
    child.on("close", (code) => {
      if (code !== 0) return reject(new Error("QISA rejected the document or failed to run"));
      try {
        resolve({ raw: output, data: JSON.parse(output) });
      } catch (e) {
        reject(e);
      }
    });
    child.stdin.end(raw, "utf8");
  });
}
