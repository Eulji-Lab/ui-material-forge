# Design the art for the next layout

Start with two uses of the same element. A short purchase label and a longer localized confirmation need different widths. A list and a detail view can share a frame while needing different amounts of empty space. Record the smallest and largest intended rectangles, the longest label, the viewing scale and the details that should stay recognizable in both uses.

## Separate the two jobs of the artwork

The composed concept establishes the visual hierarchy, lighting and character of the game. Keep that image as a comparison target. A production sheet supplies clean reusable parts. When both are requested, carry the same material descriptions, light direction, edge thickness, corner motifs and palette into both briefs. Supply visual references only when sharing them is permitted. If the optional `ui-forge-art-direction` skill is unavailable, use the constraints below directly.

| Intended use | Request from the artist or generator | Reject or separate when |
| --- | --- | --- |
| Horizontal 3-slice button | Front view, complete left and right caps, straight parallel rails, broad quiet center, lighting consistent across the width | A unique reflection, center gem or taper crosses a cut |
| 9-slice panel | Four distinct but compatible corners, uninterrupted straight edge spans, filled center with room for live content | A border changes width along its length or a corner ornament crosses both stretch axes |
| Adjustable surface | A connected opaque face, a clearly contrasting continuous rim, subtle local grain and legible relief | A central highlight contains a logo, a portrait or lettering that must retain its colors |
| Icon, jewel, badge, crest | Separate full silhouette with its own clear padding | A partly hidden shape would have to be reconstructed from another element |

Ask for real transparency where supported, or a uniform background color absent from the artwork. Leave clear horizontal and vertical gutters wider than the region detector's gap. Keep shadows within each cell. Avoid baked text, numbers, guide marks, checkerboards, scene reflections and overlapping assets. Put details that must keep a constant frequency on separate repeatable layers. A single polished screen can still serve as a visual target when its parts need to be redrawn separately.

## Review the delivered pixels

Measure each new image again. Record its hash, canvas size, alpha bounds and the cuts in local source pixels. Keep the original alongside any repaired layers. Preserve deliberate shape differences rather than forcing mirrored corners. Inspect the assembled control at both target sizes on light and dark backgrounds. Check one face-only recolor and one rim-only change. Compare untouched decorations, transparency and legibility at actual display size.

If the mask catches a pearl, separate the pearl or disable that material. If the artwork has no safe center strip, keep the original size or request a revised part. If packing can preserve a part but resizing fails, label it as fixed art. Document exactly which sizes and effects passed.
