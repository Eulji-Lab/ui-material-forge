# 독립 실행기

설치된 스킬 디렉터리를 기준으로 아래 scripts 경로를 해석한다. 프로젝트 작업 디렉터리에서는 스크립트에 절대 경로를 쓴다. Python 3.11과 scripts/requirements.txt를 사용한다. --chrome은 추가로 playwright==1.62.0과 로컬 Google Chrome이 필요하다. 새 출력 경로를 사용한다.

~~~sh
python scripts/forge.py observe source.png --out draft.json --tolerance 12 --gap 3
python scripts/forge.py build draft.json --out candidate --chrome
python scripts/forge.py replay candidate/bundle --out offline
~~~

## 입력을 검토하는 법

observe는 투명 또는 균일한 가장자리에서 배경을 추정하고 빈 행·열로 나뉜 부품의 초안을 만든다. gap은 분할에 필요한 최소 빈 픽셀 수다. tolerance는 배경색과 허용할 채널별 차이다. 그림자가 잘리면 허용치를 낮추고 crop에 여백을 준 뒤 reference 노드도 맞춘다. 배경이 복잡하거나 부품이 겹치면 수동 측정한다. 분리 실패를 통짜 이미지로 대체하지 않는다.

- JSON에 schema 1, source 경로, 원본 파일 sha256, background RGBA 배열, tolerance, parts, scenes를 둔다. 파일 경로는 레시피 폴더 기준이다. input-snapshot.json은 기록용이며 편집과 재빌드에는 원래 레시피를 쓴다.
- parts의 각 값은 crop [x,y,폭,높이] 또는 별도로 복원한 RGBA 레이어의 file과 파일 sha256을 갖는다. insets는 null 또는 [좌,상,우,하]다. 한 축은 양쪽을 0으로 두면 다른 축으로 3분할한다. 늘리면 망가지는 문양은 폭을 유지하거나 장식으로 분리한다.
- scenes.reference는 원본 크기를 유지한다. 다른 화면은 새 키에 size [폭,높이], nodes와 bindings를 둔다. 노드는 고유 id, 부품 키 family, 화면 절대 rect, 그리기 순서 z로 정의한다. bindings의 id, parent 노드 ID, 부모 기준 rect, semantic, content_type은 런타임 교체용 정보다. 글자와 입력 처리는 엔진에서 연결한다.
- 투명 경계를 늘릴 때 흰 점이 생기면 해당 화면에 "render":{"part-2":{"soft_edge":true}}를 지정해 양선형 보간을 비교한다. 원본과 같은 크기뿐 아니라 확장 화면과 확대 배율도 확인한다.

## 3·9슬라이스 저장 최적화

기본 build는 insets를 명시한 부품만 대상으로 한다. 자동 감지는 경계 후보만 제시하며 고정할 모서리와 끝단은 원화에서 직접 잰다. 슬라이스가 없는 그림, 별도 조명이나 특수 변형이 있는 부품은 원본을 유지한다. soft_edge는 지원한다.

- 축소는 미세한 차이가 생기는 처리다. 승인본 해시 재현, 픽셀 아트 등에는 build 명령에 --lossless를 추가한다. 이 경우에도 무손실 패킹은 유지한다.
- 개별 부품의 compact를 false로 설정하면 원래 크기를 유지한다. 가운데에 글자, 로고, 보석, 촘촘한 패턴이 있는 부품은 분리하거나 이 옵션을 사용한다. 생략하면 기본 후보부터 시작해 오차가 클 때 중앙 크기를 두 배, 네 배로 늘려 본다.
- compact에 [가운데 폭,가운데 높이]를 지정하면 한 후보만 시험한다. 양의 정수는 저장 상한이며 null은 그 축을 유지한다. 가로 버튼 예시는 {"insets":[96,0,96,0],"compact":[48,null]}이다. 직접 지정해도 품질과 비용 검사를 거친다.
- slices.json의 parts별 selected는 개별 비교 통과 여부다. 최종 적용은 최상위 applied로 확인한다. 제안이 있으면 lossless와 proposal 아래에 각각 패킹 결과가 남는다. 원래 크기 및 실제 사용 크기의 1·1.5·2배에서 부품을 비교하고 RGBA8 메모리가 감소하며 PNG와 JSON 합계가 증가하지 않을 때만 적용한다. 배포 후보는 항상 최상위 bundle이다.
- Chrome의 패킹 전후 동일성은 선택한 부품을 기준으로 한다. 손실 축소 전후의 시각 일치는 별도로 비교한다. 실제로 사용할 최소·최대 크기와 밝고 어두운 배경에서 경계, 문자, 무늬와 광택을 살핀다.

## 산출물과 검증

기본 build는 사용할 수 있는 3·9슬라이스에서 [재질 후보](materials.md)도 찾는다. materials.json을 확인한다. --no-materials는 재질만 끄고 --lossless는 중앙 축소와 재질 추출 모두를 끈다. --chrome은 후보가 있을 때 별도 셰이더 검사도 실행한다. replay와 comparison.json의 원본 오차는 기본 그림 기준이다.

reference.png와 추가 화면 PNG는 배경 합성본, replay 폴더는 투명 레이어다. comparison.json의 채널 오차, 부품 사용처와 원본을 함께 검토한다. report.json은 기본 패킹 기록이다. bundle/trial.png와 trial.json을 한 세트로 보관한다. storage가 있으면 잘린 여백과 중복 별칭을 포함하므로 replay 방식으로 복원한다. 기본 배치보다 유리하고 재생 검사를 통과한 경우에만 최적화본을 선택한다.

1·1.5·2배 재조립과 --chrome의 WebGL 전후 비교는 서로 다른 검사다. Chrome 비교는 같은 장면의 패킹 변경 영향을 확인한다. 실제 게임의 글꼴·입력·마스크·성능은 통합한 뒤 따로 측정한다. 결과의 approved는 자동으로 true가 되지 않는다.

## 재사용 판정

두 화면 이상에서 크기가 달라지는 3슬라이스와 9슬라이스에 재질도 필요한 경우, 빌드 후 실제 부품 ID로 다음 검사를 실행한다.

~~~sh
python scripts/verify_reuse.py trial-run --three button --nine panel --chrome
~~~

--chrome은 해당 빌드에서 기록한 Chrome 검사와 재질 해시가 필요하다. --require-compact는 중앙 저장 폭 축소까지 채택해야 하는 실험에만 사용한다. 자동 통과는 시안과 견줄 만한 시각 완성도나 실제 게임 입력에 대한 승인이 아니다.
