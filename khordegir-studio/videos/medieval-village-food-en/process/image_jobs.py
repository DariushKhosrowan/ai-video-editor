# -*- coding: utf-8 -*-
"""New pictures for What Medieval Villagers Ate Through the Year (built by images.py; the rest of img/ is shared with
medieval-christmas-en and logged the same way in img/LICENSES.md).
name: title (Commons file), mode crop|blur, focus (x, y 0..1), ref (graded picture of the series to match), hd full|crop."""
MS, PH, PA = "wm-trh-february.jpg", "wm-bayleaf.jpg", "wm-bruegel-hunters.jpg"
JOBS = {
    "bruegel-harvesters": dict(title="Pieter Bruegel the Elder- The Harvesters - Google Art Project.jpg", mode="crop", focus=(0.5, 0.6), ref=PA, hd="full",
                               about="Pieter Bruegel the Elder, The Harvesters (1565), The Metropolitan Museum of Art, New York: harvesters at their midday meal"),
    "lut-mill": dict(title="Psalm 103; a watermill - Luttrell Psalter (c.1325-1335), f.181 - BL Add MS 42130.jpg", mode="crop", focus=(0.5, 0.8), ref=MS,
                     about="Luttrell Psalter (Lincolnshire, c. 1325-35), BL Add MS 42130 f. 181: a watermill"),
    "trh-november": dict(title="Les Très Riches Heures du duc de Berry novembre.jpg", mode="blur", ref=MS, hd="full",
                         about="Très Riches Heures du duc de Berry, November (Musée Condé, Chantilly; painted by Jean Colombe, c. 1485-86): pigs fattened on acorns"),
    "trh-july": dict(title="Les Très Riches Heures du duc de Berry juillet.jpg", mode="blur", ref=MS,
                     about="Très Riches Heures du duc de Berry, July (Limbourg brothers, c. 1412-16): harvest and sheep-shearing"),
    "grimani-december": dict(title="15th-century unknown painters - Grimani Breviary - The Month of December - WGA15786.jpg", mode="blur", ref=MS,
                             about="Grimani Breviary, December (Flemish, c. 1490-1510, Biblioteca Marciana, Venice): killing the pig"),
    "tac-cabbage": dict(title="Tacuinum Sanitatis-cabbage harvest.jpg", mode="blur", ref=MS, about="Tacuinum Sanitatis (northern Italy, late 14th century): cabbages"),
    "tac-leeks": dict(title="Tacuinum Pori.jpg", mode="blur", ref=MS, about="Tacuinum Sanitatis (northern Italy, late 14th century): leeks"),
    "tac-onions": dict(title="Tacuinum Cepe.jpg", mode="blur", ref=MS, about="Tacuinum Sanitatis (northern Italy, late 14th century): onions"),
    "tac-garlic": dict(title="Tacuinum sanitatis-garlic.jpg", mode="blur", ref=MS, about="Tacuinum Sanitatis (northern Italy, late 14th century): garlic"),
    "tac-fish": dict(title="Tacuinum Sanitatis-fishing lamprey.jpg", mode="blur", ref=MS, about="Tacuinum Sanitatis (northern Italy, late 14th century): fishing"),
}
