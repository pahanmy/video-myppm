# Video MyPPM (9:16) — 6 part, dibina dengan HyperFrames

| Part | Topik |
| --- | --- |
| 1 | Kenali MyPPM & Cara Log Masuk |
| 2 | Paparan Baharu MyPPM |
| 3 | Isi Laporan Harian |
| 4 | Design PDF & Hantar Laporan |
| 5 | Data Selamat di Google Drive |
| 6 | Kalendar Gaji, Cuti & Sertai Kelas |

## Struktur

- `scripts/build.py` — potongan ayat, kapsyen, zoom, highlight, grafik, bunyi dan muzik. Semua boleh diubah di bahagian atas fail.
- `data/` — transkrip bertanda masa (Whisper large-v3, BM) dan pengesanan suara.
- `parts/partN/index.html` — komposisi HyperFrames (dijana oleh `build.py`).
- `assets/logo-myppm.webp` — logo intro.

## Bina semula

Fail media (video asal, muzik, bunyi) tidak disimpan dalam repo.

```bash
python3 scripts/build.py --source video-asal.mp4 --music carefree.mp3 \
  --sfx <folder sfx media-use> --gsap <gsap.min.js>
```

```bash
npx hyperframes@0.10.81 render parts/part1 -q delivery -o renders/final/MyPPM_Part1.mp4
```

## Kredit

Muzik: "Carefree" oleh Kevin MacLeod (incompetech.com), CC BY 4.0.
