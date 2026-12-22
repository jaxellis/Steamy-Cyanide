# Steamy-Cyanide

A black and cyan theme for Steam. The Library background is pure black, with
dark gray panels and cyan highlights for sidebar icons, scrollbars, and
download stats. The theme also covers game pages, mini profiles, and
Friends & Chat.

## Install

1. Download and extract [SFP](https://github.com/PhantomGamers/SFP/releases/latest)
   and [Steamy-Cyanide](https://github.com/jaxellis/Steamy-Cyanide/archive/refs/heads/main.zip).
2. Exit Steam. Copy the four CSS files from the theme’s [`steamui`](steamui)
   folder into Steam’s existing `steamui` folder. Back up any files with matching
   names first.
3. Run `SFP_UI` and start Steam through SFP. Leave SFP running while you use
   Steam. See the [SFP instructions](https://github.com/PhantomGamers/SFP#instructions)
   if you usually launch Steam another way.

On a default Windows install, the files should end up here:

```text
C:\Program Files (x86)\Steam\steamui\
├── config.css
├── friends.custom.css
├── libraryroot.custom.css
└── webkit.css
```

## Change the colors

Edit the copy of [`config.css`](steamui/config.css) in your Steam folder.
To swap cyan for another accent, change the first three numbers on both lines
under `/* Custom Color */`. The last number controls opacity.

```css
--yourcolor: rgba(0, 255, 255, 1);
--yourcolordarker: rgba(0, 255, 255, 0.5);
```

To change just one part of the theme, look under `/* FEATURE COLORS */`.
For example, setting `--scrollbar: var(--green);` turns the scrollbars
green and leaves the rest of the accents cyan.

Friends & Chat has its own settings in [`friends.custom.css`](steamui/friends.custom.css).
Colors there use plain RGB values like `8, 127, 35`. You can also change
avatar shape and spacing near the top of the file.

## Updates

The Library and Friends & Chat load most of their CSS from [`web-hosted`](web-hosted)
through GitHub Pages. You only need to copy files again when the files in
`steamui` change. Save your color edits before replacing them.

Steam updates sometimes rename the CSS classes the theme relies on. A GitHub
Actions workflow checks [steamui-watch](https://github.com/beallio/steamui-watch)
daily for those changes in Steam’s stable client and proposes fixes for review.

If a Steam update breaks the theme, [open an issue](https://github.com/jaxellis/Steamy-Cyanide/issues)
with a screenshot of the affected view.

## Credits

Steamy-Cyanide by [JaxEllis](https://github.com/jaxellis), based on
[AikoMidori’s](https://github.com/AikoMidori/) Steam Dark Mode and
[LaserFlash’s Steam Chat Skin](https://github.com/LaserFlash/steam-chat-skin).
[PhantomGamers](https://github.com/PhantomGamers/SFP/) maintains SFP.
