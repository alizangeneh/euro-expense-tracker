#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Euro Expense Tracker with automatic CSV storage.

Python 3.9+ | Python standard library only (Tkinter)
"""

from __future__ import annotations

import calendar
import csv
import errno
import io
import os
import shutil
import subprocess
import sys
import tempfile
import tkinter as tk
import uuid
import traceback
from contextlib import contextmanager
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from tkinter import messagebox, ttk
from tkinter import font as tkfont


# Portable builds use the executable directory, not PyInstaller temporary files.
# macOS .app bundles use Application Support; source mode uses the script directory.
def resolve_app_dir() -> Path:
    """Keep portable CSV behavior, except for a macOS application bundle."""
    if getattr(sys, "frozen", False):
        executable = Path(sys.executable).resolve()
        if sys.platform == "darwin" and any(part.endswith(".app") for part in executable.parts):
            return Path.home() / "Library" / "Application Support" / "Euro Expense Tracker"
        return executable.parent
    return Path(__file__).resolve().parent


APP_DIR = resolve_app_dir()

CSV_FILE = APP_DIR / "expenses.csv"
CSV_PATH = CSV_FILE  # Backwards-compatible alias for existing installations/tests.
PAGE_SIZE = 200       # Render only one page of rows; the CSV is not row-limited.
COLUMNS = ("id", "date", "category", "description", "payer", "amount_eur")
CATEGORIES = (
    "Groceries", "Rent", "Utilities and Internet", "Transport",
    "Education", "Clothing", "Health and Pharmacy", "Pet care",
    "Restaurants and Cafes", "Entertainment", "Other",
)
ALL_CATEGORIES = "All categories"
ALL_MONTHS = "All months"
FONT = "Segoe UI" if sys.platform == "win32" else "DejaVu Sans"
BG = "#F5F7FC"
WHITE = "#FFFFFF"
INK = "#1D2840"
MUTED = "#7A879C"
BLUE = "#635BEB"
BORDER = "#E4E9F3"
GREEN = "#13836F"
RED = "#C3475B"
SURFACE_TINT = "#FAFBFE"
SOFT_BLUE = "#F0EEFF"
SECONDARY = "#F0F3FA"
PURPLE_DARK = "#4E45D0"
GRAPH_COLORS = ("#635BEB", "#26B9A4", "#E1A04C", "#D776AB", "#5595DE", "#8D80DD")
PERSIAN_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")


def format_eur(value: Decimal) -> str:
    """German-style grouping: 1.234,56 €."""
    raw = f"{value:,.2f}"
    return raw.replace(",", "_").replace(".", ",").replace("_", ".") + " €"


def parse_eur(raw: str) -> Decimal:
    """Accept 12.50, 12,50, 1.234,50, 1,234.50, and Persian digits."""
    text = raw.translate(PERSIAN_DIGITS).strip().replace(" ", "")
    text = text.replace("\u00a0", "").replace("€", "").replace("EUR", "")
    text = text.replace("eur", "").replace("٫", ",").replace("٬", ".")
    if not text:
        raise ValueError("Enter an amount in euros, for example 12.50.")
    if "." in text and "," in text:
        if text.rfind(",") > text.rfind("."):
            text = text.replace(".", "").replace(",", ".")
        else:
            text = text.replace(",", "")
    elif "," in text:
        text = text.replace(",", ".")
    try:
        value = Decimal(text)
    except InvalidOperation as exc:
        raise ValueError("Enter a valid amount, for example 12.50 or 12,50.") from exc
    if not value.is_finite() or value <= 0:
        raise ValueError("The amount must be a positive, finite number.")
    try:
        amount = value.quantize(Decimal("0.01"))
    except InvalidOperation as exc:
        raise ValueError("The amount is too large. Enter a realistic amount in euros.") from exc
    if value != amount:
        raise ValueError("Use no more than two decimal places, for example 12.50.")
    return amount


class CSVFormatError(ValueError):
    """Invalid CSV content; never overwrite until the user fixes or restores it."""


class ExternalModificationError(RuntimeError):
    """CSV changed since the app last loaded/saved it."""


class StoreBusyError(RuntimeError):
    """A second instance is currently modifying/reading the CSV."""


def explain_error(error: BaseException, operation: str) -> str:
    """Give English, actionable diagnostics without changing the source file."""
    if isinstance(error, StoreBusyError):
        advice = ("Another Expense Tracker window may be using these records. "
                  "Close the other window, then use Reload CSV and try again.")
    elif isinstance(error, ExternalModificationError):
        advice = ("The CSV file was changed, moved, or deleted outside this window. "
                  "Use Reload CSV to see the latest contents, then retry. "
                  "If you edited the CSV in Excel, save and close Excel first.")
    elif isinstance(error, PermissionError):
        advice = ("Close the CSV file in Excel and check that the folder is writable. "
                  "If the EXE is in Program Files, Downloads with restricted access, "
                  "or another protected folder, move the EXE and CSV together "
                  "to a personal folder such as Documents\\ExpenseTracker. "
                  "Check antivirus/Controlled Folder Access if the error persists.")
    elif isinstance(error, (IsADirectoryError, NotADirectoryError)):
        advice = ("The CSV path is not a regular file. Rename any directory called "
                  "expenses.csv and place the EXE in a normal writable folder.")
    elif isinstance(error, OSError) and error.errno in (errno.ENOSPC, getattr(errno, "EDQUOT", -1)):
        advice = ("The disk is full or the storage quota was exceeded. "
                  "Free some space, confirm there is room for a temporary CSV, "
                  "and try again. Existing records have not been intentionally replaced.")
    elif isinstance(error, (CSVFormatError, csv.Error, UnicodeDecodeError)):
        advice = ("Check that expenses.csv is a UTF-8 CSV file with exactly these "
                  "columns: id,date,category,description,payer,amount_eur. "
                  "Close Excel, back up the problematic file before editing it, "
                  "or restore a known-good expenses_backup_*.csv file. "
                  "Do not delete the original until your expenses are recovered.")
    elif isinstance(error, FileNotFoundError):
        advice = ("Check that the folder and expenses.csv still exist. "
                  "If another program moved the CSV, restore it and use Reload CSV. "
                  "For a new installation, run the EXE from a writable folder.")
    elif isinstance(error, MemoryError):
        advice = ("The file may be too large for available RAM. Close memory-heavy "
                  "applications, use 64-bit Python/Windows, or split historical "
                  "CSV records into smaller archive files. Your source file is unchanged.")
    elif isinstance(error, OverflowError):
        advice = ("A numeric value is too large to display. Check recent amounts "
                  "in the CSV and correct any unrealistic entries after making a backup.")
    else:
        advice = ("Check the folder and file permissions, confirm there is free disk space, "
                  "then use Reload CSV. If the problem continues, make a copy of "
                  "expenses.csv before changing anything and report the error details.")
    return (f"{operation} failed.\n\nDetails: {type(error).__name__}: {error}"
            f"\n\nHow to fix:\n{advice}\n\nCSV location:\n{CSV_FILE}")


def show_operation_error(operation: str, error: BaseException) -> None:
    try:
        messagebox.showerror(f"{operation} failed", explain_error(error, operation))
    except tk.TclError:
        print(explain_error(error, operation), file=sys.stderr)


@dataclass(frozen=True)
class Expense:
    id: str
    date: str
    category: str
    description: str
    payer: str
    amount_eur: Decimal

    def csv_row(self) -> dict[str, str]:
        return {
            "id": self.id,
            "date": self.date,
            "category": self.category,
            "description": self.description,
            "payer": self.payer,
            "amount_eur": f"{self.amount_eur:.2f}",
        }

    @classmethod
    def from_csv(cls, row: dict[str, str], line_number: int) -> "Expense":
        try:
            # Empty and extra CSV columns are rejected; no silent data loss.
            if None in row or any(row.get(field) is None for field in COLUMNS):
                raise ValueError("wrong number of columns")
            d = date.fromisoformat(row["date"])
            amount = Decimal(row["amount_eur"])
            if not amount.is_finite() or amount <= 0:
                raise ValueError("amount must be positive")
            if amount != amount.quantize(Decimal("0.01")):
                raise ValueError("amount has more than two decimal places")
            if not row["id"] or not row["category"].strip():
                raise ValueError("missing ID or category")
            if len(row["category"]) > 80 or len(row["description"]) > 300 or len(row["payer"]) > 80:
                raise ValueError("category, description, or payer is too long")
            return cls(
                id=row["id"], date=d.isoformat(), category=row["category"],
                description=row["description"], payer=row["payer"], amount_eur=amount,
            )
        except (KeyError, TypeError, InvalidOperation, ValueError) as exc:
            raise CSVFormatError(f"Invalid data at CSV line {line_number}: {exc}") from exc


class CSVStore:
    """Streaming CSV reads, append for new rows, atomic edits and backups.

    Records remain in memory for sorting/filtering; only PAGE_SIZE rows are
    rendered in the GUI. Large files therefore depend on available system RAM.
    """

    def __init__(self, path: Path):
        self.path = path
        self.lock_path = path.with_name(".expenses.lock")
        self.last_signature: tuple[int, int, int] | None = None
        self.last_mtime_ns: int | None = None

    def _signature(self) -> tuple[int, int, int] | None:
        try:
            stat = self.path.stat()
        except FileNotFoundError:
            return None
        return (stat.st_mtime_ns, stat.st_size, stat.st_ctime_ns)

    def _update_signature(self) -> None:
        self.last_signature = self._signature()
        self.last_mtime_ns = self.last_signature[0] if self.last_signature else None

    @contextmanager
    def _locked(self):
        """Advisory cross-platform lock between instances of this application."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.lock_path.open("a+b") as lock_stream:
            if sys.platform == "win32":
                import msvcrt
                # Windows byte-range locking is more reliable with a real byte.
                if lock_stream.seek(0, os.SEEK_END) == 0:
                    lock_stream.write(b"\0")
                    lock_stream.flush()
                lock_stream.seek(0)
                try:
                    msvcrt.locking(lock_stream.fileno(), msvcrt.LK_NBLCK, 1)
                except OSError as exc:
                    raise StoreBusyError("The expense file is currently in use by another Expense Tracker window.") from exc
                try:
                    yield
                finally:
                    lock_stream.seek(0)
                    msvcrt.locking(lock_stream.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl
                try:
                    fcntl.flock(lock_stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                except OSError as exc:
                    raise StoreBusyError("The expense file is currently in use by another Expense Tracker window.") from exc
                try:
                    yield
                finally:
                    fcntl.flock(lock_stream.fileno(), fcntl.LOCK_UN)

    def _assert_not_modified(self) -> None:
        if self._signature() != self.last_signature:
            raise ExternalModificationError("expenses.csv changed since its last load/save.")

    def load(self) -> list[Expense]:
        with self._locked():
            if not self.path.exists():
                if self.last_signature is not None:
                    raise ExternalModificationError("expenses.csv disappeared after it was loaded.")
                # First start only: create a valid UTF-8-BOM CSV via atomic replace.
                self._write_atomic([], check_external=False)
            initial_signature = self._signature()
            seen = set()
            items: list[Expense] = []
            with self.path.open("r", encoding="utf-8-sig", newline="") as stream:
                reader = csv.DictReader(stream, strict=True)
                fields = reader.fieldnames
                if fields is None or len(fields) != len(COLUMNS) or set(fields) != set(COLUMNS):
                    raise CSVFormatError(
                        "CSV column names are incompatible. Required: " + ", ".join(COLUMNS)
                    )
                for row in reader:
                    line_number = reader.line_num
                    item = Expense.from_csv(row, line_number)
                    if item.id in seen:
                        raise CSVFormatError(f"Duplicate expense ID found at CSV line {line_number}.")
                    seen.add(item.id)
                    items.append(item)
            if self._signature() != initial_signature:
                raise ExternalModificationError(
                    "expenses.csv was modified while it was being read. Close Excel and retry."
                )
            self._update_signature()
            return items

    def _write_atomic(self, records, check_external: bool = True) -> None:
        """Call under the lock; do not replace an existing CSV until fully written."""
        if check_external:
            self._assert_not_modified()
        temp_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8-sig", newline="", delete=False,
                dir=str(self.path.parent), prefix=".expenses_", suffix=".tmp",
            ) as stream:
                temp_path = Path(stream.name)
                writer = csv.DictWriter(stream, fieldnames=COLUMNS)
                writer.writeheader()
                for record in records:
                    writer.writerow(record.csv_row())
                stream.flush()
                os.fsync(stream.fileno())
            # Another application (such as Excel) could change the original
            # while we prepare the replacement, even though our own instances
            # are locked. Refuse to overwrite those external changes.
            if check_external:
                self._assert_not_modified()
            os.replace(temp_path, self.path)
            self._update_signature()
        finally:
            if temp_path is not None:
                try:
                    temp_path.unlink(missing_ok=True)
                except OSError:
                    pass  # The original error must not be replaced by cleanup.

    def save(self, records: list[Expense], check_external: bool = True) -> None:
        """Atomic full rewrite for edits/deletes; no half-rewritten CSV."""
        with self._locked():
            self._write_atomic(records, check_external=check_external)

    def append(self, record: Expense) -> None:
        """O(1) file append, with rollback on a failed write / disk-full error.

        Editing/deleting still uses atomic replace. Appends support much larger
        record counts without rewriting the full file after every new expense.
        """
        with self._locked():
            self._assert_not_modified()
            # Use the csv module to quote commas/newlines consistently.
            output = io.StringIO(newline="")
            writer = csv.DictWriter(output, fieldnames=COLUMNS)
            writer.writerow(record.csv_row())
            row_bytes = output.getvalue().encode("utf-8")
            with self.path.open("r+b") as stream:
                stream.seek(0, os.SEEK_END)
                old_size = stream.tell()
                if old_size < 3:
                    raise CSVFormatError("The CSV file is missing its header.")
                stream.seek(-1, os.SEEK_END)
                last_byte = stream.read(1)
                payload = (b"" if last_byte in (b"\n", b"\r") else b"\r\n") + row_bytes
                stream.seek(0, os.SEEK_END)
                try:
                    written = stream.write(payload)
                    if written != len(payload):
                        raise OSError(errno.EIO, "Incomplete CSV append")
                    stream.flush()
                    os.fsync(stream.fileno())
                except OSError as error:
                    try:
                        stream.truncate(old_size)
                        stream.flush()
                        os.fsync(stream.fileno())
                        # The file is byte-for-byte back to its previous size.
                        # Its mtime still changed, so refresh the signature.
                        self._update_signature()
                    except OSError as rollback_error:
                        raise OSError(
                            f"CSV append failed: {error}. Automatic rollback also failed: "
                            f"{rollback_error}. Preserve the CSV and restore your backup if needed."
                        ) from error
                    raise
            self._update_signature()

    def backup(self, destination: Path) -> None:
        """Create a consistent copy, then atomically publish the backup file."""
        with self._locked():
            self._assert_not_modified()
            tmp: Path | None = None
            try:
                with tempfile.NamedTemporaryFile(mode="wb", delete=False,
                    dir=str(destination.parent), prefix=".backup_", suffix=".tmp") as target:
                    tmp = Path(target.name)
                    with self.path.open("rb") as source:
                        shutil.copyfileobj(source, target, length=1024 * 1024)
                    target.flush()
                    os.fsync(target.fileno())
                self._assert_not_modified()
                os.replace(tmp, destination)
            finally:
                if tmp is not None:
                    try:
                        tmp.unlink(missing_ok=True)
                    except OSError:
                        pass


class PremiumButton(tk.Canvas):
    """Accessible, rounded Tkinter button; draws its own appearance only.

    Rendering uses Tk Canvas so this project stays standard-library only.
    """

    VARIANTS = {
        "primary": (BLUE, PURPLE_DARK, WHITE, BLUE),
        "secondary": (SECONDARY, "#E5EBF5", INK, SECONDARY),
        "outline": (WHITE, "#F5F6FE", INK, BORDER),
        "danger": ("#FFF0F2", "#FFE2E8", RED, "#FADDE3"),
        "subtle": (SOFT_BLUE, "#E6E2FF", BLUE, SOFT_BLUE),
    }

    def __init__(self, parent, text, command, variant="primary", height=38,
                 compact=False):
        self.caption = text
        self.command = command
        self.variant = variant
        self.h = height
        self.hovered = False
        self.pressed = False
        self.focused = False
        self.font_obj = tkfont.Font(family=FONT, size=9 if compact else 10, weight="bold")
        desired = self.font_obj.measure(text) + (23 if compact else 34)
        super().__init__(parent, height=height, width=desired, bg=parent.cget("bg"),
                         highlightthickness=0, borderwidth=0, relief="flat",
                         cursor="hand2", takefocus=True)
        self.bind("<Configure>", self._draw)
        self.bind("<Enter>", self._enter)
        self.bind("<Leave>", self._leave)
        self.bind("<Button-1>", self._click)
        self.bind("<Key-Return>", self._click)
        self.bind("<Key-space>", self._click)
        self.bind("<FocusIn>", self._focus_in)
        self.bind("<FocusOut>", self._focus_out)

    def configure(self, cnf=None, **kwargs):
        if "text" in kwargs:
            self.caption = str(kwargs.pop("text"))
            self._draw()
        if "command" in kwargs:
            self.command = kwargs.pop("command")
        if "variant" in kwargs:
            self.variant = kwargs.pop("variant")
            self._draw()
        if cnf is None and not kwargs:
            return None
        return super().configure(cnf, **kwargs)

    config = configure

    def _focus_in(self, event=None):
        self.focused = True
        self._draw()

    def _focus_out(self, event=None):
        self.focused = False
        self._draw()

    def _enter(self, event=None):
        self.hovered = True
        self._draw()

    def _leave(self, event=None):
        self.hovered = False
        self._draw()

    def _click(self, event=None):
        if callable(self.command):
            self.command()
        return "break"

    def _draw(self, event=None):
        width = max(2, self.winfo_width())
        height = max(2, self.winfo_height())
        fill, hover, foreground, stroke = self.VARIANTS[self.variant]
        bg = hover if self.hovered else fill
        self.delete("all")
        margin = 1.6
        r = min(11, height / 2 - 2)
        x0, y0, x1, y1 = margin, margin, width-margin, height-margin
        # Arc-based rounded rectangles avoid installing a theming library.
        self.create_polygon(x0+r,y0, x1-r,y0, x1,y0+r, x1,y1-r,
                            x1-r,y1, x0+r,y1, x0,y1-r, x0,y0+r,
                            smooth=True, splinesteps=16, fill=bg,
                            outline=(BLUE if self.focused else stroke),
                            width=(2 if self.focused else 1))
        self.create_text(width / 2, height / 2, text=self.caption,
                         font=self.font_obj, fill=foreground, anchor="center")


class CalendarPicker(tk.Toplevel):
    """A simple Gregorian calendar; no external dependencies."""

    def __init__(self, parent: tk.Tk, anchor: tk.Widget, initial: str,
                 on_select, on_close) -> None:
        super().__init__(parent)
        self.on_select = on_select
        self.on_close = on_close
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.title("Choose a date")
        self.configure(bg=WHITE)
        self.resizable(False, False)
        self.transient(parent)
        try:
            chosen = date.fromisoformat(initial)
        except ValueError:
            chosen = date.today()
        # The spinbox offers a practical range; hand-entered CSV dates are untouched.
        if not 1900 <= chosen.year <= 2100:
            chosen = date.today()
        self.chosen = chosen
        self.year = chosen.year
        self.month = chosen.month
        self.month_names = list(calendar.month_name)[1:]
        self.month_var = tk.StringVar(value=self.month_names[self.month - 1])
        self.year_var = tk.StringVar(value=str(self.year))

        panel = tk.Frame(self, bg=WHITE, padx=18, pady=16)
        panel.pack(fill="both", expand=True)
        header = tk.Frame(panel, bg=WHITE)
        header.pack(fill="x", pady=(0, 13))
        self._nav_button(header, "‹", self.previous_month).pack(side="left")
        self._nav_button(header, "›", self.next_month).pack(side="right")
        months = ttk.Combobox(header, width=11, state="readonly", justify="center",
                              textvariable=self.month_var, values=self.month_names)
        months.pack(side="left", padx=(9, 5))
        months.bind("<<ComboboxSelected>>", self.change_month)
        self.year_spin = ttk.Spinbox(header, from_=1900, to=2100, width=6,
                                     justify="center", textvariable=self.year_var,
                                     command=self.change_year)
        self.year_spin.pack(side="left")
        self.year_spin.bind("<Return>", self.change_year)
        self.year_spin.bind("<FocusOut>", self.change_year)

        grid = tk.Frame(panel, bg=WHITE)
        grid.pack()
        for col, name in enumerate(("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")):
            tk.Label(grid, text=name, bg=WHITE, fg=MUTED, font=(FONT, 9, "bold"),
                     width=5).grid(row=0, column=col, pady=(0, 5))
        self.day_buttons = []
        for index in range(42):
            btn = tk.Button(grid, text="", font=(FONT, 10), width=4, height=1,
                            relief="flat", borderwidth=0, bg=WHITE, fg=INK,
                            cursor="hand2", padx=5, pady=6,
                            activebackground=SOFT_BLUE)
            btn.grid(row=1 + index // 7, column=index % 7, padx=1, pady=1)
            self.day_buttons.append(btn)

        footer = tk.Frame(panel, bg=WHITE)
        footer.pack(fill="x", pady=(10, 0))
        self._nav_button(footer, "Cancel", self.close).pack(side="left")
        self._nav_button(footer, "Today", lambda: self.choose(date.today())).pack(side="right")
        self.draw_days()
        self.bind("<Escape>", lambda _: self.close())
        self.update_idletasks()
        width, height = self.winfo_reqwidth(), self.winfo_reqheight()
        # Keep the calendar inside the visible screen when the main window is
        # maximized or positioned near the screen edge.
        x = anchor.winfo_rootx() + anchor.winfo_width() - width
        y = anchor.winfo_rooty() + anchor.winfo_height() + 4
        screen_x = self.winfo_vrootx()
        screen_y = self.winfo_vrooty()
        screen_right = screen_x + self.winfo_vrootwidth()
        screen_bottom = screen_y + self.winfo_vrootheight()
        x = max(screen_x, min(x, screen_right - width))
        if y + height > screen_bottom:
            y = anchor.winfo_rooty() - height - 4
        y = max(screen_y, min(y, screen_bottom - height))
        self.geometry(f"+{x}+{y}")
        self.focus_set()

    @staticmethod
    def _nav_button(parent, text, command):
        return tk.Button(parent, text=text, command=command, bg=SOFT_BLUE, fg=BLUE,
                         relief="flat", cursor="hand2", padx=11, pady=7,
                         font=(FONT, 9, "bold"), activebackground="#E6E2FF")

    def draw_days(self) -> None:
        weeks = calendar.monthcalendar(self.year, self.month)
        days = [day for week in weeks for day in week]
        days += [0] * (42 - len(days))
        for day, button in zip(days, self.day_buttons):
            if day == 0:
                button.configure(text="", state="disabled", bg=WHITE, command=lambda: None)
                continue
            selected = (self.year, self.month, day) == (
                self.chosen.year, self.chosen.month, self.chosen.day)
            today = (self.year, self.month, day) == (
                date.today().year, date.today().month, date.today().day)
            bg = BLUE if selected else (SOFT_BLUE if today else WHITE)
            fg = WHITE if selected else (BLUE if today else INK)
            button.configure(text=str(day), state="normal", bg=bg, fg=fg,
                             command=lambda d=day: self.choose_day(d))

    def show_month(self, year: int, month: int) -> None:
        if not 1900 <= year <= 2100:
            return
        self.year, self.month = year, month
        self.year_var.set(str(year))
        self.month_var.set(self.month_names[month - 1])
        self.draw_days()

    def previous_month(self) -> None:
        self.change_year()
        self.show_month(self.year - (self.month == 1), (self.month - 2) % 12 + 1)

    def next_month(self) -> None:
        self.change_year()
        self.show_month(self.year + (self.month == 12), self.month % 12 + 1)

    def change_month(self, _event=None) -> None:
        wanted_month = self.month_names.index(self.month_var.get()) + 1
        self.change_year()
        self.show_month(self.year, wanted_month)

    def change_year(self, _event=None) -> None:
        try:
            new_year = int(self.year_var.get())
        except ValueError:
            new_year = self.year
        if 1900 <= new_year <= 2100:
            self.show_month(new_year, self.month)
        else:
            self.year_var.set(str(self.year))

    def choose_day(self, day: int) -> None:
        # Apply a year typed into the spinbox even if Enter was not pressed.
        self.change_year()
        self.choose(date(self.year, self.month, day))

    def choose(self, chosen: date) -> None:
        self.on_select(chosen.isoformat())
        self.close()

    def close(self) -> None:
        if self.winfo_exists():
            self.destroy()
        self.on_close()


class ExpenseTracker:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.store = CSVStore(CSV_FILE)
        self.records = self.store.load()
        self.selected_id: str | None = None
        self.sort_field = "date"
        self.sort_reverse = True
        self.page_index = 0

        self.date_var = tk.StringVar(value=date.today().isoformat())
        self.amount_var = tk.StringVar()
        self.category_var = tk.StringVar(value=CATEGORIES[0])
        self.description_var = tk.StringVar()
        self.payer_var = tk.StringVar()
        self.search_var = tk.StringVar()
        self.filter_category_var = tk.StringVar(value=ALL_CATEGORIES)
        self.filter_month_var = tk.StringVar(value=ALL_MONTHS)
        self.total_var = tk.StringVar()
        self.month_total_var = tk.StringVar()
        self.count_var = tk.StringVar()
        self.footer_var = tk.StringVar()
        self.edit_var = tk.StringVar(value="New expense")

        self._configure_style()
        self._build_ui()
        self._refresh_table()
        self.search_var.trace_add("write", self._search_changed)
        self.root.bind("<Configure>", self._on_root_resize, add="+")
        self.root.after_idle(lambda: self._set_header_layout(
            compact=self.root.winfo_width() < 930))

    def _configure_style(self) -> None:
        self.root.title("Euro Expense Tracker")
        self.root.geometry("1220x770")
        self.root.minsize(950, 650)
        self.root.configure(bg=BG)
        self.root.option_add("*Font", (FONT, 10))
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure("TEntry", padding=(11, 9), fieldbackground=SURFACE_TINT,
                        foreground=INK, bordercolor=BORDER, lightcolor=BORDER,
                        darkcolor=BORDER, insertcolor=INK)
        style.map("TEntry", bordercolor=[("focus", BLUE)])
        style.configure("TCombobox", padding=(10, 8), fieldbackground=SURFACE_TINT,
                        foreground=INK, background=SURFACE_TINT, arrowcolor=MUTED,
                        bordercolor=BORDER, lightcolor=BORDER, darkcolor=BORDER,
                        selectbackground=SURFACE_TINT, selectforeground=INK)
        style.map("TCombobox", fieldbackground=[("readonly", SURFACE_TINT)],
                  background=[("readonly", SURFACE_TINT)],
                  foreground=[("readonly", INK)],
                  bordercolor=[("focus", BLUE)], arrowcolor=[("readonly", MUTED)])
        style.configure("TSpinbox", padding=6, foreground=INK, fieldbackground=WHITE,
                        background=WHITE, bordercolor=BORDER)
        style.configure("Treeview", font=(FONT, 10), rowheight=38, background=WHITE,
                        fieldbackground=WHITE, foreground=INK, borderwidth=0,
                        relief="flat")
        style.configure("Treeview.Heading", font=(FONT, 9, "bold"),
                        background="#F4F6FB", foreground="#6C7891",
                        padding=(10, 13), relief="flat", borderwidth=0)
        style.map("Treeview.Heading", background=[("active", "#EFF1FC")],
                  foreground=[("active", INK)])
        style.map("Treeview", background=[("selected", SOFT_BLUE)],
                  foreground=[("selected", INK)])
        style.configure("Vertical.TScrollbar", background="#D8DEEB", troughcolor=WHITE,
                        arrowcolor=MUTED, bordercolor=WHITE, width=10)
        style.configure("Horizontal.TScrollbar", background="#D8DEEB", troughcolor=WHITE,
                        arrowcolor=MUTED, bordercolor=WHITE)

    def _button(self, parent: tk.Widget, title: str, command, bg: str = BLUE,
                fg: str = WHITE, **pack_opts) -> PremiumButton:
        # The existing callbacks and placement semantics stay exactly the same.
        variant = "primary" if bg == BLUE else ("danger" if fg == RED else
                   ("subtle" if fg == BLUE else "secondary"))
        button = PremiumButton(parent, title, command, variant=variant)
        button.pack(**pack_opts)
        return button

    def _build_ui(self) -> None:
        # Brand / toolbar. The existing responsive layout handler manages these two groups.
        head = tk.Frame(self.root, bg=BG)
        head.pack(fill="x", padx=25, pady=(20, 17))
        self.header_titles = tk.Frame(head, bg=BG)
        emblem = tk.Frame(self.header_titles, bg=BLUE, width=47, height=47)
        emblem.pack(side="left", padx=(0, 12))
        emblem.pack_propagate(False)
        tk.Label(emblem, text="€", bg=BLUE, fg=WHITE,
                 font=(FONT, 23, "bold")).pack(expand=True)
        name_area = tk.Frame(self.header_titles, bg=BG)
        name_area.pack(side="left")
        tk.Label(name_area, text="Expense Tracker", bg=BG, fg=INK,
                 font=(FONT, 21, "bold")).pack(anchor="w")
        tk.Label(name_area, text="PERSONAL SPENDING  /  LOCAL CSV STORAGE", bg=BG,
                 fg=MUTED, font=(FONT, 8, "bold")).pack(anchor="w", pady=(2, 0))

        self.header_actions = tk.Frame(head, bg=BG)
        self._button(self.header_actions, "Backup CSV", self._backup,
                     bg=SECONDARY, fg=INK, side="right", padx=(7, 0))
        self._button(self.header_actions, "Reload CSV", self._reload,
                     bg=SECONDARY, fg=INK, side="right", padx=(7, 0))
        self._button(self.header_actions, "Open CSV folder", self._open_folder,
                     bg=SECONDARY, fg=INK, side="right")
        self._header_compact = None
        self._set_header_layout(compact=False)

        cards = tk.Frame(self.root, bg=BG)
        cards.pack(fill="x", padx=25, pady=(0, 17))
        self._stat_card(cards, "Total expenses", self.total_var, 0)
        self._stat_card(cards, "This month", self.month_total_var, 1)
        self._stat_card(cards, "Expense entries", self.count_var, 2)

        # Reserve status area before stretching the two main panes.
        status = tk.Frame(self.root, bg=BG)
        status.pack(side="bottom", fill="x", padx=26, pady=(0, 13))
        tk.Label(status, text="●  Stored on this computer", bg=BG, fg=GREEN,
                 font=(FONT, 9)).pack(side="left")
        tk.Label(status, textvariable=self.footer_var, bg=BG, fg=MUTED,
                 font=(FONT, 9), anchor="e").pack(side="right")

        body = tk.PanedWindow(self.root, orient="horizontal", sashwidth=8,
                              bg=BG, borderwidth=0, relief="flat", opaqueresize=True)
        body.pack(fill="both", expand=True, padx=25, pady=(0, 15))
        form_panel = tk.Frame(body, bg=WHITE, highlightbackground=BORDER,
                              highlightthickness=1, width=328)
        form_canvas = tk.Canvas(form_panel, bg=WHITE, highlightthickness=0, bd=0)
        # The primary actions are pinned below the scrolling fields. This keeps
        # Save/Edit/Delete visible even at the minimum window height.
        action_footer = tk.Frame(form_panel, bg=WHITE, padx=17, pady=11)
        action_footer.pack(side="bottom", fill="x")
        form_scroll = ttk.Scrollbar(form_panel, orient="vertical", command=form_canvas.yview)
        form_canvas.configure(yscrollcommand=form_scroll.set)
        form_scroll.pack(side="right", fill="y")
        form_canvas.pack(side="left", fill="both", expand=True)
        form_content = tk.Frame(form_canvas, bg=WHITE, padx=20, pady=19)
        form_window = form_canvas.create_window((0, 0), window=form_content, anchor="nw")
        form_content.bind("<Configure>", lambda _: form_canvas.configure(
            scrollregion=form_canvas.bbox("all")))
        form_canvas.bind("<Configure>", lambda e: form_canvas.itemconfigure(
            form_window, width=e.width))
        body.add(form_panel, minsize=284, width=328)
        self._make_form(form_content)
        self._make_form_actions(action_footer)

        table_panel = tk.Frame(body, bg=WHITE, highlightbackground=BORDER,
                               highlightthickness=1, padx=20, pady=18)
        body.add(table_panel, minsize=510)
        self._make_table(table_panel)

    def _on_root_resize(self, event) -> None:
        if event.widget is self.root:
            self._set_header_layout(compact=event.width < 930)

    def _set_header_layout(self, compact: bool) -> None:
        if self._header_compact is compact:
            return
        self._header_compact = compact
        self.header_titles.pack_forget()
        self.header_actions.pack_forget()
        if compact:
            self.header_titles.pack(side="top", fill="x", anchor="w")
            self.header_actions.pack(side="top", fill="x", pady=(10, 0))
        else:
            self.header_titles.pack(side="left", anchor="w")
            self.header_actions.pack(side="right", anchor="e")

    def _on_filter_resize(self, event) -> None:
        # Filter selectors now occupy their own row and fit the minimum pane.
        # Kept as a named layout hook for compatibility with this edition.
        pass

    def _stat_card(self, parent: tk.Frame, heading: str, value: tk.StringVar, column: int) -> None:
        card = tk.Frame(parent, bg=WHITE, highlightbackground=BORDER,
                        highlightthickness=1, padx=17, pady=13)
        card.grid(row=0, column=column, sticky="nsew", padx=(0, 12) if column < 2 else 0)
        parent.grid_columnconfigure(column, weight=1, uniform="cards")
        chip_colors = (("#F1EEFF", BLUE, "€"), ("#E8F8F3", GREEN, "↗"),
                       ("#FFF4E6", "#BB843C", "≡"))
        chip_bg, chip_fg, symbol = chip_colors[column]
        chip = tk.Label(card, text=symbol, bg=chip_bg, fg=chip_fg,
                        font=(FONT, 16, "bold"), width=3, height=2)
        chip.pack(side="right", padx=(6, 0))
        content = tk.Frame(card, bg=WHITE)
        content.pack(side="left", fill="x", expand=True)
        tk.Label(content, text=heading, bg=WHITE, fg=MUTED,
                 font=(FONT, 9)).pack(anchor="w")
        tk.Label(content, textvariable=value, bg=WHITE, fg=INK,
                 font=(FONT, 19, "bold")).pack(anchor="w", pady=(4, 0))

    def _form_field(self, parent: tk.Widget, title: str, variable: tk.StringVar,
                    values=None) -> tk.Widget:
        tk.Label(parent, text=title, bg=WHITE, fg="#46536B",
                 font=(FONT, 9, "bold")).pack(anchor="w", pady=(12, 6))
        if values is not None:
            widget = ttk.Combobox(parent, textvariable=variable, values=values,
                                  justify="left")
        else:
            widget = ttk.Entry(parent, textvariable=variable, justify="left")
        widget.pack(fill="x")
        return widget

    def _make_form(self, parent: tk.Frame) -> None:
        tk.Label(parent, text="Add / Edit expense", bg=WHITE, fg=INK,
                 font=(FONT, 15, "bold")).pack(anchor="w")
        tk.Label(parent, textvariable=self.edit_var, bg=WHITE, fg=BLUE,
                 font=(FONT, 9, "bold")).pack(anchor="w", pady=(4, 12))
        tk.Frame(parent, bg=BORDER, height=1).pack(fill="x", pady=(0, 6))

        date_row = tk.Frame(parent, bg=WHITE)
        date_row.pack(fill="x")
        tk.Label(date_row, text="Date (YYYY-MM-DD)", bg=WHITE, fg="#46536B",
                 font=(FONT, 9, "bold")).pack(side="left", pady=(9, 6))
        tk.Button(date_row, text="Today", bg=SOFT_BLUE, fg=BLUE,
                  command=lambda: self.date_var.set(date.today().isoformat()),
                  relief="flat", font=(FONT, 9, "bold"), padx=9, pady=4,
                  activebackground="#E6E2FF", bd=0, cursor="hand2").pack(side="right", pady=(6, 4))
        date_control = tk.Frame(parent, bg=WHITE)
        date_control.pack(fill="x")
        PremiumButton(date_control, "Calendar", self._open_date_picker,
                      variant="subtle", height=37, compact=True).pack(side="right", padx=(7, 0))
        self.date_input = ttk.Entry(date_control, textvariable=self.date_var,
                                    justify="left", width=12, state="readonly")
        self.date_input.pack(side="left", fill="x", expand=True)
        self.date_input.bind("<Button-1>", self._open_date_picker)
        self.amount_input = self._form_field(parent, "Amount (€), e.g. 12,50", self.amount_var)
        self._form_field(parent, "Category", self.category_var, CATEGORIES)
        self._form_field(parent, "Description", self.description_var)
        self._form_field(parent, "Paid by (optional)", self.payer_var)
        tk.Label(parent, text="Example: groceries, rent, food, transport",
                 bg=WHITE, fg=MUTED, wraplength=275, justify="left",
                 font=(FONT, 9)).pack(anchor="w", pady=(12, 14))
        self.amount_input.focus_set()

    def _make_form_actions(self, parent: tk.Frame) -> None:
        tk.Frame(parent, bg=BORDER, height=1).pack(fill="x", pady=(0, 9))
        self.save_button = self._button(parent, "Add expense and save CSV", self._save_record,
                                        fill="x")
        self._button(parent, "New / Cancel edit", self._reset_form,
                     bg=SECONDARY, fg=INK, fill="x", pady=(7, 0))
        self._button(parent, "Delete selected expense", self._delete_record,
                     bg="#FFF0F2", fg=RED, fill="x", pady=(7, 0))

    def _open_date_picker(self, _event=None) -> None:
        existing = getattr(self, "date_picker", None)
        if existing is not None and existing.winfo_exists():
            existing.lift()
            existing.focus_set()
            return
        self.date_picker = CalendarPicker(
            self.root, self.date_input, self.date_var.get(), self.date_var.set,
            self._date_picker_closed,
        )

    def _date_picker_closed(self) -> None:
        self.date_picker = None

    def _make_table(self, parent: tk.Frame) -> None:
        top = tk.Frame(parent, bg=WHITE)
        top.pack(fill="x", pady=(0, 17))
        heading = tk.Frame(top, bg=WHITE)
        heading.pack(side="left")
        tk.Label(heading, text="Expense records", bg=WHITE, fg=INK,
                 font=(FONT, 15, "bold")).pack(anchor="w")
        tk.Label(heading, text="View, filter and manage your transactions", bg=WHITE,
                 fg=MUTED, font=(FONT, 9)).pack(anchor="w", pady=(3, 0))
        self._button(top, "Expense charts", self._open_chart, side="right")

        search_frame = tk.Frame(parent, bg=WHITE)
        search_frame.pack(fill="x", pady=(0, 13))
        # Clear filters sits beside search, leaving the filter controls on one row
        # at smaller window widths and more space for visible table records.
        self.clear_filter_group = tk.Frame(search_frame, bg=WHITE)
        self._button(self.clear_filter_group, "Clear filters", self._clear_filters,
                     bg=SECONDARY, fg=INK, side="left")
        self.clear_filter_group.pack(side="right", padx=(10, 0))
        tk.Label(search_frame, text="Search", bg=WHITE, fg="#46536B",
                 font=(FONT, 9, "bold")).pack(side="left", padx=(0, 12))
        search_entry = ttk.Entry(search_frame, textvariable=self.search_var, justify="left")
        search_entry.pack(side="left", fill="x", expand=True)

        self.filters_frame = tk.Frame(parent, bg=WHITE)
        self.filters_frame.pack(fill="x", pady=(0, 14))
        self.filter_choices = tk.Frame(self.filters_frame, bg=WHITE)
        tk.Label(self.filter_choices, text="Month", bg=WHITE, fg=MUTED,
                 font=(FONT, 9)).pack(side="left", padx=(0, 7))
        self.month_filter = ttk.Combobox(self.filter_choices, state="readonly",
                                         textvariable=self.filter_month_var, width=13,
                                         justify="left")
        self.month_filter.pack(side="left", padx=(0, 14))
        self.month_filter.bind("<<ComboboxSelected>>", lambda _: self._refresh_table())
        tk.Label(self.filter_choices, text="Category", bg=WHITE, fg=MUTED,
                 font=(FONT, 9)).pack(side="left", padx=(0, 7))
        self.category_filter = ttk.Combobox(self.filter_choices, state="readonly",
                                            textvariable=self.filter_category_var, width=19,
                                            justify="left")
        self.category_filter.pack(side="left")
        self.category_filter.bind("<<ComboboxSelected>>", lambda _: self._refresh_table())
        self._filter_compact = False
        self.filter_choices.pack(side="left")

        table_wrap = tk.Frame(parent, bg=WHITE)
        self.table_wrap = table_wrap
        table_wrap.pack(fill="both", expand=True)
        column_details = (
            ("date", "Date", 108, "center"),
            ("category", "Category", 190, "w"),
            ("description", "Description", 204, "w"),
            ("payer", "Paid by", 100, "w"),
            ("amount", "Amount (€)", 126, "e"),
        )
        self.tree = ttk.Treeview(table_wrap, columns=[row[0] for row in column_details],
                                 show="headings", selectmode="browse")
        for key, name, width, anchor in column_details:
            self.tree.heading(key, text=name, command=lambda k=key: self._change_sort(k))
            self.tree.column(key, width=width, minwidth=75, anchor=anchor,
                             stretch=(key == "description"))
        vscroll = ttk.Scrollbar(table_wrap, orient="vertical", command=self.tree.yview)
        hscroll = ttk.Scrollbar(table_wrap, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vscroll.set, xscrollcommand=hscroll.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        vscroll.grid(row=0, column=1, sticky="ns")
        hscroll.grid(row=1, column=0, sticky="ew")
        table_wrap.rowconfigure(0, weight=1)
        table_wrap.columnconfigure(0, weight=1)
        self.tree.tag_configure("even", background="#F8F9FE")
        self.tree.tag_configure("odd", background=WHITE)
        self.tree.bind("<<TreeviewSelect>>", self._on_selection)
        self.page_bar = tk.Frame(parent, bg=WHITE)
        self._button(self.page_bar, "Previous page", lambda: self._change_page(-1),
                     bg=SECONDARY, fg=INK, side="left")
        self.page_label = tk.Label(self.page_bar, text="", bg=WHITE, fg=MUTED,
                                   font=(FONT, 9), padx=10)
        self.page_label.pack(side="left")
        self._button(self.page_bar, "Next page", lambda: self._change_page(1),
                     bg=SECONDARY, fg=INK, side="left")
        tk.Label(parent, text="Select a row to edit or delete it.",
                 bg=WHITE, fg=MUTED, font=(FONT, 9)).pack(anchor="w", pady=(11, 0))

    def _search_changed(self, *_args) -> None:
        self.page_index = 0
        self._refresh_table()

    def _change_page(self, direction: int) -> None:
        self.page_index = max(0, self.page_index + direction)
        self._refresh_table()

    def _get_visible(self) -> list[Expense]:
        category = self.filter_category_var.get()
        month = self.filter_month_var.get()
        search = self.search_var.get().strip().casefold()
        found = []
        for item in self.records:
            if category != ALL_CATEGORIES and item.category != category:
                continue
            if month != ALL_MONTHS and item.date[:7] != month:
                continue
            if search and search not in (
                f"{item.date} {item.category} {item.description} {item.payer} "
                f"{item.amount_eur} {format_eur(item.amount_eur)}"
            ).casefold():
                continue
            found.append(item)
        key = self.sort_field
        if key == "amount":
            found.sort(key=lambda x: (x.amount_eur, x.date), reverse=self.sort_reverse)
        elif key == "date":
            found.sort(key=lambda x: (x.date, x.id), reverse=self.sort_reverse)
        else:
            attribute = "amount_eur" if key == "amount" else key
            found.sort(key=lambda x: str(getattr(x, attribute)).casefold(), reverse=self.sort_reverse)
        return found

    def _refresh_table(self, reveal_id: str | None = None) -> None:
        categories = [ALL_CATEGORIES] + sorted({item.category for item in self.records})
        months = [ALL_MONTHS] + sorted({item.date[:7] for item in self.records}, reverse=True)
        self.category_filter.configure(values=categories)
        self.month_filter.configure(values=months)
        if self.filter_category_var.get() not in categories:
            self.filter_category_var.set(ALL_CATEGORIES)
        if self.filter_month_var.get() not in months:
            self.filter_month_var.set(ALL_MONTHS)

        visible = self._get_visible()
        page_count = max(1, (len(visible) + PAGE_SIZE - 1) // PAGE_SIZE)
        if reveal_id is not None:
            for index, record in enumerate(visible):
                if record.id == reveal_id:
                    self.page_index = index // PAGE_SIZE
                    break
        self.page_index = min(max(0, self.page_index), page_count - 1)
        start = self.page_index * PAGE_SIZE
        page_records = visible[start:start + PAGE_SIZE]
        self.tree.delete(*self.tree.get_children())
        for idx, item in enumerate(page_records):
            self.tree.insert("", "end", iid=item.id,
                             values=(item.date, item.category, item.description,
                                     item.payer or "—", format_eur(item.amount_eur)),
                             tags=("even" if idx % 2 == 0 else "odd",))
        if self.selected_id and self.tree.exists(self.selected_id):
            self.tree.selection_set(self.selected_id)
        else:
            self.tree.selection_remove(self.tree.selection())

        if page_count > 1:
            self.page_label.configure(text=f"Page {self.page_index+1:,} of {page_count:,}  "
                                           f"({start+1:,}–{start+len(page_records):,} of {len(visible):,})")
            if not self.page_bar.winfo_manager():
                # Above the table rather than below it: always visible even at
                # the minimum 950x650 window size.
                self.page_bar.pack(fill="x", pady=(0, 8), before=self.table_wrap)
        else:
            self.page_bar.pack_forget()

        total = sum((i.amount_eur for i in self.records), Decimal("0"))
        current_month = date.today().isoformat()[:7]
        monthly = sum((i.amount_eur for i in self.records if i.date[:7] == current_month), Decimal("0"))
        shown = sum((i.amount_eur for i in visible), Decimal("0"))
        self.total_var.set(format_eur(total))
        self.month_total_var.set(format_eur(monthly))
        self.count_var.set(f"{len(self.records):,}")
        self.footer_var.set(f"Visible expenses: {len(visible):,}   |   Filtered total: {format_eur(shown)}")

    def _change_sort(self, key: str) -> None:
        if self.sort_field == key:
            self.sort_reverse = not self.sort_reverse
        else:
            self.sort_field = key
            self.sort_reverse = (key in ("date", "amount"))
        self.page_index = 0
        self._refresh_table()

    def _on_selection(self, _event=None) -> None:
        selected = self.tree.selection()
        if not selected:
            return
        item_id = selected[0]
        item = next((x for x in self.records if x.id == item_id), None)
        if item is None:
            return
        self.selected_id = item.id
        self.date_var.set(item.date)
        self.amount_var.set(f"{item.amount_eur:.2f}")
        self.category_var.set(item.category)
        self.description_var.set(item.description)
        self.payer_var.set(item.payer)
        self.edit_var.set("Editing selected expense")
        self.save_button.configure(text="Save expense changes")

    def _reset_form(self) -> None:
        self.selected_id = None
        self.date_var.set(date.today().isoformat())
        self.amount_var.set("")
        self.category_var.set(CATEGORIES[0])
        self.description_var.set("")
        self.payer_var.set("")
        self.edit_var.set("New expense")
        self.save_button.configure(text="Add expense and save CSV")
        self.tree.selection_remove(self.tree.selection())
        self.amount_input.focus_set()

    def _save_record(self) -> None:
        try:
            date_str = date.fromisoformat(self.date_var.get().translate(PERSIAN_DIGITS).strip()).isoformat()
        except (ValueError, TypeError):
            messagebox.showerror("Invalid date", "Select a valid date using Calendar (YYYY-MM-DD).")
            return
        try:
            amount = parse_eur(self.amount_var.get())
        except ValueError as exc:
            messagebox.showerror("Invalid amount", str(exc) + "\n\nHow to fix: Enter a positive euro amount, e.g. 12.50.")
            return
        category = self.category_var.get().strip()
        description = self.description_var.get().strip()
        payer = self.payer_var.get().strip()
        if not category:
            messagebox.showerror("Missing category", "Choose a category before saving the expense.")
            return
        if len(category) > 80 or len(description) > 300 or len(payer) > 80:
            messagebox.showerror("Text too long", "Category and Paid by can be up to 80 characters; "
                                 "Description can be up to 300 characters. Shorten the text and retry.")
            return
        item_id = self.selected_id or uuid.uuid4().hex
        record = Expense(item_id, date_str, category, description, payer, amount)
        existing = self.selected_id is not None
        if existing and not any(x.id == item_id for x in self.records):
            messagebox.showerror("Record not found", "The selected expense no longer exists. "
                                 "Use Reload CSV, then choose the record again.")
            return
        try:
            if existing:
                new_records = [record if x.id == item_id else x for x in self.records]
                self.store.save(new_records)
                self.records = new_records
            else:
                # Fast and durable: do not rewrite a huge CSV for every new row.
                self.store.append(record)
                self.records.append(record)
        except (OSError, RuntimeError, CSVFormatError, csv.Error, UnicodeError) as exc:
            show_operation_error("Save expense", exc)
            return
        self._reset_form()
        # Clear active filters only when they hide the newly saved expense.
        category_hidden = self.filter_category_var.get() not in (ALL_CATEGORIES, record.category)
        month_hidden = self.filter_month_var.get() not in (ALL_MONTHS, record.date[:7])
        search = self.search_var.get().strip().casefold()
        searchable = (f"{record.date} {record.category} {record.description} "
                      f"{record.payer} {record.amount_eur} {format_eur(record.amount_eur)}").casefold()
        if category_hidden or month_hidden or (search and search not in searchable):
            self.filter_month_var.set(ALL_MONTHS)
            self.filter_category_var.set(ALL_CATEGORIES)
            self.search_var.set("")
        self._refresh_table(reveal_id=item_id)
        if self.tree.exists(item_id):
            self.tree.see(item_id)
            self.tree.focus(item_id)

    def _delete_record(self) -> None:
        if not self.selected_id:
            messagebox.showinfo("Select an expense", "First select an expense in the table, then choose Delete.")
            return
        item = next((x for x in self.records if x.id == self.selected_id), None)
        if item is None:
            messagebox.showerror("Record not found", "The selected record could not be found. Reload CSV and retry.")
            return
        confirm = messagebox.askyesno(
            "Confirm deletion",
            f"Delete the {format_eur(item.amount_eur)} expense dated {item.date}?\n\n"
            "This cannot be undone. Use Backup CSV first if you want a recovery copy."
        )
        if not confirm:
            return
        new_records = [x for x in self.records if x.id != self.selected_id]
        try:
            self.store.save(new_records)
        except (OSError, RuntimeError, CSVFormatError, csv.Error, UnicodeError) as exc:
            show_operation_error("Delete expense", exc)
            return
        self.records = new_records
        self._reset_form()
        self._refresh_table()

    def _clear_filters(self) -> None:
        self.page_index = 0
        self.search_var.set("")
        self.filter_category_var.set(ALL_CATEGORIES)
        self.filter_month_var.set(ALL_MONTHS)
        self._refresh_table()

    def _reload(self) -> None:
        try:
            records = self.store.load()
        except (ValueError, OSError, RuntimeError, csv.Error, UnicodeError, MemoryError) as exc:
            show_operation_error("Reload CSV", exc)
            return
        self.records = records
        self.page_index = 0
        self._reset_form()
        self._refresh_table()
        messagebox.showinfo("CSV reloaded", "The latest expenses were loaded successfully from CSV.")

    def _backup(self) -> None:
        dest = APP_DIR / ("expenses_backup_" + datetime.now().strftime("%Y%m%d_%H%M%S_%f") + ".csv")
        try:
            self.store.backup(dest)
        except (OSError, RuntimeError, CSVFormatError) as exc:
            show_operation_error("Backup CSV", exc)
            return
        messagebox.showinfo("Backup created", f"A complete CSV backup was saved here:\n{dest}")

    def _open_folder(self) -> None:
        path = str(APP_DIR)
        try:
            if sys.platform == "win32":
                os.startfile(path)  # type: ignore[attr-defined]
            elif sys.platform == "darwin":
                subprocess.Popen(["open", path])
            else:
                subprocess.Popen(["xdg-open", path])
        except (OSError, ValueError) as exc:
            show_operation_error("Open CSV folder", exc)

    def _open_chart(self) -> None:
        data = self._get_visible()
        if not data:
            messagebox.showinfo("Expense charts", "No expenses match the current filters. Add an expense or clear the filters.")
            return

        win = tk.Toplevel(self.root)
        win.title("Expense charts | Filtered records")
        win.geometry("930x650")
        win.minsize(680, 500)
        win.configure(bg=BG)
        win.transient(self.root)
        total = sum((x.amount_eur for x in data), Decimal("0"))
        top = tk.Frame(win, bg=BG)
        top.pack(fill="x", padx=24, pady=(22, 15))
        tk.Label(top, text="Spending analysis", bg=BG, fg=INK,
                 font=(FONT, 19, "bold")).pack(side="left")
        tk.Label(top, text=f"{len(data)} expenses   •   {format_eur(total)}",
                 bg=BG, fg=MUTED, font=(FONT, 10)).pack(side="right")
        buttons = tk.Frame(win, bg=BG)
        buttons.pack(fill="x", padx=24, pady=(0, 12))
        mode = tk.StringVar(value="category")
        canvas = tk.Canvas(win, bg=WHITE, highlightthickness=1,
                           highlightbackground=BORDER, bd=0)
        canvas.pack(fill="both", expand=True, padx=24, pady=(0, 24))

        def paint(_event=None) -> None:
            canvas.delete("all")
            w = canvas.winfo_width()
            h = canvas.winfo_height()
            if w < 100 or h < 100:
                return
            if mode.get() == "category":
                self._draw_categories(canvas, data, w, h)
            else:
                self._draw_months(canvas, data, w, h)

        def change_mode(target: str) -> None:
            mode.set(target)
            category_button.configure(variant="primary" if target == "category" else "secondary")
            month_button.configure(variant="primary" if target == "month" else "secondary")
            paint()

        category_button = self._button(buttons, "By category", lambda: change_mode("category"),
                                       side="left", padx=(0, 8))
        month_button = self._button(buttons, "By month", lambda: change_mode("month"),
                                    bg=SECONDARY, fg=INK, side="left")
        tk.Label(buttons, text="Charts use the current table filters.", fg=MUTED,
                 bg=BG, font=(FONT, 9)).pack(side="right")
        canvas.bind("<Configure>", paint)

    @staticmethod
    def _draw_categories(canvas: tk.Canvas, data: list[Expense], w: int, h: int) -> None:
        totals: dict[str, Decimal] = defaultdict(lambda: Decimal("0"))
        for item in data:
            totals[item.category] += item.amount_eur
        ranked = sorted(totals.items(), key=lambda pair: pair[1], reverse=True)
        if len(ranked) > 9:
            ranked = ranked[:8] + [("Other categories", sum((v for _, v in ranked[8:]), Decimal("0")))]
        max_amount = max(float(value) for _, value in ranked)
        n = len(ranked)
        canvas.create_text(w - 30, 28, text="Total spending by category",
                           anchor="e", fill=INK, font=(FONT, 14, "bold"))
        left = min(230, int(w * 0.32))
        bar_start = left + 15
        bar_space = max(100, w - bar_start - 145)
        row_size = min(60, max(25, (h - 110) / n))
        bar_height = min(24, max(14, row_size - 5))
        for index, (category, total) in enumerate(ranked):
            y = 72 + index * row_size
            bar_length = max(3, bar_space * float(total) / max_amount)
            color = GRAPH_COLORS[index % len(GRAPH_COLORS)]
            canvas.create_text(left - 7, y + bar_height / 2, text=category[:24], anchor="e",
                               fill=INK, font=(FONT, 10))
            canvas.create_rectangle(bar_start, y, bar_start + bar_space, y + bar_height,
                                    fill="#ecf2f8", outline="")
            canvas.create_rectangle(bar_start, y, bar_start + bar_length, y + bar_height,
                                    fill=color, outline="")
            canvas.create_text(min(w - 5, bar_start + bar_space + 10), y + bar_height / 2,
                               text=format_eur(total), anchor="w", fill=INK,
                               font=(FONT, 10, "bold"))
        canvas.create_text(w - 30, h - 20, text=f"Number of categories: {len(totals)}",
                           anchor="e", fill=MUTED, font=(FONT, 9))

    @staticmethod
    def _draw_months(canvas: tk.Canvas, data: list[Expense], w: int, h: int) -> None:
        totals: dict[str, Decimal] = defaultdict(lambda: Decimal("0"))
        for item in data:
            totals[item.date[:7]] += item.amount_eur
        months = sorted(totals.items())
        if len(months) > 12:
            months = months[-12:]
            suffix = " (latest 12 months)"
        else:
            suffix = ""
        canvas.create_text(w - 30, 28, text="Monthly expenses" + suffix,
                           anchor="e", fill=INK, font=(FONT, 14, "bold"))
        top = 89
        bottom = max(top + 50, h - 91)
        left = 85
        right = w - 32
        plot_height = bottom - top
        max_value = max(float(v) for _, v in months)
        scale_max = max_value * 1.16 if max_value else 1.0
        for i in range(5):
            y = bottom - i * plot_height / 4
            canvas.create_line(left, y, right, y, fill="#e7edf4", dash=(3, 4))
            label = format_eur(Decimal(str(scale_max * i / 4)).quantize(Decimal("0.01")))
            canvas.create_text(left - 9, y, text=label, anchor="e", fill=MUTED, font=(FONT, 8))
        width = right - left
        step = width / len(months)
        bar_width = min(57, step * 0.63)
        for index, (month, amount) in enumerate(months):
            x = left + step * (index + 0.5)
            bar_height = plot_height * float(amount) / scale_max
            y = bottom - bar_height
            canvas.create_rectangle(x - bar_width / 2, y, x + bar_width / 2, bottom,
                                    fill=BLUE, outline="")
            if step >= 95 or index % max(1, (95 + step - 1) // step) == 0:
                canvas.create_text(x, max(top - 7, y - 15), text=format_eur(amount),
                                   fill=INK, font=(FONT, 8, "bold"))
            label_step = max(1, int((68 + step - 1) // step))
            if index % label_step == 0:
                canvas.create_text(x, bottom + 22, text=month, fill=INK, font=(FONT, 9))
        canvas.create_text(w - 30, h - 21, text="Month (YYYY-MM)",
                           anchor="e", fill=MUTED, font=(FONT, 9))


def main() -> None:
    try:
        root = tk.Tk()
    except tk.TclError as exc:
        print("Cannot start the graphical interface. Check your desktop/display and "
              f"Python Tkinter installation. Details: {exc}", file=sys.stderr)
        return

    def unexpected_gui_error(exc_type, error, tb) -> None:
        # Tkinter normally only prints callback exceptions. This GUI must show
        # the user a useful English explanation instead of silently failing.
        traceback.print_exception(exc_type, error, tb, file=sys.stderr)
        show_operation_error("Unexpected application operation", error)

    root.report_callback_exception = unexpected_gui_error
    try:
        ExpenseTracker(root)
    except (ValueError, OSError, RuntimeError, csv.Error, UnicodeError, MemoryError, tk.TclError) as exc:
        root.withdraw()
        show_operation_error("Start Expense Tracker / load CSV", exc)
        root.destroy()
        return
    root.mainloop()


def smoke_test() -> None:
    """Exercise the frozen GUI with disposable data and a nonzero failure exit."""
    global CSV_FILE, CSV_PATH, APP_DIR
    original = APP_DIR, CSV_FILE, CSV_PATH
    try:
        with tempfile.TemporaryDirectory(prefix="euro-expense-smoke-") as temp:
            APP_DIR = Path(temp)
            CSV_FILE = CSV_PATH = APP_DIR / "expenses.csv"
            root = tk.Tk()
            errors = []
            original_showerror = messagebox.showerror
            def fail_dialog(title, text, **kwargs):
                raise RuntimeError(f"{title}: {text}")
            messagebox.showerror = fail_dialog
            root.report_callback_exception = lambda kind, error, tb: errors.append(error)
            try:
                app = ExpenseTracker(root)
                root.update()
                app.amount_var.set("12,50")
                app.description_var.set("Smoke test")
                app._save_record()
                root.update()
                if len(app.records) != 1 or app.records[0].amount_eur != Decimal("12.50"):
                    raise RuntimeError("GUI save failed")
                if len(app.tree.get_children()) != 1 or app.store.load() != app.records:
                    raise RuntimeError("GUI table or CSV reload failed")
                app._open_date_picker()
                root.update()
                app.date_picker.close()
                app._open_chart()
                root.update()
                if errors:
                    raise RuntimeError(f"GUI callback failed: {errors[0]}")
            finally:
                messagebox.showerror = original_showerror
                root.destroy()
    finally:
        APP_DIR, CSV_FILE, CSV_PATH = original


if __name__ == "__main__":
    if sys.argv[1:] == ["--smoke-test"]:
        smoke_test()
    else:
        main()
