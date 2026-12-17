# UI Material Forge

**Turn AI game UI mockups into reusable game screens that keep the quality of the original art.**

A beautiful shop mockup is still a flat image. A game needs empty frames, buttons that fit different labels, items you can select, and an inventory that looks as carefully drawn as the shop. UI Material Forge helps you keep the painted details while turning the design into parts you can use again.

[Watch the 18-second demo](https://eulji-lab.github.io/ui-material-forge/tide/showcase.mp4) · [Compare the concept and live shop](https://eulji-lab.github.io/ui-material-forge/) · [Edit five screens together](https://eulji-lab.github.io/ui-material-forge/tide/) · [Download both skills](https://eulji-lab.github.io/ui-material-forge/forge-skills.zip) · [한국어 데모](https://eulji-lab.github.io/ui-material-forge/?lang=ko)

| AI concept | Working shop rendered from the atlas |
| --- | --- |
| [![Tideglass concept](tide/concept.png)](tide/concept.png) | [![Live shop capture](tide/market.png)](https://eulji-lab.github.io/ui-material-forge/) |

Try selecting the compass and buying it. Then [open the five-screen editor](https://eulji-lab.github.io/ui-material-forge/tide/), change one surface color and drag the width controls. The same six sprites serve the shop, inventory, upgrade, settings and reward views. The two demos have independent sample data.

[![Five layouts sharing one set of parts](tide/screens.png)](https://eulji-lab.github.io/ui-material-forge/tide/)

### How the artwork becomes a kit

1. **Set a visual target.** Preserve the character of the painted gold corners, the pearl highlights and the hierarchy of the original shop. Compare the finished screens side by side, including the differences in the scenery, crest and lettering.
2. **Get clean parts.** Keep the parts you can isolate. When a price or item hides the panel beneath it, obtain clean art for that layer. For Tideglass we generated the [concept](tide/concept.txt), [clean parts sheet](tide/kit/prompt.txt) and [underwater scene](tide/sea.txt) separately with Gemini Nano Banana 3 from a common design direction. The live shop never draws the concept image as its background.
3. **Assemble and check.** Measure the fixed corners and end caps. Forge tests smaller centers at three scales, packs the atlas, extracts material masks and checks the rebuilt layouts. Review the results at real game sizes. The concept comparison is visual. The numerical checks compare parts from the clean sheet to their packed versions.

| [Generated parts sheet](tide/kit/source.png) | [Packed atlas](tide/kit/atlas.png) | [Build evidence](tide/kit/report.json) |
| --- | --- | --- |
| <img src="tide/kit/source.png" width="370" alt="Isolated UI art"> | <img src="tide/kit/atlas.png" width="115" alt="Six packed sprites"> | Panel 976 × 340 → 358 × 334<br>Button 745 × 141 → 358 × 141<br>Base RGBA8 size down 43.9%<br>Optional material page adds 751,512 bytes |

### Reproduce the example

Extract [both agent skills](forge-skills.zip) into your skills folder. The [art direction skill](ui-forge-art-direction/SKILL.md) prepares matched briefs for a composed concept and reusable artwork. The [Forge skill](ui-material-forge/SKILL.md) covers measurement, slicing, material extraction, packing and verification. Image generation uses your chosen provider separately. The example below uses frozen artwork and makes no generation calls.

From the repository root with Python 3.11, local Chrome and fresh output paths, run

~~~sh
python -m pip install -r ui-material-forge/scripts/requirements.txt playwright
python ui-forge-art-direction/scripts/build_prompts.py ui-forge-art-direction/tideglass.json --mode kit
python tide/kit/rebuild.py ui-material-forge/scripts tide-rebuilt --chrome
python ui-material-forge/scripts/verify_reuse.py tide-rebuilt/check --three button --nine panel --chrome --require-compact
~~~

The [rebuild script](tide/kit/rebuild.py) is specific to the measured sheet. The [recipe](tide/kit/recipe.json) tests two sizes for each shared surface. The five playable layouts are in [the browser app](tide/app.js). See the [kit guide](tide/kit/README.md) for offline options. Packing results do not measure frame rate or total GPU use.

## 한국어 안내

**AI 시안의 완성도를 살려, 게임 전체에서 다시 쓸 수 있는 UI를 만듭니다.** [시안과 실제 상점](https://eulji-lab.github.io/ui-material-forge/?lang=ko)을 비교하고, [다섯 화면 편집기](https://eulji-lab.github.io/ui-material-forge/tide/?lang=ko)에서 공용 부품을 바꿔 보세요.

Tideglass는 같은 아트 방향으로 시안과 부품 원화를 따로 생성한 예제입니다. 금장과 광택, 아이템의 개성은 유지하면서 문구와 가격은 게임 안에서 바꿀 수 있게 분리했습니다. 가려진 영역은 깨끗한 원화가 필요하고 고정할 경계와 배치는 사람이 검토합니다. [스킬 두 종](forge-skills.zip)을 함께 설치하면 시안 설계부터 아틀라스 조립과 검증까지 이어갈 수 있습니다.



## More examples

[Moonrail button editor](https://eulji-lab.github.io/ui-material-forge/#bench) · [Sprite atlas](https://eulji-lab.github.io/ui-material-forge/#atlas) · [Layout comparisons](https://eulji-lab.github.io/ui-material-forge/#examples)

- **[Rim tracing](https://eulji-lab.github.io/ui-material-forge/curve/)** — Drag progress from 5% to 16% and watch the two notches. Change the width to see how distance along the outline differs from box projection. Requires WebGL 2.
- **[Moonrail](https://eulji-lab.github.io/ui-material-forge/moonrail/)** — Explore the station and open the album. Compare both views with the shared sprite sheet. [Download the web game](moonrail.zip).
- **Candy and Orbit** — Each kit uses six measured parts. Compare the portrait and landscape layouts with their packed sheets. Open the recipes for crop coordinates, slice insets and scene placement.

| Kit | Reference layout | Second layout | Atlas |
| --- | --- | --- | --- |
| Moonrail | ![Moonrail station](cases/moonrail/reference.png) | ![Moonrail album](cases/moonrail/detail.png) | ![Moonrail sprites](moonrail/assets/atlas.png) |
| [Candy](cases/candy/recipe.json) | ![Candy reference](cases/candy/reference.png) | ![Candy detail](cases/candy/detail.png) | ![Candy sprites](cases/candy/atlas.png) |
| [Orbit](cases/orbit/recipe.json) | ![Orbit reference](cases/orbit/reference.png) | ![Orbit detail](cases/orbit/detail.png) | ![Orbit sprites](cases/orbit/atlas.png) |

Compare the [Candy source](cases/candy/source.png) and [Orbit source](cases/orbit/source.png) with the reference renders above. The [Candy report](cases/candy/report.json) and [Orbit report](cases/orbit/report.json) include pixel differences and atlas dimensions. Atlas size alone does not predict draw calls or frame time.

## Run the skill locally

Extract [ui-material-forge.zip](ui-material-forge.zip) into your agent's skills directory, preserving the enclosing `ui-material-forge` folder. To run the example independently, open that folder with a Python 3.11 virtual environment active. Use fresh output directories.

```sh
python -m pip install -r scripts/requirements.txt
python scripts/forge.py build example/spec.json --out trial-run
python scripts/forge.py replay trial-run/bundle --out replay-run
```

For the optional browser check, install Google Chrome locally, run `python -m pip install playwright==1.62.0`, then run `python scripts/forge.py build example/spec.json --out chrome-run --chrome`. See the [runner guide](ui-material-forge/references/runner.md) and [material guide](ui-material-forge/references/materials.md) in Korean.

## Beta limits

Automatic region detection works best on isolated parts with clean backgrounds. Overlaps and hidden edges may need hand-measured crops or restored layers. Review fixed corners at multiple sizes. Base replay omits live text and material effects. Verify input, visual quality and performance separately in the target runtime.

## License

The code, documentation and original generated example artwork are available under the [MIT License](LICENSE). The bundled Gowun Batang and Nanum Gothic fonts retain their own SIL Open Font License terms. Keep the [Gowun Batang notice](moonrail/fonts/GowunBatang-OFL.txt) and [Nanum Gothic notice](moonrail/fonts/NanumGothic-OFL.txt) with redistributed fonts. See [font sources and checksums](moonrail/fonts/SOURCES.md).
