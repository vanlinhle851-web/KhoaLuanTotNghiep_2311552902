@echo off
rem Bam dup de chay VN-TSR: bat server, cho san sang roi tu mo trinh duyet.
rem Tham so (neu co) chuyen tiep cho scripts\start.ps1, vi du: CHAY_VN-TSR.bat -Device cpu
chcp 65001 >nul
title VN-TSR - Dung dong cua so nay khi dang dung
cd /d "%~dp0"
echo.
echo   VN-TSR dang khoi dong, trinh duyet se tu mo sau vai giay...
echo   Dung dong cua so nay khi dang dung. Muon tat: nhan Ctrl+C hoac dong cua so.
echo.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\start.ps1" %*
if errorlevel 1 (
    echo.
    echo   Khong chay duoc. Xem dong bao loi mau do o phia tren.
    pause
    exit /b 1
)
