#!/bin/bash
# fundido de salida del audio (0.5 s, termina 0.25 s antes del final): quita clics/ruidos en la cola sin re-renderizar el video
f="$1"; d=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$f"); st=$(python3 -c "print(max($d-1.0,0))")
ffmpeg -v error -y -i "$f" -c:v copy -af "afade=t=out:st=$st:d=0.35" -c:a aac -b:a 192k "${f%.mp4}._pf.mp4" && mv "${f%.mp4}._pf.mp4" "$f"
