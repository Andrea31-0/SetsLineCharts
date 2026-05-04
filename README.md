# Graphic Heatmap - Timed Challenges

A desktop application built with Python and PyQt5 for visualizing **Timed Challenges** data through heatmaps and line charts.

The tool reads CSV files containing hexadecimal data organized by challenges and timestamps, and displays them as:

- **Interactive heatmap** with mouse scroll zoom.
- **Mini-chart grid** where each cell represents a point in time with all challenge lines overlaid.
- Controls to select colormaps, adjust columns, and show/hide axes and values.

## Dependencies

| Package    | Minimum version |
|------------|-----------------|
| matplotlib | >= 3.5.0        |
| pandas     | >= 1.3.0        |
| numpy      | >= 1.21.0       |
| PyQt5      | >= 5.15.0       |

## Project structure

```
GH2.pyw                  # Main application
TimedChallenges 1.csv    # Sample dataset
Compiler/                # Build tools
Installer/               # Dependency installer
```

## `Compiler/` folder

Contains the files needed to compile the application into a standalone executable using **PyInstaller**:

- **`compile_PythonScript.bat`** — Batch script that automates the build process. It checks that all dependencies are installed (installs them if missing) and runs PyInstaller with the configured options (`--onefile`, Yazaki icon, bundled resources). After the build it cleans up temporary files.
- **`GRAPHIC_HEATMAP.spec`** — PyInstaller spec file that defines the packaging configuration: source files, embedded data (`yazaki_logo.png`), executable icon, and UPX compression options.

### Usage

```bat
cd Compiler
compile_PythonScript.bat
```

The resulting `GRAPHIC_HEATMAP.exe` executable is generated in the same folder.

## `Installer/` folder

Contains tools to install the Python dependencies required to run the application from source:

- **`Installer.py`** — Script that checks whether the dependencies are installed and, if not, installs them automatically using `pip`. It reports the status of each package and suggests alternatives if the installation fails.
- **`requirements.txt`** — List of dependencies with their minimum required versions.

### Usage

```bash
cd Installer
python Installer.py
```
