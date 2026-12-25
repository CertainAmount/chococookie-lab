#!/usr/bin/env bash
# 리브레오피스 + H2Orestart 확장으로 PDF 변환. 사용: convert_libreoffice.sh <작업폴더> <soffice 경로> <h2o.oxt> [동시 실행 수]
# 이미 만든 PDF는 건너뛴다. 자바가 필요하다(JAVA_HOME). 프로필을 나눠 동시에 돌린다.
set -euo pipefail
W=$(realpath "$1"); O=$2; X=$(realpath "$3"); N=${4:-2}; D=${OUT:-libreoffice}; mkdir -p "$W/$D"
run(){ local u="-env:UserInstallation=file://$W/.lo-$D-$1"; "$(dirname "$O")/unopkg" add -f "$u" "$X" </dev/null >/dev/null 2>&1
  find "$W" -maxdepth 1 \( -name '*.hwp' -o -name '*.hwpx' \) | sort | awk -v n="$N" -v k="$1" 'NR%n==k' | while read -r f; do b=$(basename "${f%.*}"); [ -s "$W/$D/$b.pdf" ] || echo "$f"; done | xargs -r -n 6 nice "$O" "$u" --headless --convert-to pdf --outdir "$W/$D" >/dev/null 2>&1; }
for ((k=0;k<N;k++)); do run "$k" & done; wait; ls "$W/$D" | wc -l
