import csv
import errno
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

import expense_tracker as e


def record(i=1, amount='12.50'):
    return e.Expense(str(i), '2026-12-01', 'Groceries', 'Food, café\nنمونه', 'Sample', Decimal(amount))


class AmountTests(unittest.TestCase):
    def test_formats(self):
        for raw in ('1234.50', '1.234,50', '1,234.50', '۱۲۳۴٫۵۰', '1234,50 €'):
            with self.subTest(raw=raw):
                self.assertEqual(e.parse_eur(raw), Decimal('1234.50'))
        self.assertEqual(e.format_eur(Decimal('1234.50')), '1.234,50 €')

    def test_invalid(self):
        for raw in ('', '0', '-1', 'NaN', 'Infinity', '1.001', 'text', '1e100'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                e.parse_eur(raw)


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'expenses.csv'
        self.store = e.CSVStore(self.path)
        self.assertEqual(self.store.load(), [])

    def test_schema_and_roundtrip(self):
        self.assertTrue(self.path.read_bytes().startswith(b'\xef\xbb\xbf'))
        self.store.append(record())
        self.assertEqual(self.store.load(), [record()])
        with self.path.open(encoding='utf-8-sig', newline='') as f:
            self.assertEqual(tuple(next(csv.reader(f))), e.COLUMNS)

    def test_append_preserves_existing_bytes(self):
        self.store.append(record())
        original = self.path.read_bytes()
        self.store.append(record(2))
        self.assertTrue(self.path.read_bytes().startswith(original))
        self.assertEqual(self.store.load(), [record(), record(2)])

    def test_edit_delete_and_backup(self):
        self.store.save([record(), record(2)])
        edited = record(1, '19.99')
        self.store.save([edited, record(2)])
        backup = self.path.with_name('backup.csv')
        self.store.backup(backup)
        self.assertEqual(backup.read_bytes(), self.path.read_bytes())
        self.store.save([edited])
        self.assertEqual(self.store.load(), [edited])
        self.assertEqual(e.CSVStore(backup).load(), [edited, record(2)])

    def test_external_change_blocks_save_append_backup(self):
        self.path.write_bytes(self.path.read_bytes() + b'\n')
        original = self.path.read_bytes()
        for op in (lambda: self.store.save([record()]), lambda: self.store.append(record()),
                   lambda: self.store.backup(self.path.with_name('backup.csv'))):
            with self.assertRaises(e.ExternalModificationError):
                op()
        self.assertEqual(self.path.read_bytes(), original)

    def test_corrupt_file_untouched(self):
        for payload in (b'wrong,header\n', b'id,date,category,description,payer,amount_eur\n1,no,food,,,2\n'):
            self.path.write_bytes(payload)
            with self.assertRaises(e.CSVFormatError):
                e.CSVStore(self.path).load()
            self.assertEqual(self.path.read_bytes(), payload)

    def test_duplicate_ids_rejected(self):
        self.store.save([record(), record()])
        with self.assertRaises(e.CSVFormatError):
            self.store.load()

    def test_failed_replace_preserves_original(self):
        self.store.append(record())
        original = self.path.read_bytes()
        with patch.object(e.os, 'replace', side_effect=OSError(errno.ENOSPC, 'disk full')):
            with self.assertRaises(OSError):
                self.store.save([record(2)])
        self.assertEqual(self.path.read_bytes(), original)
        self.assertFalse(list(self.path.parent.glob('.expenses_*.tmp')))

    def test_lock(self):
        with self.store._locked():
            with self.assertRaises(e.StoreBusyError):
                e.CSVStore(self.path).load()

    def test_100000_records(self):
        self.store.save([record(i) for i in range(100000)])
        original_size = self.path.stat().st_size
        self.store.append(record(100000))
        loaded = self.store.load()
        self.assertEqual(len(loaded), 100001)
        self.assertEqual(loaded[-1], record(100000))
        self.assertGreater(self.path.stat().st_size, original_size)
        self.assertEqual(e.PAGE_SIZE, 200)


class PathTests(unittest.TestCase):
    def test_macos_app_bundle(self):
        with patch.object(e.sys, 'frozen', True, create=True), patch.object(e.sys, 'platform', 'darwin'), patch.object(e.sys, 'executable', '/Applications/ExpenseTracker.app/Contents/MacOS/ExpenseTracker'):
            self.assertEqual(e.resolve_app_dir(), Path.home() / 'Library/Application Support/Euro Expense Tracker')

    def test_portable(self):
        with patch.object(e.sys, 'frozen', True, create=True), patch.object(e.sys, 'platform', 'win32'), patch.object(e.sys, 'executable', str(Path.cwd() / 'ExpenseTracker.exe')):
            self.assertEqual(e.resolve_app_dir(), Path.cwd().resolve())


if __name__ == '__main__':
    unittest.main()
