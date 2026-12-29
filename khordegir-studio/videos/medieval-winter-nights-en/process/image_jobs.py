# -*- coding: utf-8 -*-
"""New pictures for How Medieval Peasants Got Through the Long Winter Nights (built by images.py; the rest of img/ is
shared with medieval-christmas-en and logged the same way in img/LICENSES.md).
name: title (Commons file), mode crop|blur, focus (x, y 0..1), ref (graded picture of the series to match), hd full|crop."""
MS, PH, SN = "wm-trh-february.jpg", "wm-bayleaf.jpg", "wm-bruegel-hunters.jpg"
JOBS = {
    "ht-snow": dict(title="Hound Tor in Winter and Snow retouch.jpg", mode="crop", focus=(0.5, 0.5), ref=SN, hd="crop",
                    about="Hound Tor, Dartmoor, in snow (modern photo); the deserted medieval village lies below the tor"),
    "ht-drain": dict(title="Hound Tor Longhouse Shippen drain.JPG", mode="crop", focus=(0.5, 0.55), ref=PH,
                     about="Hound Tor deserted medieval village: the stone drain in the byre (shippon) of a longhouse"),
    "ht-platform": dict(title="Hound Tor Longhouse Raised platform.JPG", mode="crop", focus=(0.5, 0.55), ref=PH,
                        about="Hound Tor deserted medieval village: the raised upper (living) end of a longhouse"),
    "rush-holder": dict(title="Candlestick and rushlight holder MET 164230.jpg", mode="blur", ref=MS,
                        about="A rushlight holder with candle socket (The Met); a later object, shown for the kind of light"),
    "exeter": dict(title="Exeter Book f 107v Barley riddle.jpg", mode="blur", ref=MS, about="The Exeter Book (later 10th century), Exeter Cathedral Library MS 3501, f. 107v (a riddle page)"),
    "piers": dict(title="Piers Ploughman. Middle English Poetry (f.169).jpg", mode="blur", box=(0.0, 0.0, 0.83, 1.0), ref=MS,
                  about="A manuscript page of Piers Plowman (Middle English, late 14th-15th century)"),
    "morris": dict(title="Rocca San Silvestro Nine Men's Morris board.JPG", mode="crop", focus=(0.5, 0.5), ref=PH, hd="crop",
                   about="A nine men's morris (merrills) board cut into stone, Rocca San Silvestro, Tuscany (medieval mining village)"),
    "icicles-thatch": dict(title="Icicles on the thatch - geograph.org.uk - 2210002.jpg", mode="crop", box=(0.12, 0.0, 1.0, 0.5), focus=(0.5, 0.5), ref=SN,
                           about="Icicles hanging from a thatched roof (modern photo)"),
    "tac-wool": dict(title="Tacuinum Sanitatis. Wool clothing.jpeg", mode="blur", ref=MS,
                     about="Tacuinum Sanitatis (northern Italy, late 14th century): woollen clothing, a winter scene by the fire"),
    "tac-thresh": dict(title="Tacuinum Sanitatis-threshing.jpg", mode="blur", ref=MS,
                       about="Tacuinum Sanitatis (northern Italy, late 14th century): threshing"),
}
