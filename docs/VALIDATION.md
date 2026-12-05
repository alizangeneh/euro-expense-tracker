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
