# Violet Vintage

Homepage for Violet Vintage, curated vintage from the 80s through the 00s, sourced in Detroit. A static site with no build step: open `index.html` or serve the folder.

Anything in [brackets] on the page is a placeholder waiting on the real detail. The painted garments stand in for product photos.

## What's here

```
index.html            the page
css/site.css          all styles, tokens at the top
js/site.js            motion and behaviour, no dependencies beyond Lenis
js/vendor/            Lenis smooth scroll (MIT)
fonts/                Bodoni Moda and Jost, trimmed variable woff2 (OFL)
assets/brand/         the original logo files, untouched
assets/               the violet at four sizes, painted pieces, journal crops, brush strokes, icons, share image
tools/paint/          the scripts that made the painted assets
tools/source/         the upscaled violet the assets are cut from
tools/og/             the layout for the share image
```

## Design direction

Built with the [unslop](https://github.com/heydamir/unslop) method: write the direction first, then pass over spacing, color, icons, copy, type, layout, details, visuals and motion one at a time.

- Product: one of one vintage from the 80s to the 00s, picked in Detroit, sold online and at pop ups.
- Character: hand painted, editorial, unhurried.
- World: a painter's table and a fashion magazine page. Violet acrylic on white paper, Didone headlines.
- The two rich moments: the painted violet in the hero, and the rail of painted pieces. Everything else stays quiet.
- Signature: the dab, a small violet dot taken from the logo ring. It separates short phrases and marks where you are in the nav.

Rules the page holds to: one accent color, sentence case everywhere, no uppercase labels, no italics, weights 400 and 500 only, spacing on a 4px grid, no looping animation.

## Motion

- Opening, once per session: the violet blooms petal by petal in the middle of a white page, the ring of type from the logo turns in around it, then the flower travels to its place in the hero as the page arrives. Any tap, click, key or scroll skips it.
- The headline rises word by word, and a brush stroke paints in under "this one".
- The violet's petals close slightly and the flower turns as the hero scrolls away. On a mouse it leans a little toward the pointer.
- Pieces swing in on their hangers as the rail comes into view, and sway once when you hover.
- The decade numerals roll into place, the seal on the portrait turns with the scroll, and the brush stroke in the process section paints across as each step arrives.
- The footer wordmark rises into place as you reach the end of the page, and the violet in it turns upright.
- Smooth scrolling (Lenis) runs on mouse and trackpad only. Touch devices keep native scrolling.

With `prefers-reduced-motion` the opening is skipped and everything is in place from the start. With scripts off, or if the script fails to load, the page shows itself complete.

## The painted assets

No photo or image generator was used. The violet is the one from the logo, upscaled 4x and cleaned. The garments, journal crops and brush strokes are drawn by `tools/paint/painter.py`, a small bristle brush simulator that takes its colors from the real violet.

To rebuild them:

```bash
pip install pillow numpy scipy skia-python
```

```bash
cd tools/paint && python build_assets.py
```

A single group can be rebuilt by name: `violet`, `pieces`, `journal`, `strokes` or `icons`.

`upscale.py` remakes `tools/source/violet-master.webp` from `assets/brand/violet.png`. It needs `opencv-contrib-python-headless` 4.x and the `EDSR_x4.pb` model from [Saafke/EDSR_Tensorflow](https://github.com/Saafke/EDSR_Tensorflow) in `tools/paint/models/` (not checked in).

The share image is `tools/og/og.html` opened at 1200 by 630 and saved to `assets/og.jpg`.

## Before launch

- Replace every [bracket] with the real detail, and the painted pieces with product photos.
- The headline, intro, section lines and process steps are draft copy to confirm with the client.
- The sign up form shows a thank you but does not send the address anywhere yet. It needs an email service.
- `og:image` needs the full site address once the domain is set.
- Product, shop and footer links point at sections of this page until the shop exists.

## Credits

- Design method: [unslop](https://github.com/heydamir/unslop) by Damir Sokolovsky ([@heydamir](https://github.com/heydamir)), CC BY 4.0.
- [Lenis](https://github.com/darkroomengineering/lenis) by darkroom.engineering, MIT. License in `js/vendor/`.
- [Bodoni Moda](https://github.com/indestructible-type/Bodoni) and [Jost](https://github.com/indestructible-type/Jost) by indestructible type, SIL Open Font License. Licenses in `fonts/`.
- The two arrow icons are from [Lucide](https://lucide.dev), ISC.
