# From a concept to a running screen

Run from the installed skill folder with Python 3.11. Use fresh output paths. The bundled example is a synthetic control for exercising the pipeline.

~~~sh
python -m pip install -r scripts/requirements.txt
python scripts/forge.py build example/spec.json --out trial-run
python scripts/forge.py replay trial-run/bundle --out replay-run
~~~

## Measure and author

For a separated input sheet use `python scripts/forge.py observe sheet.png --out draft.json --gap 3 --tolerance 12`. Verify that each proposed crop includes the shadow and excludes its neighbors. Detection relies on transparent or uniform margins and clear gaps. Use measured crops or clean replacement layers for overlaps. Never flatten the full source into a UI part.

Paths resolve relative to the recipe. Keep the SHA-256 of the source and each separate file layer current after reviewing changed artwork. Preserve a reference scene at the original canvas size. Set `insets` in left, top, right, bottom order. For a horizontal slice use zero top and bottom. Check that the scaled end caps leave a positive center and enough room for content. A copy of the reference scene with new node positions can share its families.

For a runnable second scene, copy `example/spec.json` to `example/two.json` and add the following entry **inside** its `scenes` object alongside `reference`. Keep the original `test` family and its two 32-pixel end caps.

~~~json
"wide": {
  "size": [480, 200],
  "nodes": [
    {"id": "confirm", "family": "test", "z": 1, "rect": [16, 20, 448, 160]}
  ],
  "bindings": [
    {"id": "caption", "parent": "confirm", "rect": [64, 48, 320, 64],
     "semantic": "confirm_label", "content_type": "text"}
  ]
}
~~~

Run `python scripts/forge.py build example/two.json --out two-run`. The node rectangle uses canvas coordinates. The binding starts at (80, 68) on the canvas because its coordinates are relative to the control. The caption remains empty until the engine draws it.

## Inspect the build

- In `comparison.json`, compare reconstruction errors against the source and inspect actual usage by scene. Compare the visible silhouette, edge light, pattern scale and text clearance separately. A clean replay alone cannot establish source fidelity.
- In `slices.json`, check individual rejection reasons and the final choice. Center resampling can be rejected while lossless packing still improves storage. Use `--lossless` to skip center resampling and automatic material extraction. This does not undo changes from source extraction.
- In `materials.json`, inspect candidates and skipped parts. A successful slice does not guarantee a usable material. Use `--no-materials` to omit extraction while retaining normal slice selection.
- With local Chrome and Playwright available, add `--chrome` for the browser check. Review the actual target screen on its narrowest and widest layouts, including state changes, text and touch or keyboard input.

## Integrate the selected bundle

Keep the top-level `bundle/trial.png` and `bundle/trial.json` together. Follow `unpack` in `scripts/forge.py` for storage aliases, trimming and restored dimensions. Drawing raw packed rectangles can shift padded sprites. Follow `stretch` in `scripts/shop.py` for destination caps, and draw nodes in z order. The base replay outputs transparent layers without live text or shader effects. For a base comparison use the same background as the reference.

Apply optional materials after restoring the base and before drawing foreground ornaments and data. Repaint from the clean base on each change. Verify that the original appearance returns after a theme round trip. If the shader is unavailable, keep the base visible. Report additional texture cost separately from the base atlas. Measure draw calls and frame time in the actual engine before claiming a performance gain.

The [runner notes](runner.md) and [material reference](materials.md) include further details in Korean.
