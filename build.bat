@echo off
setlocal enabledelayedexpansion

cd /d "%~dp0"

echo ============================================
echo  M.A.N.I. - Build eseguibile Windows (one-folder)
echo ============================================
echo.

echo [1/3] Sincronizzazione dipendenze (uv sync)...
uv sync
if errorlevel 1 (
    echo.
    echo ERRORE: "uv sync" e' fallito. Verifica che uv sia installato e nel PATH.
    exit /b 1
)

echo.
echo [2/3] Build con PyInstaller (modalita' one-folder)...
uv run pyinstaller main.py ^
    --name MANI ^
    --onedir ^
    --windowed ^
    --noconfirm ^
    --clean ^
    --distpath dist ^
    --workpath build ^
    --specpath build ^
    --collect-all customtkinter ^
    --collect-all ortools
if errorlevel 1 (
    echo.
    echo ERRORE: PyInstaller e' fallito. Controlla l'output sopra.
    exit /b 1
)

echo.
echo [3/3] Creazione archivio zip per la distribuzione...
set ZIP_OK=0
for /l %%i in (1,1,3) do (
    if "!ZIP_OK!"=="0" (
        powershell -NoProfile -Command "try { Compress-Archive -Path 'dist\MANI\*' -DestinationPath 'dist\MANI.zip' -Force -ErrorAction Stop } catch { Write-Error $_; if (Test-Path 'dist\MANI.zip') { Remove-Item 'dist\MANI.zip' -Force }; exit 1 }"
        if not errorlevel 1 (
            set ZIP_OK=1
        ) else (
            echo Creazione zip fallita al tentativo %%i/3 ^(probabile file bloccato temporaneamente, es. da OneDrive^).
            timeout /t 5 /nobreak >nul
        )
    )
)
if "!ZIP_OK!"=="1" (
    echo Archivio creato: dist\MANI.zip
) else (
    echo.
    echo ATTENZIONE: creazione dello zip fallita dopo 3 tentativi. La cartella dist\MANI
    echo e' comunque pronta e utilizzabile: puoi comprimerla a mano, oppure rilanciare
    echo .\build piu' tardi.
)

echo.
echo ============================================
echo  Build completata: dist\MANI\MANI.exe
echo ============================================

endlocal
