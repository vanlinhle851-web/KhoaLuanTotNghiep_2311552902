@echo off
rem Khoi dong VN-TSR bang mot lenh (NFR-009). Tham so chuyen tiep cho start.ps1, vi du: scripts\start.cmd -Device cpu
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0start.ps1" %*
