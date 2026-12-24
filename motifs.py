"""Small woven patches, drawn stitch by stitch and turned into SVG at build time.
Letters are brand colours, "." is the background cloth showing through."""

COLORS = {"n": "#232c52", "b": "#3a5a9b", "k": "#a9c3de", "s": "#ecd6a4", "m": "#dbe6f2", "w": "#ffffff"}

# name: (background, border thread, 13 x 13 picture)
ART = {
    "browser": ("b", "s", """
wwwwwwwwwwwww
wswkwnnnnnnnw
wwwwwwwwwwwww
wnnnnnnnnnnnw
wnkkkkknsssnw
wnkkkkknsssnw
wnkkkkknsssnw
wnnnnnnnnnnnw
wnwwwwwwwwwnw
wnnnnnnnnnnnw
wnwwwwwwnnnnw
wnnnnnnnnnnnw
wwwwwwwwwwwww"""),
    "shop": ("n", "k", """
.............
ssswwssswwsss
ssswwssswwsss
ssswwssswwsss
.s..w.s.w..s.
.kkkkkkkkkkk.
.kkkkkkkkkkk.
.knnnkksssbk.
.knnnkksssbk.
.knnnkksssbk.
.kkkkkksssbk.
.kkkkkksssbk.
wwwwwwwwwwwww"""),
    "phone": ("k", "b", """
...nnnnnnn...
..nnnnwnnnn..
..nwwwwwwwn..
..nwssswwwn..
..nwssswwwn..
..nwwwwwwwn..
..nwbbbbbwn..
..nwwwwwwwn..
..nwbbbwwwn..
..nwwwwwwwn..
..nnnnnnnnn..
..nnnnsnnnn..
...nnnnnnn..."""),
    "chart": ("n", "s", """
.............
..........ss.
..........ss.
..........ss.
.......kk.ss.
.......kk.ss.
....ww.kk.ss.
....ww.kk.ss.
.bb.ww.kk.ss.
.bb.ww.kk.ss.
.bb.ww.kk.ss.
.............
wwwwwwwwwwwww"""),
    "calendar": ("s", "n", """
...n.....n...
.nnnnnnnnnnn.
.nnnnnnnnnnn.
.wwwwwwwwwww.
.wbwbwbwbwbw.
.wwwwwwwwwww.
.wbwbwbwbwbw.
.wwwwwwwwwww.
.wbwbwnwbwbw.
.wwwwnnnwwww.
.wbwbwnwbwbw.
.wwwwwwwwwww.
............."""),
    "book": ("b", "k", """
.............
.wwww...wwww.
wwwwww.wwwwww
wbbbww.wwbbbw
wwwwwwswwwwww
wbbbbwswbbbbw
wwwwwwswwwwww
wbbbbwswbbbbw
wwwwwwswwwwww
wbbbwwswwbbbw
wwwwwwswwwwww
.sssssssssss.
......s......"""),
    "finger": ("n", "b", """
....wwwww....
..ww.....ww..
.w..sssss..w.
w..s.....s..w
w.s..kkk..s.w
w.s.k...k.s.w
w.s.k.w.k.s.w
w.s.k.w.k.s.w
w.s.k.w.k.s.w
..s.k.w.k.s..
..s.k.w.k.s..
....k.w.k....
......w......"""),
    "bulb": ("b", "n", """
......s......
.s.........s.
....sssss....
...sswwwss...
..sswssswss..
s.sssssssss.s
..sssnsnsss..
..ssssnssss..
...sssnsss...
....ssnss....
....kkkkk....
....nnnnn....
.....kkk....."""),
}


def svg(rows, cls, fringe=False):
    """Merges each run of one colour into a single rect, then lays the thread texture over the top."""
    h, w, out = len(rows), len(rows[0]), []
    for y, row in enumerate(rows):
        assert len(row) == w, (cls, y, row)
        x = 0
        while x < w:
            n = x
            while n < w and row[n] == row[x]:
                n += 1
            out.append(f'<rect x="{x}" y="{y}" width="{n - x}" height="1" fill="{COLORS[row[x]]}"/>')
            x = n
    loose = "".join(f"M{x}.5 {h}v{2 + x % 3 * .3:.1f}" for x in range(w)) if fringe else ""
    loose = loose and f'<path d="{loose}" stroke="#535c7e" stroke-width=".22"/>'
    return (f'<svg class="{cls}" viewBox="0 0 {w} {h + 3 * fringe}" shape-rendering="crispEdges" aria-hidden="true">'
            f'{"".join(out)}<rect width="{w}" height="{h}" fill="url(#weft)"/>{loose}</svg>')


def patch(name):
    """A service icon: the picture between two bands of stitching."""
    ground, trim, art = ART[name]
    art = [f"{ground}{ground}{r}{ground}{ground}".replace(".", ground) for r in art.split()]
    beads = "".join(trim if x % 4 in (0, 3) else ground for x in range(17))
    return svg([trim * 17, beads, *art, beads, trim * 17], "patch", fringe=True)


def portrait(i):
    """A woven picture frame. Holds a stitched figure until there is a photo to put in it."""
    w, h, t = 35, 41, 5
    ground, teeth, figure = [("n", "s", "b"), ("b", "w", "n"), ("n", "k", "b")][i % 3]
    rows = []
    for y in range(h):
        row = ""
        for x in range(w):
            d = min(x, y, w - 1 - x, h - 1 - y)
            along = x if d in (y, h - 1 - y) else y
            if d < t:
                row += "s" if d == t - 1 else ground if d == 0 or abs(along % 6 - 3) < d - 0.5 else teeth
            else:
                head = ((x - 17) / 5) ** 2 + ((y - 17) / 6.5) ** 2 < 1
                neck = abs(x - 17) < 3 and 20 < y < 28
                body = ((x - 17) / 10.5) ** 2 + ((y - 36) / 11.5) ** 2 < 1
                row += figure if head or neck or body else "m"
        rows.append(row)
    return svg(rows, "woven-frame")
