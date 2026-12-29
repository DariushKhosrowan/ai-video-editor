# -*- coding: utf-8 -*-
"""High-resolution versions (img/hd/) of some of this episode's pictures, for the calm cinema's push-ins and traverses
(built by images.py; the 1920 files in img/ come from `khordegir generate` / ../generate.yaml, same Commons files).
name: title (Commons file), mode crop|blur, focus (x, y 0..1), ref (graded 1920 file to match), hd full|crop."""
JOBS = {
    "rv-girtin": dict(title="Thomas Girtin - Rievaulx Abbey, Yorkshire - Google Art Project.jpg", ref="rv-girtin.jpg", hd="full", mix=0.9, hd_only=True,
                      about="Thomas Girtin, Rievaulx Abbey, Yorkshire (watercolour, c. 1798)"),
    "rv-turner": dict(title="Rivaux Abbey, Yorkshire (Liber Studiorum, part X, plate 51) MET DP821489.jpg", ref="rv-turner.jpg", hd="full", mix=0.9, hd_only=True,
                      box=(0.06, 0.09, 0.96, 0.86), about="J. M. W. Turner, Rivaux Abbey, Yorkshire (Liber Studiorum, 1812), The Met"),
    "rv-greater-1908": dict(title="The greater abbeys of England (1908) (14598412010).jpg", ref="rv-greater-1908.jpg", hd="full", mix=0.9, hd_only=True,
                            about="Rievaulx valley, painting in The Greater Abbeys of England (1908)"),
    "pm-rievaulx": dict(title="Penny Magazine 1836 241 The Abbey of Rievaulx.jpg", ref="pm-rievaulx.jpg", hd="full", mix=0.9, hd_only=True,
                        about="The Abbey of Rievaulx, Penny Magazine engraving (1836)"),
    "rv-terrace": dict(title="Rievaulx Terrace from Flickr 15.jpg", ref="rv-terrace.jpg", hd="crop", mix=0.9, hd_only=True, focus=(0.5, 0.5),
                       about="Rievaulx Abbey seen from Rievaulx Terrace"),
}
