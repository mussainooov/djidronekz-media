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

## С озвучкой (46,5 с)
Таймлайн растянут под длину озвучки `voiceover.mp3` (STRETCH = 46.5/42), музыка приглушается под голосом:
```
python3 audio2.py audio.wav
ffmpeg -i audio.wav -i voiceover.mp3 -filter_complex "\
[0:a]atempo=0.9032,volume=0.9,apad[bed];\
[1:a]aresample=48000,highpass=f=80,acompressor=threshold=0.1:ratio=3:attack=5:release=120,loudnorm=I=-15:TP=-1.5:LRA=7,pan=stereo|c0=c0|c1=c0,apad,asplit=2[vo][sc];\
[bed][sc]sidechaincompress=threshold=0.02:ratio=8:attack=15:release=350:makeup=1[duck];\
[duck][vo]amix=inputs=2:weights=0.7 1:normalize=0:duration=longest,alimiter=limit=0.95,atrim=0:46.5[out]" -map "[out]" -ar 48000 mix.wav
STRETCH=1.10714 python3 render2.py | ffmpeg -f rawvideo -pix_fmt rgb24 -s 1080x1920 -r 30 -i - -i mix.wav \
  -c:v libx264 -crf 19 -pix_fmt yuv420p -c:a aac -b:a 192k -shortest -movflags +faststart day9.mp4
```
