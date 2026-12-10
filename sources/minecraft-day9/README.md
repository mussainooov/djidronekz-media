# Minecraft — День 9 (исходники)

Текущая версия (42 с, сценарий «Визер: нора, щит, подписка, звезда Незера») — `render2.py` + `audio2.py`.
`render.py` — движок рисования (персонаж, Визер, HUD, титры) и первая версия ролика; `audio.py` — звук первой версии.

Нужны Python 3 + Pillow, numpy, scipy, ffmpeg и шрифт Anton (`../fonts/Anton.ttf` относительно скриптов).

```
python3 audio2.py audio.wav
python3 render2.py | ffmpeg -f rawvideo -pix_fmt rgb24 -s 1080x1920 -r 30 -i - -i audio.wav \
  -c:v libx264 -crf 19 -pix_fmt yuv420p -c:a aac -b:a 192k -shortest -movflags +faststart day9.mp4
```
Отдельные кадры для проверки: `python3 render2.py still 4.6 20.5 37.5`.
