@echo off
setlocal
cd /d "%~dp0"

set "BUILD_DIR=build"

echo Preparing build directory...

if exist "%BUILD_DIR%" rmdir /s /q "%BUILD_DIR%"
if exist "%BUILD_DIR%" goto :error

mkdir "%BUILD_DIR%" || goto :error
xcopy "current\*" "%BUILD_DIR%\" /E /I /Y /Q >nul || goto :error

echo [1/8] Sorting glossary...
python scripts\sort_glossary.py --dir "%BUILD_DIR%" || goto :error

echo [2/8] Reordering sources...
python scripts\reorder_sources.py --dir "%BUILD_DIR%" || goto :error

echo [3/8] Numbering formulas...
python scripts\number_formulas.py "%BUILD_DIR%\02_analysis.md" --prefix 2 || goto :error

echo [4/8] Numbering figures...
python scripts\number_figures.py "%BUILD_DIR%\02_analysis.md" --prefix 2 || goto :error

echo [5/8] Numbering tables...
python scripts\number_tables.py "%BUILD_DIR%\02_analysis.md" --prefix 2 || goto :error

echo [6/8] Building report...
python scripts\build_report.py --dir "%BUILD_DIR%" --keep-numeration --start-from 3 --count 4 || goto :error

echo [7/8] Fixing citations...
python scripts\fix_citations.py report.md || goto :error

echo [8/8] Fixing dashes...
python scripts\fix_dashes.py report.md || goto :error

echo Cleaning build directory...
rmdir /s /q "%BUILD_DIR%" || goto :error
mkdir "%BUILD_DIR%" || goto :error
move /Y "report.md" "%BUILD_DIR%\report.md" >nul || goto :error

echo.
echo Report built successfully.
exit /b 0

:error
if exist "%BUILD_DIR%" rmdir /s /q "%BUILD_DIR%"

echo.
echo Report build failed.
exit /b 1