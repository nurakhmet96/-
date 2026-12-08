#!/usr/bin/env bash
# Набор инструментов монтажёра Reels/Shorts. Идемпотентно, можно запускать повторно.
set -e
TOOLS="${TOOLS_DIR:-$HOME/reels-tools}"
mkdir -p "$TOOLS"
pip install -q yt-dlp faster-whisper scenedetect auto-editor moviepy librosa mediapipe opencv-python-headless
clone() { [ -d "$TOOLS/$(basename $1)" ] || git clone -q --depth 1 "https://github.com/$1.git" "$TOOLS/$(basename $1)"; }
clone calesthio/OpenMontage        # агентная система видеопродакшна
clone remotion-dev/template-tiktok # анимированные TikTok-субтитры (React/Remotion)
clone WyattBlue/auto-editor        # автовырезка пауз и тишины
clone Breakthrough/PySceneDetect   # поиск склеек и сцен в референсе
clone SYSTRAN/faster-whisper       # распознавание речи и тайминги слов
(cd "$TOOLS/template-tiktok" && npm install --silent)
HF_HUB_DISABLE_XET=1 python3 -c "from faster_whisper import WhisperModel; WhisperModel('medium', device='cpu', compute_type='int8')"
echo "reels toolkit ready in $TOOLS"
