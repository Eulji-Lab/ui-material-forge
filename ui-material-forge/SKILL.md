---
name: ui-material-forge
description: Build reusable game UI from concept art, plan 3/9-slice parts and adjustable materials, pack atlases and verify layouts across screens. 게임 UI 시안 설계·재조립 및 재사용 검증.
---

# UI Material Forge

Aim for a playable screen that looks as carefully finished as the original concept, with components that hold up in a second layout. Show the reference beside the live result. Name what was cropped, regenerated or redesigned.

Use the game's approved artwork, tools, budget and review checkpoints. Stay within the requested scope. Generating new images, sending references to a provider and publishing results each require appropriate authorization.

- For new concepts, plan a usable [art direction and parts sheet](references/art-direction.md) before generating. If available, use the optional `ui-forge-art-direction` skill to prepare prompts. For existing artwork, measure the supplied pixels first.
- For a second screen, decide [what to share and how to signal state](references/reuse-and-state.md). Keep labels, prices, item icons and live state editable.
- For a playable build, follow [concept to engine](references/concept-to-engine.md). It includes the CLI, a second layout, engineering checks and the boundary between a replay and an interactive screen.

## 한국어 안내

새 원화는 [시안과 부품 설계](references/art-direction.md)를 먼저 정하고, 설치되어 있다면 `ui-forge-art-direction`으로 생성 지시문을 준비한다. [공용 부품과 상태](references/reuse-and-state.md), [엔진 연동 및 검증](references/concept-to-engine.md)은 작업에 맞게 참고한다.

게임의 대표 시안과 기존 리소스를 먼저 확인한다. 글자·아이콘·가격·상태는 교체 가능한 슬롯으로 보존한다. 프로젝트의 승인 절차와 사용자가 지정한 도구를 따른다. 생성과 외부 전송 권한을 임의로 확대하지 않는다.

[실행 가이드](references/runner.md)에 따라 부품을 측정하고 원본과 조립본을 같은 크기로 비교한다. 가림이 있는 그림은 복원 레이어를 사용하고, 시안 전체를 화면 배경으로 사용해 조립 검사를 대체하지 않는다. 화면 크기가 달라져도 고정할 장식과 여백을 측정해 insets를 작성한다.

[영역별 재질](references/materials.md)에서 그라데이션과 반복 질감, 곡선을 따라 이어지는 효과를 선택한다. 기본 아틀라스와 재질 후보의 추가 비용을 따로 보고한다. 원본 픽셀 보존이 필요할 때는 --lossless를 지정한다.

설치 폴더에서 Python 3.11과 scripts/requirements.txt 환경을 준비한 뒤 아래 명령으로 포함된 합성 예제를 검사할 수 있다. --chrome은 로컬 Chrome과 Playwright가 필요하다. 예제 출력은 새 폴더에 만든다.

~~~sh
python scripts/forge.py build example/spec.json --out trial-run --chrome
python scripts/forge.py replay trial-run/bundle --out replay-run
~~~

기본 재생 결과는 텍스트와 재질을 합성하기 전 상태다. 화면 구현은 실행 환경에서 상태 전환과 실제 입력도 확인한다. 자동 검사와 시각 승인, 배포 여부를 구분한다.
