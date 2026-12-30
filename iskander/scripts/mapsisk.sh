#!/bin/bash
# mapsisk.sh <папка запекания> <куда> : карты «Искандера» для Roblox. <куда>/2K и <куда>/1K для сборки файлов, <куда>/pbr/2K и /1K: отдельные Color, Normal, Roughness, Metalness
set -e; I=$1; O=$2; mkdir -p "$O"/{2K,1K} "$O"/pbr/{2K,1K}
one() { f=$1; O=$2; n=$(basename "$f" .png); q=90
  if [[ $n == *_color_green ]]; then a=${n%_color_green}; k=green; else a=${n%_*}; k=${n##*_}; fi
  case $a$k in tubenormal|r92_antnormal) q=90;; *normal) q=86;; tubeorm|r92_antorm) q=80;; *orm) q=70;; tube*|r92_ant*) q=92;; esac
  for s in 2K 1K; do r=; [ $s = 1K ] && r="-filter Box -resize 50%"; j="-sampling-factor 1x1 -quality $q"; convert "$f" -depth 8 $r $j "$O/$s/$n.jpg"; p="$O/pbr/$s/iskander_$a"
    case $k in color) cp "$O/$s/$n.jpg" "${p}_Color.jpg";; green) cp "$O/$s/$n.jpg" "${p}_Color_green.jpg";; normal) cp "$O/$s/$n.jpg" "${p}_Normal.jpg";;
      orm) convert "$f" -depth 8 $r -channel G -separate +channel -quality 90 "${p}_Roughness.jpg"; convert "$f" -depth 8 $r -channel B -separate +channel -quality 90 "${p}_Metalness.jpg";; esac; done; }
export -f one; ls "$I"/*_{color,normal,orm,green}.png | xargs -P 4 -I{} bash -c 'one "$0" "$1"' {} "$O"; cp "$I"/*.npz "$O/2K/"; cp "$I"/*.npz "$O/1K/"
