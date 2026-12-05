# Validation report — prepared source package

Local environment: Linux, Python 3.13.5, Tk 8.6; graphical tests ran under Xvfb. The actual supplied application source was retained except for macOS bundle data directory handling and the disposable smoke-test mode.

| Check | Result |
| --- | --- |
| 13 storage, amount and path regression tests | Passed |
| 2 graphical regression tests | Passed |
| 100,000-row file creation, append and 100,001-row reload | Passed |
| GUI add/edit/delete, search/filter, sort, page navigation, calendar/chart smoke | Passed |
| Native PyInstaller builds | Not run locally: PyInstaller unavailable and package installation blocked by network DNS |
| GitHub Actions and real published release | Not run/verified; repository owner must push the code and tag |
| Windows and macOS manual GUI tests | Not run locally; native CI build/smoke tests configured |

The test report does not imply a guarantee against all filesystem failures or support for every OS version.

## Version 1.0.1 packaging-only update

The owner supplied the successful v1.0.0 main-branch CI output (run 47572212157), including native build and frozen GUI smoke tests for all four targets. The current patch leaves `expense_tracker.py`, the PyInstaller spec and the CI workflow unchanged.

Local validation of this patch on Linux:

- 17 storage, amount, path and packaging tests passed (including 4 new packaging tests).
- 2 graphical regression tests passed under Xvfb.
- Synthetic Windows ZIP, Linux TAR.GZ and both macOS ZIP layouts were accepted; extra top-level documentation and missing license folders were rejected.
- The application source was checked byte-for-byte against the previous source archive.

Native binaries and the real v1.0.1 release have not been built or published locally. GitHub Actions must repeat the native builds and validate the actual release archives before publication. Synthetic archive tests do not verify native binary compatibility or license completeness.
