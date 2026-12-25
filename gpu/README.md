# GPU に移す（動画の絵作り・書き出し）

2026-12-25 に作った。CPU がほぼ 100% で GPU が余っていたため（troubleshooting #40）。

## どこが重いか（実際に動いていた動画作りの累計）

絵を 1 コマずつ計算する Python（numpy・PIL）が大半で、ffmpeg の書き出しは小さい。**先に移すのは絵の計算**、書き出しはその次。

## 測った結果

| 仕事 | 今（CPU） | GPU | 条件 |
|---|---|---|---|
| 絵の計算（ぼかし 3 種＋明るさの調整・1080×1920 の 1 コマ） | 1,296ms・CPU 時間 1,060ms | **52ms・CPU 時間 21ms** | `frame_sample.py`。絵の差は平均 0.12／255（最大 26） |
| 書き出し（1080×1920・30 コマ） | 20.4 秒・CPU 時間 31.9 秒 | **4.1 秒・CPU 時間 1.3 秒** | `libx264` medium crf 15 と `h264_nvenc` p5 cq 17。ファイルは 11.4MB と 2.4MB＝画質は同じ条件ではない |

どちらも、ほかの仕事で PC が混んでいる時に 1 回ずつ測った値。

## 移し方

1. そのリポの `.venv` に `moderngl` を入れる（1MB 未満）。この PC では、`.venv` の外の Python 3.14 にも 2026-12-25 に入れてある（`moderngl` 5.13.0・`glcontext` 3.3.0。新しい PC では `python -m pip install moderngl`・戻し方は `python -m pip uninstall moderngl glcontext`）。
2. `frame_sample.py` の `Gpu` クラスの形を写す。部品（context・texture・program）は最初に 1 回だけ作り、コマごとに `run` を呼ぶ。
3. 同じコマを今の書き方と GPU の両方で作り、差の平均と最大を出し、目でも比べてから替える。
4. 書き出しは `-c:v h264_nvenc -preset p5 -rc vbr -cq <16〜20> -b:v 0`。元の `crf` と見比べて `cq` を決める。

- 向く物: 画素ごとの計算・ぼかし・拡大縮小・重ね合わせ・色の調整。
- 向かない物: 文字の組み（PIL のまま作って 1 枚の絵として渡す）・順番に決まる計算。
- GPU のメモリは 4GB。並列の本数を増やすより、1 本を GPU で流す方が軽い。
- 画面なしの Chrome で 3D（WebGL）を描く時は、起動の引数に `--use-angle=d3d11 --ignore-gpu-blocklist --enable-gpu`（付けないと CPU の代用品で描く）。
