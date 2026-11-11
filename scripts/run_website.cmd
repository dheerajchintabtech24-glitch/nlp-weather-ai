@echo off
REM NLP Weather AI - Windows launcher. Serves the deployed retrained MuRIL NLU with no Hugging Face access.
REM   scripts\run_website.cmd                      http://127.0.0.1:7860, log in logs\serve-7860.log
REM   set "WEATHER_PORT=7861" then scripts\run_website.cmd   another port (e.g. staging)
REM   scripts\run_website.cmd --nlu rules          rollback to the rule NLU (the last --nlu wins)
REM Only one server can use a port: a second start on a busy port stops with an error.
REM Works from any folder, including paths with spaces; every path below is relative to this repository.
setlocal
cd /d "%~dp0.."
if not defined WEATHER_PORT set "WEATHER_PORT=7860"
set "NLU=muril_dialect_retrained"
set "ASR=openai/whisper-small"
set "HF_HUB_OFFLINE=1"
REM Whisper-small (and the MuRIL base) are kept inside the project in models\hf_cache\hub (not in git).
REM A fresh clone without that folder uses the normal user cache instead (%USERPROFILE%\.cache\huggingface).
if exist "%CD%\models\hf_cache\hub" set "HF_HUB_CACHE=%CD%\models\hf_cache\hub"
set "PYTHONUNBUFFERED=1"
set "PYTHONIOENCODING=utf-8"
set "TRANSFORMERS_VERBOSITY=error"
set "HF_HUB_DISABLE_PROGRESS_BARS=1"
set "LOG=%CD%\logs\serve-%WEATHER_PORT%.log"
title NLP Weather AI - %NLU% - port %WEATHER_PORT%
echo NLP Weather AI
echo   folder: %CD%
echo   model : %NLU%  (the READY line below shows what actually loaded)
echo   speech: %ASR%
echo   url   : http://127.0.0.1:%WEATHER_PORT%
echo   log   : %LOG%
echo   stop  : Ctrl+C or close this window
python scripts\serve.py --no-open --nlu %NLU% --asr %ASR% --port %WEATHER_PORT% --log-file "%LOG%" %*
set RC=%ERRORLEVEL%
if not "%RC%"=="0" (
  echo.
  echo Server stopped with exit code %RC%. See the messages above and %LOG%.
  timeout /t 30
)
exit /b %RC%
