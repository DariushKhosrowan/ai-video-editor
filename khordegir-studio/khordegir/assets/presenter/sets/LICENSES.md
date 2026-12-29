# Presenter Studio sets — image licences

| Set | File | Source | Author | Licence | Notes |
|---|---|---|---|---|---|
| black, neutral, calm-study, library-window, modern-studio | `*/bg.jpg`, `*/mid.png`, `*/fg.png`, `*/thumb.jpg` | painted procedurally by `khordegir/presenter_sets.py` | Khordegir Studio | MIT (repo `/LICENSE`) | no photographs |
| dark-studio | `dark-studio/bg.jpg`, `thumb.jpg` | HDRI "Colorful Studio" — https://polyhaven.com/a/colorful_studio (file: https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/8k/colorful_studio_8k.hdr, SHA-256 `cce42bcff0dc2118fe90d0fecbb66ba597e28a00134b73e91c60602b41c84064`) | Sergej Majboroda / Poly Haven | CC0 1.0 (https://polyhaven.com/license) | view yaw 152°, 58° h-FOV; lens blur, grade, vignette, grain by `khordegir/presenter_plates.py` |
| dark-studio-warm | `dark-studio-warm/bg.jpg`, `thumb.jpg` | same HDRI | Sergej Majboroda / Poly Haven | CC0 1.0 | view yaw 333° (bar wall, Edison bulbs) |
| dark-studio-cool | `dark-studio-cool/bg.jpg`, `thumb.jpg` | same HDRI | Sergej Majboroda / Poly Haven | CC0 1.0 | view yaw 244° (plank wall, plant, window), graded cool |

Re-bake: `python -m khordegir presenter plates` (downloads the HDRI once into `~/.khordegir/hdri`, checks its SHA-256).
