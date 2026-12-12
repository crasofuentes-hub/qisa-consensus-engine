# Local utilities

After installing the package from the repository root, run `python tools/export_trace_demo.py` and `python tools/verify_trace_json.py tools/_artifacts/trace_demo.json`. The compatibility verifier prints VALID or INVALID and returns 0 or 2. Use the package CLI to verify a full report and optionally check a trusted digest.

Run `python tools/build_portable.py` from the source tree to produce dist/QISA.pyz. Copy tools/start-windows.cmd alongside it as ABRIR-QISA.cmd. The launcher first checks the Windows Python launcher and then python on PATH. It never installs software.
