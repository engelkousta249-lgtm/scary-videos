#!/bin/bash
# Run in the work folder, after voice.py and img.py. Writes final.mp4. Run as: render.sh
set -e
T=$(cd "$(dirname "$0")" && pwd); N=$(python3 -c "import json;print(len(json.load(open('story.json'))['scenes']))")
python3 $T/sound.py
E1=$(seq 0 2 $((N-1))); O1=$(seq 1 2 $((N-1)))
python3 $T/film.py $E1 & A=$!; python3 $T/film.py $O1 & B=$!; wait $A; wait $B
for i in $(seq 0 $((N-1))); do echo "file '$PWD/s$i.mp4'"; done > l.txt
ffmpeg -y -loglevel error -f concat -safe 0 -i l.txt -i mix.wav -map 0:v -map 1:a -c:v copy -af loudnorm=I=-15:TP=-1.5 -ar 48000 -c:a aac -b:a 160k -shortest -movflags +faststart final.mp4
ls -la final.mp4; ffprobe -v error -show_entries format=duration -of csv=p=0 final.mp4
