#!/bin/bash
# maps63.sh <папка запекания> <куда> [имя: 5n63s | 5p85s] : карты лёгких моделей (станция 5Н63С, пусковая 5П85С) для Roblox. <куда>/2K и <куда>/1K для сборки файлов, <куда>/pbr/2K и /1K: отдельные Color, Normal, Roughness, Metalness
set -e; I=$1; O=$2; export T=${3:-5n63s}; mkdir -p "$O"/{2K,1K} "$O"/pbr/{2K,1K}
one() { f=$1; O=$2; n=$(basename "$f" .png); a=${n%%[68][35]_*}; k=${n##*_}; q=92; case $a$k in arraynormal|tubenormal) q=90;; arrayorm|tubeorm) q=80;; *normal) q=85;; *orm) q=68;; *color) [ $a = array ] || [ $a = tube ] || q=90;; esac
  for s in 2K 1K; do r=; [ $s = 1K ] && r="-filter Box -resize 50%"; j="-sampling-factor 1x1 -quality $q"
    convert "$f" -depth 8 $r $j "$O/$s/$n.jpg"; p="$O/pbr/$s/${T}_$a"
    case $k in color) cp "$O/$s/$n.jpg" "${p}_Color.jpg";; normal) cp "$O/$s/$n.jpg" "${p}_Normal.jpg";;
      orm) convert "$f" -depth 8 $r -channel G -separate +channel -quality 90 "${p}_Roughness.jpg"; convert "$f" -depth 8 $r -channel B -separate +channel -quality 90 "${p}_Metalness.jpg";; esac; done; }
export -f one; ls "$I"/*{63,85}_*.png 2>/dev/null | xargs -P 3 -I{} bash -c 'one "$0" "$1"' {} "$O"; cp "$I"/*.npz "$O/2K/"; cp "$I"/*.npz "$O/1K/"
