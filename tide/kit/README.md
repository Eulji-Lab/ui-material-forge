# Tideglass production kit

One text-only Gemini Nano Banana 3 generation (4:3, 1K) produced [source.png](source.png) using [this brief](prompt.txt). The key constraints were straight uninterrupted rails, blank gradient fields, ornament confined to corners and ends, and separate icons. No painted text. The contrasting green matte is intentional.

Rebuild from the public repository root after installing the Python dependencies in the main guide. Pick a fresh output directory. Add --chrome to repeat the browser checks with Playwright and Chrome.

~~~sh
python -B tide/kit/rebuild.py ui-material-forge/scripts tide-rebuilt
~~~

The script verifies the original sheet hash, measures separated sprites, removes the matte, and builds the two layouts. The six cutouts were not repainted or flattened. The fixed caps and target placements are specific to this sheet. A new generation requires new measurements. The button uses 147 px at each end. The panel uses 155 px on each side and 135 px above and below. The slot and three icons are fixed artwork.

To try other layouts, copy this folder, edit the nodes in the copied recipe and run the public Forge CLI with the copied recipe as input. Keep the included input hashes intact unless you explicitly remeasure changed assets. Running rebuild.py recreates the two original layouts from the frozen sheet.

~~~sh
python ui-material-forge/scripts/forge.py build tide/kit/recipe.json --out tide-build
python ui-material-forge/scripts/forge.py replay tide-build/bundle --out tide-replay
~~~

- [Baseline](baseline.png) shows the full-size keyed artwork composited over navy. Compare it with [the reassembled kit](reference.png). [An alternate layout](detail.png) changes both panel and button sizes and repeats the slot.
- [Report](report.json) compares the optimized full-size atlas with the optimized compact atlas. Sizes in bytes cover the base PNG and assembly JSON. RGBA8 counts exclude mipmaps, driver overhead and temporary buffers. The optional material texture is reported separately.
- The replay check compares packed assets with the selected assembly. Compaction tolerates small deviations from the original. Actual visual acceptance, gameplay and runtime performance require separate checks.
