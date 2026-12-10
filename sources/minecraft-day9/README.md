# Minecraft — День 9 (исходники)

`render.py` рисует кадры 1080x1920 @30fps, `audio.py` синтезирует музыку и звуки.
Нужны Python 3 + Pillow, numpy, scipy, ffmpeg и шрифт Anton (`../fonts/Anton.ttf` относительно скрипта).

```
python3 audio.py audio.wav
python3 render.py | ffmpeg -f rawvideo -pix_fmt rgb24 -s 1080x1920 -r 30 -i - -i audio.wav \
  -c:v libx264 -crf 19 -pix_fmt yuv420p -c:a aac -b:a 192k -shortest -movflags +faststart day9.mp4
```
