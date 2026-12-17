---
name: ui-forge-art-direction
description: Design game UI mockups and matching sprite sheets for 3-slice, 9-slice and material reuse before generating artwork. 게임 UI 시안과 부품 원화를 처음부터 크기·재질 변경에 맞춰 설계할 때 사용한다.
---

# UI Forge Art Direction

**Success means the playable UI stands up beside the concept and remains reusable.** Freeze the target before judging a rebuild. Compare the complete live screen and enlarged details at matched dimensions. Check silhouette, material highlights, edge continuity, type, focal hierarchy and visual density again on a different layout. Name any loss and whether an element was extracted, regenerated or redesigned. Ask an independent reviewer to compare the two renders when available. A smaller atlas cannot compensate for a visibly weaker result.

**완성 기준은 시안과 견줄 만한 실제 화면과 재사용성이다.** 시안과 실제 렌더를 같은 크기로 나란히 보고, 확대 부품과 두 번째 화면에서도 실루엣·광택·테두리 연결·글자·시선 순서·밀도를 확인한다. 추출, 재생성, 재설계한 부분과 남은 차이를 나눠 기록한다. 가능하면 독립 검토를 거친다. 눈에 띄는 품질 손실이 있으면 최적화 이득과 관계없이 원화를 보완한다.

Choose the language of the task. Both sections describe the same workflow. The prompt builder runs locally with Python 3.11 and uses no generation API.

## English

**Plan the second use first.** Pick two real jobs for each shared part, such as a wide market action and a narrower inventory action. Specify actual display sizes, longest label, player decision and state cues. Keep the same shape language, bevel, light direction and palette across screens. Put distinctive detail where it survives resizing.

Start with [tideglass.json](tideglass.json). Replace its illustrative sizes and art direction. Each part names a design, a kind and a mapping from screen to target [width, height]. The optional material field describes a change to test *after* generation. Keep fixed ornaments proportional. Use separate ids for genuinely different silhouettes.

~~~sh
python scripts/build_prompts.py tideglass.json
python scripts/build_prompts.py tideglass.json --mode kit
python scripts/build_prompts.py tideglass.json --mode kit --only button
~~~

The default JSON holds a concept prompt per screen, a matching production sheet prompt and local review checks. Send only the needed prompt, using the authorized provider, budget and reference material. Respect any concept review checkpoint. For a concept-only request stop at the requested concept. For a shared kit use the chosen concept as the visual target and reuse the extracted art on the next screen. Additional concept prompts are optional composition studies. Avoid redrawing the same controls independently.

**Keep the surface editable.** Limit 3-slice decoration to the ends, 9-slice decoration to the corners. Keep uninterrupted contrasting rails and an opaque connected face. Put large patterns, crests, center icons, sparkles, labels and states on independent layers. A complex contour can use a fixed overlay if it would cross a stretch zone. Preserve the original style when deciding what to separate.

**Repair locally.** Request real alpha where supported. Otherwise add `--matte "#00FF00"` with a color absent from the art. Check actual alpha, fringe on light and dark, stray shadows and grid contamination. If an emblem hides the face, obtain a clean base and a separate emblem. If rails taper, noise breaks the mask or the provider merges pieces, isolate the failed part with `--only`, revise its design and measure the replacement again. Keep earlier candidates. Stop retries at the agreed limit or when the same fault recurs without a changed constraint.

**Verify the rendered result.** Measure new crops, fixed margins and hashes from the returned pixels. The brief is neither a crop manifest nor a build recipe. Author a measured recipe and screen layouts following the installed UI Material Forge runner. Keep live data and input in the runtime. Use the commands below from that companion skill's directory with your own paths and ids. The browser check needs Chrome and Playwright.

~~~sh
python scripts/forge.py build recipe.json --out trial-run --chrome
python scripts/verify_reuse.py trial-run --three button --nine panel --chrome
~~~

Inspect the shortest and longest real sizes, cap shapes, rail continuity and pattern spacing. Change face and rim separately, check that ornaments and transparency survive, then restore the default and compare. Check materials.json and slices.json. Slice resizing can work when storage compaction is rejected. Add `--require-compact` only to test adoption of that optimization. Report actual usage and any skipped roles or manual repairs. With no renderer, label art as a candidate.

## 한국어

**두 번째 화면의 쓰임부터 정한다.** 상점 구매와 수집품 장착처럼 역할이 다른 두 화면에서 같은 부품이 쓰일 실제 크기, 긴 문구, 플레이어가 구분해야 할 상태를 정한다. 빛의 방향과 금속 두께, 색조는 공유한다. 장식은 늘려도 형태가 유지되는 곳에 둔다.

[tideglass.json](tideglass.json)의 예시를 프로젝트에 맞춰 바꾼다. uses는 화면별 표시 크기 [너비, 높이], material은 생성 후 확인할 변경 사항이다. 위 첫 명령은 시안용 문장, 생산용 시트 문장, 검토 항목을 출력한다. 이미지 생성은 별도다. 허용된 모델·예산·참조 범위로 필요한 문장만 보내고 시안 검토 시점을 지킨다. 시안만 요청받으면 그 범위에서 마친다. 실제 게임의 다음 화면은 선택한 시안에 맞춘 공용 부품으로 조립한다.

**늘릴 부분과 바꿀 표면을 분리한다.** 3슬라이스의 양끝과 9슬라이스의 모서리에 세공을 모은다. 테두리 직선부는 굵기와 색을 유지하고, 중앙은 불투명하고 연결된 면으로 남긴다. 복잡한 무늬, 문장, 중앙 보석, 광택 효과, 문구와 상태는 독립 레이어로 둔다. 고정 장식의 종횡비는 유지한다.

**문제가 있는 부품만 다시 만든다.** 투명 배경이 어렵다면 원화에 없는 단색을 `--matte`로 지정한다. 실제 알파와 밝고 어두운 바탕의 색 번짐, 그림자, 체크무늬 잔상을 확인한다. 문장이 중앙을 가렸다면 빈 바탕과 장식을 각각 확보한다. 테두리가 휘거나 질감이 마스크를 끊거나 부품이 붙으면 해당 부품의 조건을 고쳐 `--mode kit --only button`처럼 따로 요청한다. 이전 후보는 보존한다. 허용 횟수에 닿거나 조건을 바꾸지 못한 채 같은 결함이 반복되면 중단한다.

**실제 조립으로 확인한다.** 생성된 픽셀에서 좌표·고정 여백·해시를 다시 측정한다. 위 브리프는 제작 계획이다. UI Material Forge 실행 가이드에 따라 별도 레시피와 화면 배치를 만들고 입력과 데이터 연결은 게임에서 처리한다. 위 두 번째 명령 묶음은 UI Material Forge 폴더에서 실제 경로와 부품 ID에 맞춰 실행한다. Chrome과 Playwright가 필요하다.

최소·최대 크기에서 양끝 형태, 테두리 연결과 무늬 간격을 살핀다. 표면과 테두리를 따로 바꿔 장식과 투명 영역을 확인한 뒤 원복한다. materials.json과 slices.json에서 재질 추출과 중앙 저장 크기 축소를 구분한다. 크기 변경이 가능해도 저장 최적화는 기각될 수 있다. 축소 채택까지 검증할 때만 `--require-compact`를 붙인다. 실제 쓰임과 제외·수동 보정 내역을 기록하고, 렌더링을 확인하지 못한 원화는 후보로 표시한다.
