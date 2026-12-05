# Third-party components

The application source uses Python's standard library. Frozen releases include
third-party runtime components under their own licenses, not the project's MIT
license. See `third-party-licenses/` in each binary distribution for license
files collected from the installed build environment.

- Python: [PSF license and notices](https://docs.python.org/3/license.html).
- Tcl and Tk: [Tcl/Tk license](https://www.tcl-lang.org/software/tcltk/license.html).
- PyInstaller: [GPL with bootloader distribution exception](https://pyinstaller.org/en/stable/license.html).
- Other runtime libraries may be supplied by the selected Python build or OS.
  Their upstream notices and the packaged license files apply to them.

Build maintainers should review the collected notices and the runtime inventory
when changing Python distributions or build dependencies.
