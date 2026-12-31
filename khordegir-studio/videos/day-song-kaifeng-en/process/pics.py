# -*- coding: utf-8 -*-
"""All pictures of the episode: one table -> ../generate.yaml (python3 process/pics.py). Real PD/CC only, no AI.
`box` = [x0,y0,x1,y1] in SOURCE pixels. hd pictures are 2880x1620 (zoom headroom for push-ins); pano = whole wide painting
(traverse); 1920 = ordinary picture. `use` = the first beat that shows it (generate.yaml `beat:`)."""
from pathlib import Path
import json
import sys

S = lambda n: f"File:Along the River During the Qingming Festival Section {n}.jpg"
HD, FULL, PANO = [2880, 1620], [1920, 1080], [5760, 1350]

PICS = [
    # name, commons file, crop (box | None | "blur"), size, first beat, subject
    ("pano1", S(1), [0, 0, 7683, 1800], PANO, 2, "Along the River During the Qingming Festival (Song handscroll, Palace Museum, Beijing): the city end, with the collectors' seals — whole section 1"),
    ("pano2", S(2), [0, 0, 7683, 1800], PANO, 4, "Along the River During the Qingming Festival: whole section 2 (the road with pines and carts)"),
    ("pano3", S(3), [0, 0, 7683, 1800], PANO, 11, "Along the River During the Qingming Festival: whole section 3 (the Rainbow Bridge)"),
    ("pano4", S(4), [0, 0, 7683, 1800], PANO, 3, "Along the River During the Qingming Festival: whole section 4 (the wharf and boats)"),
    ("qm-boats", S(4), [200, 0, 3400, 1800], HD, 10, "Qingming scroll: boats moored at the wharf (section 4, detail)"),
    ("qm-teahouses", S(4), [3300, 0, 6500, 1800], HD, 5, "Qingming scroll: riverside shops and teahouses under bare willows (section 4, detail)"),
    ("qm-arrivals", S(4), [4483, 0, 7683, 1800], HD, 18, "Qingming scroll: travellers with donkeys arriving along the bank (section 4, detail)"),
    ("qm-bridge", S(3), [3000, 0, 6200, 1800], HD, 1, "Qingming scroll: the Rainbow Bridge (section 3, detail)"),
    ("qm-crowd", S(3), [3000, 100, 5400, 1450], HD, 1, "Qingming scroll: the crowd on the bridge (section 3, detail)"),
    ("qm-mast", S(3), [3900, 150, 6300, 1500], HD, 1, "Qingming scroll: the boat with its mast still up, beside the bridge (section 3, detail)"),
    ("qm-scaffold", S(3), [500, 0, 3700, 1800], HD, 13, "Qingming scroll: a tall frame of poles beside the street near the bridge (section 3, detail)"),
    ("qm-willows", S(3), [4483, 0, 7683, 1800], HD, 12, "Qingming scroll: willows, boats and the riverbank (section 3, detail)"),
    ("qm-umbrellas", S(3), [2000, 250, 4600, 1712], HD, 19, "Qingming scroll: stalls under umbrellas at the foot of the bridge (section 3, detail)"),
    ("qm-carts", S(2), [1000, 0, 4200, 1800], HD, 8, "Qingming scroll: ox-carts and pack animals on the road (section 2, detail)"),
    ("qm-shop", S(2), [4200, 100, 7000, 1675], HD, 7, "Qingming scroll: a shop with a loaded wagon and bare trees (section 2, detail)"),
    ("qm-pines", S(2), [0, 0, 3200, 1800], HD, 3, "Qingming scroll: pines and travellers on the country road (section 2, detail)"),
    ("qm-street", S(1), [1700, 0, 4900, 1800], HD, 5, "Qingming scroll: the busy street inside the city (section 1, detail)"),
    ("qm-inn", S(1), [3700, 0, 6300, 1462], HD, 5, "Qingming scroll: a large inn with its flags and balcony (section 1, detail)"),
    ("qm-gate", S(1), [4483, 0, 7683, 1800], HD, 2, "Qingming scroll: the city gate-tower, camels and carts (section 1, detail)"),
    ("qm-seals", S(1), [0, 0, 3200, 1800], HD, 3, "Qingming scroll: the end of the scroll with collectors' seals (section 1, detail)"),
    ("jinming", "File:宋 金明池爭標圖.jpg", [0, 1100, 4323, 3532], HD, 17, "Contest on Jinming Pond, Kaifeng (Song painting attributed to Zhang Zeduan; Tianjin Museum)"),
    ("qin", "File:Songhuizong cropped 赵佶听琴图轴.jpg", [0, 150, 2368, 1482], FULL, 17, "Listening to the Qin (Song court painting attributed to Emperor Huizong; Palace Museum, Beijing)"),
    ("parakeet", "File:Emperor Huizong - Five-colored parakeet on a blossoming apricot tree - Google Art Project.jpg", [500, 300, 6000, 3394], HD, 23, "Five-coloured parakeet on a blossoming apricot tree (Emperor Huizong, early 12th c.; Museum of Fine Arts, Boston)"),
    ("finches", "File:北宋 徽宗 竹禽圖 卷-Finches and bamboo MET DP151504 CRD.jpg", [0, 0, 3669, 2064], FULL, 23, "Finches and bamboo (Emperor Huizong, Northern Song; Metropolitan Museum of Art)"),
    ("portrait", "File:Seated Portrait of Emperor Song Huizong.tif", "blur", FULL, 23, "Seated portrait of Emperor Song Huizong (Southern Song album leaf, National Palace Museum, Taipei)"),
    ("tea", "File:撵茶图轴.宋.刘松年绘.绢本设色.台北故宫博物院藏.jpg", [0, 400, 6234, 3907], HD, 14, "Making and serving tea (Liu Songnian, Southern Song, National Palace Museum, Taipei)"),
    ("peddler", "File:李嵩货郎图卷.png", [0, 0, 9030, 3023], [4320, 1446], 9, "The Knick-knack Peddler (Li Song, Southern Song, handscroll)"),
    ("star1", "File:Su Song Star Map 1.JPG", "blur", FULL, 22, "Star map from Su Song's Xinyixiang fayao (1092)"),
    ("star2", "File:Su Song Star Map 2.JPG", "blur", FULL, 22, "South-polar star map from Su Song's Xinyixiang fayao (1092)"),
    ("clock", "File:Clock Tower from Su Song's Book desmear.JPG", "blur", FULL, 22, "Diagram of Su Song's astronomical clock tower, from his book of 1092"),
    ("pagoda-tall", "File:1049 AD Iron Pagoda, Northern Song Dynasty, Kaifeng 06.jpg", [0, 900, 3168, 2682], HD, 6, "The Iron Pagoda, Kaifeng (built 1049)"),
    ("pagoda-temple", "File:1049 AD Iron Pagoda, Northern Song Dynasty, Kaifeng 01.jpg", [0, 300, 3888, 2487], HD, 6, "The Iron Pagoda and temple roof, Kaifeng"),
    ("glaze-brick", "File:20241025 Brown Glazed Brick of the Iron Pagoda with Flower Patterns, Song Dynasty.jpg", None, FULL, 27, "Glazed brick of the Iron Pagoda with flower patterns, Song dynasty (museum photo)"),
    ("wall-brick", "File:20251026 Brick from Dongjing City Wall.jpg", None, FULL, 24, "Brick from the wall of Dongjing (Kaifeng), Song dynasty (National Museum of China)"),
    ("eave-tiles", "File:20241025 Eave End Tiles, Song Dynasty.jpg", None, FULL, 25, "Eave-end tiles, Song dynasty, found at Dongjing (Kaifeng Museum)"),
    ("lion-mold", "File:20241025 Pottery Mold with Lion Patterns, Song Dynasty.jpg", None, FULL, 25, "Pottery mould with lion patterns, Song dynasty, found at Dongjing"),
    ("model", "File:Zhang Zeduan Painting Model- Northern Song at Qingming.jpg", [0, 200, 4752, 2873], HD, 11, "Museum model of the Rainbow Bridge scene (Song-Yuan Gallery, Henan Museum) — a modern reconstruction"),
]


