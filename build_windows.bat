@echo off
setlocal
echo ======================================================
echo   Construyendo Beatrice (Biblioteca Prohibida) .exe
echo ======================================================

python -m pip install --upgrade pip pyinstaller
pyinstaller --noconfirm --onefile --windowed ^
  --name "Beatrice" ^
  --icon "assets/beatrice.ico" ^
  --add-data "assets;assets" ^
  main.py

echo.
echo Listo. Ejecutable generado en: dist\Beatrice.exe
pause
