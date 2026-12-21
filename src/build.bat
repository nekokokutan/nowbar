@echo off
rem Builds 7-Widget-1.1.0.exe into the "dist" folder at the top of the repo.
cd /d "%~dp0"
set NAME=7-Widget-1.1.0
echo Installing dependencies...
python -m pip install -q -r requirements.txt
if errorlevel 1 goto fail
python make_icon.py
if errorlevel 1 goto fail
echo Building %NAME%.exe (about 1 minute)...
python -m PyInstaller --noconfirm --clean --onefile --windowed --log-level WARN --name %NAME% --icon icon.ico ^
  --distpath "..\dist" --workpath "..\build" ^
  --add-data "widget.html;." --add-data "settings.html;." ^
  --collect-all winrt --collect-all winrt_runtime --collect-all pystray --collect-all webview ^
  --collect-all pycaw --collect-submodules comtypes ^
  --hidden-import winrt.windows.foundation.collections --hidden-import winrt.windows.foundation ^
  --hidden-import liner_state --hidden-import liner_idb --hidden-import updater ^
  app.py
if errorlevel 1 goto fail
echo.
echo Done: dist\%NAME%.exe
pause
exit /b 0

:fail
echo.
echo Something went wrong. See the messages above.
pause
exit /b 1
