#!/bin/bash
# Все атласы модели сразу, по два: mk_all.sh <модуль> <размер> <папка PNG> <папка карт>. Звать из папки модуля; PY = python с bpy.
set -u; K=$(cd "$(dirname "$0")" && pwd); mkdir -p "$3"
A=$("$PY" -c "import sys; sys.path[:0]=['$K']; sys.argv=['x','$1']; from mk import *; print('АТЛАСЫ', *start().ATLAS)" | sed -n 's/^АТЛАСЫ //p') || exit 1
[ -n "$A" ] || { echo "в модуле $1 нет ATLAS"; exit 1; }
echo $A | tr ' ' '\n' | xargs -P2 -I{} sh -c '"$0" "$1/mk_bake.py" "$2" {} "$3" "$4" > "$4/{}.log" 2>&1 && echo "готов {}" || { echo "ОШИБКА {}"; tail -3 "$4/{}.log"; exit 1; }' "$PY" "$K" "$1" "$2" "$3" || exit 1
"$PY" "$K/mk_maps.py" "$3" "$4"
