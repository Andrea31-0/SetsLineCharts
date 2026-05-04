@echo off
setlocal

REM Define packages and PyInstaller command as variables
set packages=matplotlib pandas numpy PyQt5


REM Initialize a flag to track the installation status
set all_installed=true

REM Check if each package is installed
for %%p in (%packages%) do (
    pip show %%p >nul 2>&1
    if errorlevel 1 (
        echo Package %%p is not installed. Installing...
        pip install %%p
        if errorlevel 1 (
            echo Failed to install %%p. Please check your pip installation.
            set all_installed=false
        ) else (
            echo Package %%p has been installed successfully.
        )
    ) else (
        echo Package %%p is already installed.
    )
)

REM If all packages are installed, run PyInstaller
if "%all_installed%"=="true" (
    echo All required packages are installed.
    echo Running PyInstaller build...
    python -m PyInstaller --onefile --console --icon=yazaki.ico --name=SetsLineCharts --distpath=.. --add-data "..\\yazaki_logo.png;." ..\SetsLineCharts.pyw

    REM Remove the build folder after the build is complete
    if exist "build" (
        rmdir /s /q build
        echo Build folder removed.
    ) else (
        echo No build folder found to remove.
    )

    REM Remove the .spec file after the build is complete
    if exist "SetsLineCharts.spec" (
        del /q SetsLineCharts.spec
        echo Spec file removed.
    ) else (
        echo No spec file found to remove.
    )
) else (
    echo Not all required packages could be installed. Please resolve the issues before proceeding.
)

endlocal
pause
