@echo off
chcp 65001 >nul
cd /d "%~dp0"
set LOG=bert_kurulum_log.txt
set PYTHONIOENCODING=utf-8
echo MARS - BERT kurulumu basliyor (%date% %time%) > %LOG%

echo [1/4] torch (CPU) kuruluyor... birkac dakika surebilir
echo ===== [1/4] torch ===== >> %LOG%
.venv\Scripts\python -m pip install torch --index-url https://download.pytorch.org/whl/cpu >> %LOG% 2>&1

echo [2/4] transformers kuruluyor...
echo ===== [2/4] transformers ===== >> %LOG%
.venv\Scripts\python -m pip install transformers >> %LOG% 2>&1

echo [2b] regex paketi daha eski (yaygin) bir surume sabitleniyor...
echo ===== [2b] regex ===== >> %LOG%
.venv\Scripts\python -m pip install "regex<2026.12" >> %LOG% 2>&1

echo [3/4] testler calisiyor...
echo ===== [3/4] pytest ===== >> %LOG%
.venv\Scripts\python -m pytest -q >> %LOG% 2>&1

echo [4/4] model indiriliyor (~440 MB) ve RSS basliklari test ediliyor...
echo ===== [4/4] kalibrasyon ===== >> %LOG%
set PYTHONPATH=src
.venv\Scripts\python scripts\bert_kalibrasyon.py >> %LOG% 2>&1

echo ===== BITTI (%date% %time%) ===== >> %LOG%
echo.
echo Bitti. Sonuclar: bert_kurulum_log.txt ve bert_kalibrasyon.csv
echo Claude'a "bitti" yazman yeterli.
pause
