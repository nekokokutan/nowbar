@echo off
rem Builds Nowbar-1.12.1.exe into the "dist" folder at the top of the repo.
cd /d "%~dp0"
set NAME=Nowbar-1.12.1
echo Installing dependencies...
python -m pip install -q -r requirements.txt
if errorlevel 1 goto fail
echo Building %NAME%.exe (about 1 minute)...
python -m PyInstaller --noconfirm --clean --onefile --windowed --log-level WARN --name %NAME% --icon icon.ico ^
  --distpath "..\dist" --workpath "..\build" ^
  --add-data "icon.ico;." --add-data "widget.html;." --add-data "settings.html;." --add-data "setup;setup" --add-data "quit.html;." --add-data "changes.json;." --add-data "apps;apps" --add-data "conta;conta" ^
  --add-data "..\LICENSE;." --add-data "..\THIRD_PARTY_NOTICES.md;." ^
  --collect-all winrt --collect-all winrt_runtime --collect-all pystray --collect-all webview ^
  --collect-all pycaw --collect-submodules comtypes ^
  --hidden-import winrt.windows.foundation.collections --hidden-import winrt.windows.foundation ^
  --hidden-import liner_state --hidden-import liner_idb --hidden-import liner_lyrics --hidden-import beat --hidden-import marks --hidden-import lives --hidden-import alert --hidden-import updater --hidden-import ed25519 --hidden-import installer --hidden-import conta --hidden-import ajustes --hidden-import janela --hidden-import conta_nowbar ^
  app.py
if errorlevel 1 goto fail
python harden.py ..\dist\%NAME%.exe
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
