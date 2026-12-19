@echo off
rem SAO Rapor Yoneticisi: exe, kurulum sihirbazi ve portable zip uretir.
cd /d "%~dp0"
for /f %%v in ('python -c "from app import __version__; print(__version__)"') do set SURUM=%%v

python -m PyInstaller --noconfirm --clean SAO_Rapor_Yoneticisi.spec || exit /b 1

rem Portable zip
set PORT=dist\SAO_Rapor_Yoneticisi_Portable_v%SURUM%
if exist "%PORT%" rmdir /s /q "%PORT%"
xcopy /e /i /q dist\SAO_Rapor_Yoneticisi "%PORT%" >nul
echo Bu dosya varken veriler (data, yedekler, logs) uygulama klasorunde tutulur.> "%PORT%\portable.txt"
powershell -NoProfile -Command "Compress-Archive -Path '%PORT%\*' -DestinationPath 'kurulum\SAO_Rapor_Yoneticisi_Portable_v%SURUM%.zip' -Force"

rem Kurulum sihirbazi (Inno Setup 6)
set ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe
if not exist "%ISCC%" set ISCC=C:\Program Files (x86)\Inno Setup 6\ISCC.exe
"%ISCC%" /DSurum=%SURUM% kurulum.iss || exit /b 1

powershell -NoProfile -Command "Get-ChildItem kurulum\*.exe,kurulum\*.zip | Get-FileHash -Algorithm SHA256 | ForEach-Object { $_.Hash + '  ' + (Split-Path $_.Path -Leaf) } | Set-Content kurulum\SHA256.txt"
echo Tamam: kurulum
