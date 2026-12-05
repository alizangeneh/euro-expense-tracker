# Developer guide

The single-file app uses `Expense` (immutable row model), `CSVStore` (persistence, locks, backup), `CalendarPicker`, `PremiumButton` and `ExpenseTracker` (Tk UI). `resolve_app_dir()` preserves portable mode while handling macOS app bundles. No external runtime package is needed.

## Local development

Use Python 3.12 with Tcl/Tk support. From repository root:

```bash
python -m venv .venv
# Activate using your shell's normal venv command.
python -m pip install -r requirements-build.txt
python -m unittest discover -s tests -v
python -m unittest discover -s tests_gui -v
python expense_tracker.py --smoke-test
```

On headless Linux install `xvfb`, `xauth`, `python3-tk` and run the GUI commands via `xvfb-run -a`. The automated tests use temporary CSVs and fictional records. The smoke-test flag creates a disposable data folder, runs the actual Tk application and checks save, table, reload, date picker and chart startup. It does not use real expense data.

## Native packaging

Run `python scripts/build_release.py` on each target OS/architecture (PyInstaller is not a cross-compiler). Windows helper: `build_exe_windows.bat`. Linux/macOS helper: `bash build_unix.sh`. The helpers install the pinned build dependency. The spec uses one-file mode for Windows/Linux and a one-directory `.app` for macOS. PyInstaller collects Tk automatically; native smoke tests catch missing components. Build output goes to `dist/` and release archives to `release/`.

For a local headless environment where GUI testing is impossible, `--skip-smoke` is available for troubleshooting only; do not publish such a build as verified. CI never uses this flag.

## Compatibility rules

Keep English UI, existing CSV columns, positive two-decimal Decimal amounts, 200-row pages, safe append/replace and local data storage. Add regression tests before changing storage. Do not include real CSVs in fixtures, screenshots, commits, releases, or bug reports.

## Workflow

The build workflow runs four native matrix jobs on main branch pushes, PRs, manual dispatches and tags. Each runs the storage tests and frozen GUI smoke test; the Linux job additionally runs GUI regression tests. All four must succeed before the tagged release job can publish. Build jobs have read-only repository permission. Only the release job has contents write access. Update the VERSION and changelog for releases. See [PUBLISHING.md](PUBLISHING.md).
