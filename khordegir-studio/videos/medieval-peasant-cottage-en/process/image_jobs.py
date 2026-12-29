# -*- coding: utf-8 -*-
"""New pictures for Inside a Medieval Peasant Cottage (built by images.py; the rest of img/ is shared with
medieval-christmas-en and logged the same way in img/LICENSES.md).
name: title (Commons file), mode crop|blur, focus (x, y 0..1), ref (graded picture of the series to match), hd full|crop."""
MS, PH, SN = "wm-trh-february.jpg", "wm-bayleaf.jpg", "wm-bruegel-hunters.jpg"
JOBS = {
    "wp-village": dict(title="Above Wharram Percy - geograph.org.uk - 7843432.jpg", mode="crop", focus=(0.5, 0.5), ref=PH,
                       about="Wharram Percy deserted medieval village, North Yorkshire: the valley and the site of the village from above (modern photo)"),
    "wp-church-pond": dict(title="Millpond and church at Wharram Percy - geograph.org.uk - 3540768.jpg", mode="crop", focus=(0.5, 0.5), ref=PH,
                           about="Wharram Percy: the millpond and the ruined church of St Martin (modern photo)"),
    "wp-cattle": dict(title="Wharram Percy - geograph.org.uk - 5524515.jpg", mode="crop", focus=(0.5, 0.5), ref=PH,
                      about="Wharram Percy deserted medieval village (modern photo)"),
    "cruck-cottage": dict(title="Cruck Cottage, Upton Magna - geograph.org.uk - 7126844.jpg", mode="crop", focus=(0.5, 0.5), ref=PH,
                          about="Cruck Cottage, Upton Magna, Shropshire: a cruck-framed cottage (modern photo)"),
    "wattle": dict(title="Wattle and daub construction.jpg", mode="crop", focus=(0.5, 0.5), ref=PH,
                   about="Wattle and daub: woven hazel panels with clay daub (reconstruction, modern photo)"),
    "key": dict(title="Medieval key (FindID 990855).jpg", mode="blur", ref=MS,
                about="A medieval iron key, Portable Antiquities Scheme find"),
    "whorl": dict(title="Medieval spindle whorl (FindID 868313).jpg", mode="blur", ref=MS,
                  about="A medieval spindle whorl, Portable Antiquities Scheme find"),
    "jug": dict(title="Medieval jug.jpg", mode="blur", ref=MS, about="A medieval glazed pottery jug (museum photo)"),
    "sheep-pen": dict(title="Sheep pen (Luttrell Psalter).png", mode="blur", ref=MS,
                      about="Luttrell Psalter (Lincolnshire, c. 1325-35), BL Add MS 42130 f. 163v: sheep in a wattle pen"),
    "ht-platform": dict(title="Hound Tor Longhouse Raised platform.JPG", mode="crop", focus=(0.5, 0.55), ref=PH,
                        about="Hound Tor deserted medieval village, Dartmoor: the raised upper (living) end of a longhouse"),
}
