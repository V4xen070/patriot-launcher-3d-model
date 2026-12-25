#!/bin/bash
# maps.sh <папка запекания 4K> <куда>: готовит карты JPEG в 4K и 2K (<куда>/4K, <куда>/2K) и отдельные карты PBR (<куда>/pbr)
set -e; I=$1; O=$2; mkdir -p "$O/4K" "$O/2K" "$O/pbr"
one() { f=$1; O=$2; n=$(basename "$f" .png); q=93; case $n in *_normal) q=95;; *_orm) q=85;; esac
  convert "$f" -depth 8 -sampling-factor 1x1 -quality $q "$O/4K/$n.jpg"; convert "$f" -depth 8 -filter Box -resize 50% -sampling-factor 1x1 -quality $q "$O/2K/$n.jpg"
  a=${n%%_*}; case $n in
    *_orm) convert "$f" -depth 8 -channel G -separate -quality 90 "$O/pbr/s300ps_${a}_Roughness.jpg"; convert "$f" -depth 8 -channel B -separate -quality 90 "$O/pbr/s300ps_${a}_Metalness.jpg";;
    *_normal) cp "$O/4K/$n.jpg" "$O/pbr/s300ps_${a}_Normal.jpg";;
    *_color) cp "$O/4K/$n.jpg" "$O/pbr/s300ps_${a}_Color.jpg";;
    *_color_*) cp "$O/4K/$n.jpg" "$O/pbr/s300ps_${a}_${n##*_}_Color.jpg";; esac; }
export -f one; ls "$I"/*.png | xargs -P 3 -I{} bash -c 'one "$0" "$1"' {} "$O"
cp "$I"/*.npz "$O/4K/"; cp "$I"/*.npz "$O/2K/"
