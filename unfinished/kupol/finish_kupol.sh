#!/bin/sh
# Доделывает ролики радара «Купол-М1». Готовые файлы пропускаются, поэтому после обрыва просто запустить ещё раз.
# Нужно: python с bpy 5.3, numpy, opencv-python, pillow; node с playwright; пакет three (npm i three); ffmpeg.
# THREE=/путь/node_modules/three WORK=/папка/для/промежуточных sh unfinished/kupol/finish_kupol.sh
set -e
R=$(cd "$(dirname "$0")/../.." && pwd); : "${WORK:=$R/anim/_cache}"; : "${PY:=python}"; : "${THREE:?укажите папку пакета three}"
export VEH=$R/anim/kupol_m1 BUK_CACHE=$WORK/kup MODEL=$R/anim/kupol_m1/Kupol_M1_anim.glb THREE; F=$WORK/frames_kup; mkdir -p "$F" "$BUK_CACHE"
cd "$R/anim/buk_m1/scripts"
[ -s "$WORK/field.blend" ] || echo 'сцены поля нет, plates_buk.py построит её сам (field.py)'
for c in pass rtsturn kstop kdeploy krts kmast krear; do [ -s "$WORK/plates/${c}_1920.exr" ] || $PY plates_buk.py "$WORK/field.blend" $c 1920 24; done
$PY shots_buk.py "$F" all 1920 30
for m in boards clips reel; do $PY reel_buk.py "$F" $m; done
