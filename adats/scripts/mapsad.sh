#!/bin/bash
# mapsad.sh <папка запекания> <куда> : карты ADATS для Roblox. <куда>/2K и <куда>/1K для сборки файлов, <куда>/pbr/2K и /1K: отдельные Color, Normal, Roughness, Metalness
set -e; I=$1; O=$2; ${PY:-python3} "$(dirname "$0")/../../mshorad/scripts/flatten.py" "$I" ad; mkdir -p "$O"/{2K,1K} "$O"/pbr/{2K,1K}
one() { f=$1; O=$2; n=$(basename "$f" .png); a=${n%_*}; k=${n##*_}; q=91; [ $k = normal ] && q=88; [ $k = orm ] && q=80
  for s in 2K 1K; do r=; [ $s = 1K ] && r="-filter Box -resize 50%"; convert "$f" -depth 8 $r -sampling-factor 1x1 -quality $q "$O/$s/$n.jpg"; p="$O/pbr/$s/adats_${a#ad_}"
    case $k in color) cp "$O/$s/$n.jpg" "${p}_Color.jpg";; normal) cp "$O/$s/$n.jpg" "${p}_Normal.jpg";;
      orm) convert "$f" -depth 8 $r -channel G -separate +channel -quality 90 "${p}_Roughness.jpg"; convert "$f" -depth 8 $r -channel B -separate +channel -quality 90 "${p}_Metalness.jpg";; esac; done; }
export -f one; ls "$I"/ad_*_{color,normal,orm}.png | xargs -P 3 -I{} bash -c 'one "$0" "$1"' {} "$O"; cp "$I"/ad_*.npz "$O/2K/"; cp "$I"/ad_*.npz "$O/1K/"
