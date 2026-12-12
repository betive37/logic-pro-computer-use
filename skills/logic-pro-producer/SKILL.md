---
name: logic-pro-producer
description: "Use for making music in Logic Pro on macOS through Computer Use, creating editable multitrack MIDI, reading a Korean Logic session, working with AU plug-ins, monitoring playback via BlackHole, comparing reference tracks, mixing vocals and instruments, mastering, and checking bounces. 로직 프로 작곡·편곡, 미디 생성, 블랙홀 재생음 청취, 보컬 튠과 믹싱, 마스터링, 레퍼런스 비교, 스템과 바운스 검수에 사용한다. 음악 이론만 묻는 경우에는 실행 도구가 필요하지 않다."
---

# Logic Pro Producer

사용자가 원하는 **음악적 변화와 결과물**을 먼저 정한다. 이미 정해진 장르, 레퍼런스, 남길 테이크와 편집 범위를 유지한다. 질문에는 답하고, 실행을 요청받으면 가능한 작업을 직접 수행하고 확인한다. 파일 분석만 필요할 때는 Logic을 열지 않는다.

## Logic에서 믹스와 마스터링 진행하기

1. 프로젝트 작업은 원본을 보존한 사본에서 녹음 리전, 트랙과 필요한 버스, Stereo Out 순으로 진행한다. 사용자가 지정한 가이드와 제외 트랙은 합산하지 않는다. 기존 플러그인을 무시하라는 요청에는 사본에서 기존 처리를 제거하거나 바이패스하고 새 체인을 설계한다.
2. [믹스와 계측](references/mixing.md)을 확인하고, 보컬이 있으면 [무음 편집과 튠](references/vocal-production.md)을 점검한다. 사용자의 선호와 설치 상태에 맞춰 [Logic 내장 이펙트와 서드파티 AU](references/sound-design.md)를 선택한다. 인서트, 센드, 페이더, 팬, 오토메이션은 수정할 수 있게 남긴다.
3. 사용자가 BlackHole 청취를 요청하거나 해당 프로젝트의 재생음을 듣도록 연결해 준 경우 [BlackHole 청취 절차](references/blackhole.md)를 따른다. 전환부와 훅을 듣고 Logic에서 수정한 뒤 같은 구간을 다시 듣는다.
4. 믹스를 확인한 뒤 [마스터링과 출력 검증](references/mastering.md)을 진행한다. 저장 전 활성 체인과 대표 설정, 라우팅, 솔로·음소거, 출력 형식, 곡의 양 끝을 다시 확인한다. 최종 Logic 바운스의 전곡 청취와 계측 결과를 구분한다.

Logic 전용 요청에서는 신호 처리, 계측, 납품 파일 생성을 모두 Logic에서 한다. Logic 안의 AU와 오프라인 바운스를 사용할 수 있다. 외부 캡처·형식 변환은 허용된 청취용 임시 사본에 한정한다. 가공한 스템이나 마스터 프린트를 재삽입해 작업을 대체하지 않는다. 편집기가 막히면 Logic의 컨트롤 보기나 믹서 등 다른 경로를 시도하고 확인하지 못한 설정은 명시한다.

## 필요한 부분만 읽기

- Logic 조작 또는 프로젝트 점검 → [한국어 화면과 Computer Use](references/logic-computer-use.md). 실행 중인 앱의 번들 ID로 판을 구분한다. 세션·컨트롤을 확인한 뒤 조작한다.
- 작곡, 코드, 탑라인, MIDI 생성 → [작곡과 MIDI](references/composition.md). 음악적 설계에는 `music-composition`이 설치돼 있다면 해당 가이드를 함께 활용한다.
- 곡 구조, 반주, 악기 분배, 드롭 및 전환 → [편곡](references/arrangement.md).
- 악기와 이펙트 선택, 버전 확인 → [악기와 이펙트 선택](references/sound-design.md).
- 튠, 더블, 애드리브, 치찰음 → [보컬 프로덕션](references/vocal-production.md).
- 믹싱, 저역 충돌, 스템, 레퍼런스, 음량을 맞춘 비교본 → [믹스와 계측](references/mixing.md).
- Stereo Out, 마스터링, 바운스, 납품 규격 → [마스터링과 출력 검증](references/mastering.md).

## 실행 원칙

1. 대상이 현재 프로젝트라면 열려 있는 창, 곡, 재생·녹음 상태, 선택 항목을 먼저 읽는다. 변경 없는 점검 요청에서는 선택·재생·창 배치도 바꾸지 않는다. 기존 프로젝트를 광범위하게 고칠 때는 사용자 지시에 맞춰 별도 사본이나 대체 프로젝트로 원본을 보존한다.
2. Logic UI 조작에는 Computer Use를 쓴다. 다른 앱에서 진행 중인 작업을 방해하지 않도록 앱 안에서 가능한 조작을 우선한다. MCP 추가 설치, 전역 단축키, 마우스 가로채기, 프로젝트 패키지 내부 편집은 이 스킬에 필요하지 않다.
3. 변경 전후에 같은 트랙 번호·이름, 슬롯, 단위, 값을 다시 읽는다. 불일치하면 상태부터 재확인한다. 적용 여부가 모호한 토글이나 삽입을 반복하지 않는다. 변경할 수 없는 항목은 구분해서 남기고 독립적으로 가능한 작업을 진행한다.
4. 수치가 좋아도 원하는 소리인지 별도로 확인한다. 실제로 들은 소견, 화면에서 확인한 상태, 파일에서 측정한 결과, 추론을 구별한다. 재생 버튼을 눌렀다는 사실만으로 소리를 들었다고 하지 않는다.
5. 답변은 바뀐 내용, 원복 방법, 새 파일 위치, 핵심 검증 결과와 남은 한계 위주로 간결하게 쓴다. 미공개 음원과 인증 정보를 외부에 게시하지 않는다. 공유용 결과에서 개인 경로, 프로젝트명 등 식별 정보를 제거한다.

## 로컬 도구

아래 셸 예시에서 `S`는 이 스킬의 루트다. 배포 위치가 다르면 해당 디렉터리로 바꾼다. `PY`는 의존성이 설치된 Python 3.11 이상을 가리킨다. 다른 가상환경을 쓴다면 해당 경로로 바꾼다. 작업 파일은 프로젝트 패키지 밖의 사용자 작업 디렉터리에 둔다.

```sh
S="${CODEX_HOME:-$HOME/.codex}/skills/logic-pro-producer"
PY="$HOME/.local/share/logic-pro-computer-use/venv/bin/python"
"$PY" "$S/scripts/inventory.py" --filter "EQ"
```

`inventory.py`는 앱과 AUv2의 Info.plist, Python 라이브러리와 FFmpeg 경로만 점검한다. `--all`은 설치 후보 전체를 표시한다. Logic 플러그인 관리자에서의 승인이나 라이선스, 특정 에디터의 제어 가능 여부는 따로 확인한다. 파일 분석은 NumPy, SoundFile과 FFmpeg를, MIDI는 mido를 사용한다. 분석 결과 JSON에는 입력 파일 경로가 표시될 수 있으니 공유하기 전에 확인한다.