def name_to_file(name, size):
    return ("img/hd/" if size == HD else "img/") + name + ".jpg"


def emit(path):
    L = ["# Pictures for \"Inside the Scroll: One Day in Song Dynasty Kaifeng\" (Mazda Media, calm history).",
         "# python3 -m khordegir generate videos/day-song-kaifeng-en   (resumable; licences -> img/LICENSES.md)",
         "# Every picture is a real public-domain / CC file; no AI pictures. `grade: calm` = warm, dim, soft vignette.",
         "# Generated from process/pics.py - edit the table there.",
         "size: [1920, 1080]", "quality: 90", "grade: calm", "build: stills", "images:"]
    for name, com, crop, size, beat, subj in PICS:
        f = name_to_file(name, size)
        parts = [f"file: {f}", f"beat: {beat}", "subject: " + json.dumps(subj, ensure_ascii=False),
                 f'commons: "{com}"']
        if crop is not None:
            parts.append("crop: " + (crop if isinstance(crop, str) else str(crop)))
        if size != [1920, 1080]:
            parts.append(f"size: {size}")
        L.append("  - {" + ", ".join(parts) + "}")
    Path(path).write_text("\n".join(L) + "\n", encoding="utf-8")


if __name__ == "__main__":
    emit(Path(__file__).resolve().parent.parent / "generate.yaml")
    print(len(PICS), "pictures")
