# Euro Expense Tracker

A free, open-source desktop application for managing personal spending in euros. Built with Python and Tkinter, with a modern desktop interface and local CSV storage. No account, database, subscription, or internet connection is required to use the application.

[![Build, test and release](https://github.com/alizangeneh/euro-expense-tracker/actions/workflows/build-release.yml/badge.svg)](https://github.com/alizangeneh/euro-expense-tracker/actions/workflows/build-release.yml) [![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

![Euro Expense Tracker running on Linux with fictional demonstration records](assets/screenshot.png)

## Download

Visit [GitHub Releases](https://github.com/alizangeneh/euro-expense-tracker/releases). Choose the asset matching your system, extract it, and launch the application. No separate Python installation is needed for frozen releases.

| Platform | Release asset (v1.0.1 example) | Launch |
| --- | --- | --- |
| Windows x64 | `Euro-Expense-Tracker-v1.0.1-windows-x64.zip` | `ExpenseTracker.exe` |
| Linux x64 | `Euro-Expense-Tracker-v1.0.1-linux-x64.tar.gz` | `./ExpenseTracker` |
| macOS Intel | `Euro-Expense-Tracker-v1.0.1-macos-x64.zip` | `ExpenseTracker.app` |
| macOS Apple Silicon | `Euro-Expense-Tracker-v1.0.1-macos-arm64.zip` | `ExpenseTracker.app` |

The portable archives contain the executable (or complete macOS app bundle), `START_HERE.txt`, and license notices. Full documentation and screenshots remain here in the repository.

See the [installation guide](docs/INSTALL.md) for platform requirements, security prompts, and checksum verification. Releases are unsigned/unnotarized; native build compatibility is subject to the CI results and the OS version used to build the binaries.

## Features

- Add, edit and delete expenses in EUR with a graphical calendar, categories, description and optional payer.
- Search across entries, filter by month and category, and sort table columns.
- View totals, current-month spending, entry counts and filtered totals.
- Explore filtered spending charts by category and month (up to 12 latest months with entries).
- Navigate 200 records per page; storage is not limited to 200 rows.
- Automatic UTF-8 CSV storage, efficient append, atomic rewrite for edits/deletions, explicit backup and reload.
- Advisory file locking and detection of external changes, with English error messages.
- Local storage and no telemetry in the application source. No network service is required.

## Run from source

Python 3.12 is the recommended and CI build version. The original source targets Python 3.9+, but older interpreters are not part of this release's CI matrix. Tkinter must be installed with Python. On Debian/Ubuntu, install `python3-tk` if needed.

```bash
git clone https://github.com/alizangeneh/euro-expense-tracker.git
cd euro-expense-tracker
python -m tkinter
python expense_tracker.py
```

Use `python3` on systems where `python` is unavailable. Runtime dependencies are from the standard library only.

## Data and backups

| Mode | Data location |
| --- | --- |
| Source | Beside `expense_tracker.py` |
| Windows/Linux executable | Beside the executable (use a writable folder) |
| macOS `.app` | `~/Library/Application Support/Euro Expense Tracker/expenses.csv` |

Use **Open CSV folder** to locate the file. **Backup CSV** creates a timestamped backup in the same folder. Close the app before replacing the CSV from a backup. Keep separate backups in a safe location. The CSV is plain text, not encrypted. Never upload real financial records to GitHub. All CSV files are ignored by Git by default.

Existing CSV schema is unchanged: `id,date,category,description,payer,amount_eur`. See [data format and safety](docs/DATA_FORMAT.md) for details and macOS migration.

## Documentation

- [Installation and upgrading](docs/INSTALL.md)
- [User guide](docs/USER_GUIDE.md)
- [CSV format and data safety](docs/DATA_FORMAT.md)
- [Development and testing](docs/DEVELOPMENT.md)
- [First publication and automated releases](docs/PUBLISHING.md)
- [Local validation report](docs/VALIDATION.md)
- [Changelog](CHANGELOG.md), [Contributing](CONTRIBUTING.md), [Security](SECURITY.md), [Privacy](PRIVACY.md)

## Build and release

GitHub Actions runs tests, builds native executables and verifies that the frozen GUI starts and saves a disposable test expense. A version tag matching `VERSION` (for example `v1.0.1`) publishes all four verified packages and `SHA256SUMS.txt` in GitHub Releases. Branch builds and manual runs produce downloadable Actions artifacts without publishing a release. See [publishing instructions](docs/PUBLISHING.md).

## License

MIT. Free to use, modify and redistribute under the terms of [LICENSE](LICENSE). Bundled runtime components retain their own licenses; see [third-party notices](THIRD_PARTY_NOTICES.md).
