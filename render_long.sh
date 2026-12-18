#!/bin/zsh
# Renders the long timer in 5-minute chunks (each exactly 9000 frames), joins them and adds the sound.
set -e
cd "$(dirname "$0")"
END=$(python3 -c "import json;print(json.load(open('t/focus.json'))['end'])")
rm -f t/long-list.txt
off=0; k=0
while python3 -c "import sys;sys.exit(0 if $off < $END else 1)"; do
  dur=$(python3 -c "print(min(300, $END - $off))")
  python3 build.py long $off $dur
  (cd long && npx --yes hyperframes@0.8.216 render --fps 30 -o ../t/long-$k.mp4 > ../t/long-$k.log 2>&1)
  echo "file 'long-$k.mp4'" >> t/long-list.txt
  echo "chunk $k ($off s, $dur s) done"
  off=$(python3 -c "print($off + 300)"); k=$((k+1))
done
ffmpeg -v error -y -f concat -safe 0 -i t/long-list.txt -map 0:v -c copy t/long-video.mp4
ffmpeg -v error -y -i t/long-video.mp4 -i t/long-mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart focus-timer-25-5.mp4
ffprobe -v error -show_entries format=duration -of csv=p=0 focus-timer-25-5.mp4
