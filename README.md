# UI Material Forge · Public beta

[Open the playground](https://eulji-lab.github.io/ui-material-forge/) · [한국어 데모](https://eulji-lab.github.io/ui-material-forge/?lang=ko) · [Inspect the atlas](https://eulji-lab.github.io/ui-material-forge/#atlas) · [Browse examples](https://eulji-lab.github.io/ui-material-forge/#examples)

Resize a game button, change its texture, then inspect the pixels it uses. UI Material Forge turns measured artwork into reusable sprites, 3-slice and 9-slice regions, and separately adjustable material layers. The browser demo runs without installing the agent skill.

[![Interactive button and material editor](preview.png)](https://eulji-lab.github.io/ui-material-forge/)

## 한국어 안내

[데모](https://eulji-lab.github.io/ui-material-forge/?lang=ko)에서 버튼의 크기와 질감을 바꿔 보세요. [아틀라스](https://eulji-lab.github.io/ui-material-forge/?lang=ko#atlas)에서 원본 조각을 확인하고 [사례 모음](https://eulji-lab.github.io/ui-material-forge/?lang=ko#examples)에서 같은 부품으로 구성한 두 화면을 비교할 수 있습니다. [자유곡선 실험](https://eulji-lab.github.io/ui-material-forge/curve/?lang=ko)에서는 빛이 오목한 테두리를 통과하는 모습을, [달빛 우편열차](https://eulji-lab.github.io/ui-material-forge/moonrail/)에서는 실제 게임에서 화면이 전환되는 모습을 확인하세요.

[에이전트 스킬](ui-material-forge.zip)을 풀고 [설치 폴더의 안내](ui-material-forge/SKILL.md)에 따라 예제를 실행하세요. 자동 분해 결과는 초안입니다. 겹친 장식과 가려진 영역은 직접 확인하고, 크기를 바꾼 화면에서도 테두리와 글자 여백이 유지되는지 검토하세요.

## What to try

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
