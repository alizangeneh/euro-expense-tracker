# Installation and upgrades

Download from the project's GitHub Releases page. Extract the entire archive before launching. The standard binaries are intended for 64-bit Windows 10/11, compatible x86-64 Linux systems (built on Ubuntu 22.04; glibc 2.35 or later is generally required), and macOS Intel/Apple Silicon (built on macOS 15; older releases are not guaranteed). Only the four CI runner targets are checked by the workflow. No installer is needed.

The release archive includes a quick-start text file and license notices. Complete documentation is available in the repository. Keep the macOS app bundle intact.

## Windows

1. Extract the Windows ZIP into a writable folder such as `Documents\EuroExpenseTracker`.
2. Double-click `ExpenseTracker.exe`.
3. If SmartScreen warns about an unknown publisher, verify the download origin and checksum. Windows binaries are not Authenticode-signed. Follow your organization's security policy; do not disable SmartScreen globally.

## Linux

Extract the `.tar.gz` into a writable directory. From a terminal in the extracted folder:

```bash
chmod +x ExpenseTracker
./ExpenseTracker
```

Requires a graphical desktop and compatible system libraries. `xdg-open` is used for the Open CSV folder button. If the binary does not run on an older distribution, run the source with its supported Python/Tkinter or build locally.

## macOS

Check **Apple menu > About This Mac** to choose Intel or Apple Silicon. Extract the matching ZIP, then move `ExpenseTracker.app` into Applications or a personal application folder. Double-click to launch. These builds are not Developer ID signed or notarized (PyInstaller may apply ad-hoc signing). macOS may block them. After verifying the release and checksum, use Apple's documented per-app approval under System Settings > Privacy & Security if available and permitted. Do not disable Gatekeeper globally. If blocked by policy, run from source instead.

## Check the downloaded asset

Compare its SHA-256 hash with the matching line in `SHA256SUMS.txt` from the same GitHub Release. A matching hash checks integrity, not publisher identity.

Windows PowerShell:

```powershell
Get-FileHash .\Euro-Expense-Tracker-v1.0.1-windows-x64.zip -Algorithm SHA256
```

Linux: `sha256sum <archive>`; macOS: `shasum -a 256 <archive>`. Substitute the actual filename.

## Upgrade without losing records

1. Close all application windows and back up your CSV separately.
2. On Windows/Linux replace only the old executable, or copy your existing `expenses.csv` into the new executable's folder before the first launch. Do not overwrite an existing data file blindly.
3. On macOS replace the `.app`; the data remains in Application Support. If upgrading an earlier script/portable version, copy the CSV manually as described in [DATA_FORMAT.md](DATA_FORMAT.md).
4. Open the new version and verify record counts and totals before deleting anything from the old installation.

To uninstall, remove the executable or app bundle. Keep or delete the separate CSV and backups according to your preference.
