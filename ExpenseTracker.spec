# -*- mode: python ; coding: utf-8 -*-
import sys
from pathlib import Path

root = Path(SPECPATH)
a = Analysis([str(root / 'expense_tracker.py')], pathex=[str(root)],
             binaries=[], datas=[], hiddenimports=[], hookspath=[],
             hooksconfig={}, runtime_hooks=[], excludes=[], noarchive=False, optimize=0)
pyz = PYZ(a.pure)
if sys.platform == 'darwin':
    exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name='ExpenseTracker',
              debug=False, strip=False, upx=False, console=False, argv_emulation=False,
              target_arch=None, codesign_identity=None, entitlements_file=None)
    coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name='ExpenseTracker')
    app = BUNDLE(coll, name='ExpenseTracker.app', icon=None,
                 bundle_identifier='io.github.alizangeneh.expense-tracker',
                 version=(root / 'VERSION').read_text().strip(),
                 info_plist={'CFBundleDisplayName': 'Euro Expense Tracker',
                             'NSHighResolutionCapable': True})
else:
    exe = EXE(pyz, a.scripts, a.binaries, a.datas, [], name='ExpenseTracker',
              debug=False, strip=False, upx=False, console=False,
              bootloader_ignore_signals=False, runtime_tmpdir=None)
