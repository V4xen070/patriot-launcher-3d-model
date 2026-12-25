#!/bin/bash
# maps63.sh <папка запекания> <куда> : карты станции 5Н63С для Roblox. <куда>/2K и <куда>/1K для сборки файлов, <куда>/pbr/2K и /1K: отдельные Color, Normal, Roughness, Metalness
set -e; I=$1; O=$2; mkdir -p "$O"/{2K,1K} "$O"/pbr/{2K,1K}
one() { f=$1; O=$2; n=$(basename "$f" .png); a=${n%%63_*}; k=${n#*63_}; q=92; case $a$k in arraynormal) q=90;; arrayorm) q=80;; *normal) q=85;; *orm) q=68;; *color) [ $a = array ] || q=90;; esac
  for s in 2K 1K; do r=; [ $s = 1K ] && r="-filter Box -resize 50%"; j="-sampling-factor 1x1 -quality $q"
    convert "$f" -depth 8 $r $j "$O/$s/$n.jpg"; p="$O/pbr/$s/5n63s_$a"
    case $k in color) cp "$O/$s/$n.jpg" "${p}_Color.jpg";; normal) cp "$O/$s/$n.jpg" "${p}_Normal.jpg";;
      orm) convert "$f" -depth 8 $r -channel G -separate +channel -quality 90 "${p}_Roughness.jpg"; convert "$f" -depth 8 $r -channel B -separate +channel -quality 90 "${p}_Metalness.jpg";; esac; done; }
export -f one; ls "$I"/*63_*.png | xargs -P 3 -I{} bash -c 'one "$0" "$1"' {} "$O"; cp "$I"/*63.npz "$O/2K/"; cp "$I"/*63.npz "$O/1K/"
