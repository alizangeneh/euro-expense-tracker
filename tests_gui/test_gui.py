import tempfile
import tkinter as tk
import unittest
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch
import expense_tracker as e

class GUITests(unittest.TestCase):
    def test_smoke(self):
        e.smoke_test()

    def test_pagination_filter_sort_edit_delete(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'expenses.csv'
            store = e.CSVStore(path)
            store.load()
            store.save([e.Expense(str(i), '2026-12-01', 'Groceries' if i < 201 else 'Rent', f'Sample {i}', 'Demo', Decimal(i+1)) for i in range(205)])
            with patch.object(e, 'CSV_FILE', path):
                root = tk.Tk()
                try:
                    app = e.ExpenseTracker(root)
                    root.update()
                    self.assertEqual(len(app.tree.get_children()), 200)
                    app._change_page(1)
                    self.assertEqual(len(app.tree.get_children()), 5)
                    app.filter_category_var.set('Rent')
                    app._refresh_table()
                    self.assertEqual(len(app.tree.get_children()), 4)
                    app._change_sort('amount')
                    self.assertEqual(app.tree.get_children()[0], '204')
                    app.tree.selection_set('204')
                    app._on_selection()
                    app.amount_var.set('9.99')
                    app._save_record()
                    self.assertEqual(next(x for x in app.records if x.id=='204').amount_eur, Decimal('9.99'))
                    app.tree.selection_set('204')
                    app._on_selection()
                    with patch.object(e.messagebox, 'askyesno', return_value=True):
                        app._delete_record()
                    self.assertEqual(len(app.store.load()), 204)
                    app._clear_filters()
                    app.search_var.set('Sample 123')
                    self.assertEqual(app.tree.get_children(), ('123',))
                finally:
                    root.destroy()
