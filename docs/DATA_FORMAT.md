# CSV storage and data safety

The schema is identical to the supplied application source:

```csv
id,date,category,description,payer,amount_eur
example-1,2026-12-01,Groceries,Sample purchase,Demo,12.50
```

The example is fictional. New files are UTF-8 with a BOM (for spreadsheet compatibility). Reads also accept UTF-8 without a BOM and the same column names in a different order. IDs must be unique and nonempty. Dates must be valid ISO dates, categories nonempty, and amounts positive finite decimals with at most two fractional digits. Category and payer are limited to 80 characters; description to 300. CSV quoting supports commas and multiline text. No database or schema migration is required.

## Locations

Source: script folder. Windows and Linux frozen executable: executable folder. Frozen macOS application bundle: `~/Library/Application Support/Euro Expense Tracker/`. A standalone non-bundled macOS executable keeps its portable behavior. The app creates its directory and CSV on first run if needed.

## Moving from an older macOS installation

Earlier source/portable builds stored data beside the script or executable. An old `.app` might have stored it inside `Contents/MacOS`. Close both versions. Make a separate backup; then copy the old `expenses.csv` into the Application Support directory shown above. If a CSV already exists there, compare the two files and do not overwrite or merge blindly. The new bundle does not automatically move data out of an old signed app or script directory.

## Guarantees and limits

- Adding a new record appends to the file; on a reported write failure the code attempts rollback to the original length.
- Editing/deleting rewrites to a temporary file before atomic replacement. A failed replacement leaves the original intact under normal filesystem behavior.
- Advisory file locks coordinate instances of the app, and file signatures detect many external changes. Other applications can ignore advisory locks. These mechanisms do not guarantee recovery after power loss, filesystem corruption, or simultaneous external writes.
- The loader rejects malformed or duplicate-ID records rather than silently dropping them.
- Records are kept in RAM for search and sorting; only one page is displayed. The included 100,000-record regression test checks storage, not a universal performance guarantee.
- Plain CSV is not encrypted. Use a protected user directory, backups, and device encryption where appropriate.

## Restore

Close every running app instance and spreadsheet editor. Copy the existing CSV to a safe place. Copy a known-good backup into the correct data folder and rename the copy `expenses.csv`. Launch and verify totals. If the file is corrupt, preserve it for recovery instead of deleting it.
