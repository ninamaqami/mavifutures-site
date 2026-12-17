# Delta artwork

The field and the strands come from `delta-drawing.jpg`, Nina's drawing from her previous site. The lenses come from real rivers.

- `delta_points.py` reads the drawing and writes the point data for the live field: 76,000 points, each with its position, how much ink it carries and how far downstream it lies. Needs Python 3 and ffmpeg.
- `delta_strands.py` traces single channels out of the drawing and writes `strands.json`. The strand in `src/data/strand.mjs` is its main path with the far tip trimmed and stretched to full width.

```bash
python3 art/delta_points.py art/delta-drawing.jpg public/delta/points.bin /tmp/points-preview.png
```

## Lenses

Each lens shows real waterways from the country it stands for, drawn from OpenStreetMap data (© OpenStreetMap contributors, Open Database Licence). `lenses.json` lists them: the place, the rivers, the centre of the view, half its width in kilometres, and how far each big river has already run when it enters the view.

The rivers are stand-ins at country level. They were chosen without knowing where each project ran, so no lens claims to be a project site. When a site is known, change that lens's `centre`, `half_km` and `water`, then fetch and build again.

```bash
python3 art/lens_waterways.py fetch art/lenses.json /tmp/waterways
```

```bash
python3 art/lens_waterways.py build art/lenses.json /tmp/waterways /tmp/lens-points
```

`build` writes one point file and one preview per lens. The images in `public/lens/` are those point files rendered through the design system's point scene, the same one that draws the field, at 640 and 240 pixels.

Two limits: the Fieldnote tool covers Ghana and Indonesia and its lens shows Ghana only, and Türkiye and Ankara share one lens.

## Sharing image

`og.html` is the 1200 by 630 image that link previews show, built from the home page's delta still and headline. After changing it, render it with Chrome and save it as `public/og.jpg`:

```bash
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --hide-scrollbars --window-size=1200,630 --screenshot=/tmp/og.png "file://$PWD/art/og.html" && ffmpeg -y -i /tmp/og.png -q:v 2 public/og.jpg
```

It needs `npm install` first, because the page loads Inter Tight from `node_modules`.
