# Logic Pro Computer Use

A Korean-language Codex skill for Logic Pro on macOS, with local tools for MIDI generation, loudness-matched A/B comparisons, and master checks.

**Logic Pro의 한국어 화면을 읽고, 편집 가능한 MIDI를 만들고, 바운스한 파일을 비교하는 Codex 스킬**입니다. Logic 조작에는 Computer Use를 사용합니다. 파일 분석과 MIDI 생성은 Logic을 열지 않고도 실행할 수 있습니다.

> **첫 요청 예시**
>
> `$logic-pro-producer 현재 프로젝트를 변경하지 말고, 보이는 트랙과 Stereo Out의 플러그인 순서, 바이패스 상태를 정리해 줘. 확인할 수 없는 값도 표시해 줘.`

## 어떤 작업을 할 수 있나요?

| 작업 | 동작 |
|---|---|
| [세션 점검](skills/logic-pro-producer/references/logic-computer-use.md) | 같은 이름의 트랙을 번호와 채널로 구분하고 페이더의 dB 표시와 인서트 상태를 확인합니다. |
| [BlackHole 재생음 청취](skills/logic-pro-producer/references/blackhole.md) | Logic의 출력을 짧게 듣고 벌스 전환과 훅을 비교합니다. 최종 파일은 Logic에서 바운스해 전곡을 검수합니다. |
| [작곡](skills/logic-pro-producer/references/composition.md) · [편곡](skills/logic-pro-producer/references/arrangement.md) | JSON 악보를 파트별로 편집할 수 있는 타입 1 MIDI로 변환합니다. |
| [악기 선택](skills/logic-pro-producer/references/sound-design.md) · [보컬](skills/logic-pro-producer/references/vocal-production.md) | 설치된 AUv2 후보를 살피고 튜닝, 리드와 더블, 공간계 처리 순서를 정합니다. |
| [믹스 비교](skills/logic-pro-producer/references/mixing.md) | 두 음원의 구간을 지정해 음량과 대역 분포를 비교하고 음량을 맞춘 WAV 사본을 만듭니다. |
| [마스터 검수](skills/logic-pro-producer/references/mastering.md) | LUFS-I, 트루 피크, 샘플레이트, 채널, 파일 형식과 길이를 지정한 조건에 맞춰 검사합니다. |

## 설치

이 저장소를 내려받아 루트 폴더에서 실행하세요. macOS에서 화면을 조작하려면 Logic Pro와 Computer Use를 사용할 수 있는 Codex가 필요합니다. 별도 Logic MCP 서버는 필요하지 않습니다.

로컬 도구에는 Python 3.11 이상과 FFmpeg가 필요합니다. Homebrew를 사용한다면 필요한 경우 `brew install python@3.11 ffmpeg`로 준비할 수 있습니다.

```sh
S="skills/logic-pro-producer"
VENV="$HOME/.local/share/logic-pro-computer-use/venv"
python3.11 -m venv "$VENV"
"$VENV/bin/python" -m pip install -r "$S/requirements.txt"
"$VENV/bin/python" "$S/scripts/inventory.py"
```

다음 명령은 Codex의 사용자 스킬 폴더에 복사합니다. 같은 이름의 스킬이 이미 있으면 기존 파일을 유지합니다.

```sh
DEST="${CODEX_HOME:-$HOME/.codex}/skills/logic-pro-producer"
if [ -e "$DEST" ] || [ -L "$DEST" ]; then
  echo "같은 이름의 스킬이 있습니다. 복사를 건너뜁니다."
else
  mkdir -p "$(dirname "$DEST")" && cp -R skills/logic-pro-producer "$DEST"
fi
```

새 Codex 대화에서 `$logic-pro-producer`를 호출하세요. 실행 전에 [스킬 지침](skills/logic-pro-producer/SKILL.md)을 검토할 수 있습니다. 악보와 파일 도구는 아래처럼 독립적으로도 실행할 수 있습니다.

## Logic에서 믹스하고 BlackHole로 듣기

> `$logic-pro-producer Logic 출력을 BlackHole 2ch로 연결했어. 벌스에서 훅으로 넘어가는 부분을 들어 보고 사본에서 보컬의 거리감과 음량을 맞춰 줘. Logic 안에서 믹스와 마스터링을 마치고 최종 바운스도 확인해 줘.`

이 작업에는 BlackHole 2ch, AVFoundation을 지원하는 FFmpeg, 오디오 입력을 실제로 들을 수 있는 도구가 필요합니다. [청취 절차](skills/logic-pro-producer/references/blackhole.md)의 보조 스크립트는 사용자가 연결한 장치에서 짧은 임시 사본을 만듭니다. 장치가 없거나 이름이 모호하면 중단합니다. 기본 마이크를 사용하거나 시스템 출력을 바꾸지 않습니다.

믹스와 마스터링은 Logic의 리전, 믹서, Audio Units와 Stereo Out에서 진행합니다. BlackHole은 청취에만 사용합니다. 아래의 독립 파일 분석 도구는 별도 검수가 필요한 경우에 사용할 수 있습니다.

## 두 마디 MIDI로 시작하기

[예제 악보](skills/logic-pro-producer/assets/two-bars.json)는 96 BPM에 건반, 베이스, 드럼의 세 파트로 구성됩니다. 기존 파일을 덮어쓰지 않습니다.

```sh
PY="$HOME/.local/share/logic-pro-computer-use/venv/bin/python"
S="skills/logic-pro-producer"
"$PY" "$S/scripts/generate_midi.py" "$S/assets/two-bars.json" example.mid
```

## 바운스 파일 비교와 검수

아래 파일명과 납품 조건은 예시입니다. `--start`와 `--ref-start`는 초 단위이며 A/B 출력 폴더에는 새 이름을 사용합니다.

```sh
PY="$HOME/.local/share/logic-pro-computer-use/venv/bin/python"
S="skills/logic-pro-producer"
"$PY" "$S/scripts/analyze_audio.py" mix.wav
"$PY" "$S/scripts/compare_reference.py" mix.wav reference.wav \
  --start 32 --ref-start 45 --duration 12 --ab-dir out-ab
"$PY" "$S/scripts/verify_master.py" master.wav \
  --format WAV --subtype PCM_24 --rate 48000 --channels 2 --ceiling -1
```

`A_minus_B`는 믹스에서 레퍼런스 값을 뺀 값입니다. `matched`는 감상용 사본을 다시 측정했을 때 차이가 0.1 LU 이내인지 표시합니다. `verify_master.py`의 `passed_checks`는 실행한 수치 검사 결과입니다. 음악적 판단은 실제 청취로 확인하세요.

## 사용 범위와 개인정보

- 화면 조작 범위는 Logic 버전, 접근 권한, 언어, 플러그인에 따라 다릅니다. 중요한 편집을 처음 시도할 때는 사본에서 변경 전후의 값을 확인하세요.
- Python 도구는 로컬 파일을 처리합니다. Computer Use가 읽은 화면에는 미공개 곡명이나 파일 경로가 보일 수 있습니다. 결과 JSON과 스크린샷을 공유하기 전에 개인 정보를 확인하세요.
- 이 저장소에는 예제 악보와 합성 신호 기반 테스트가 들어 있습니다. 음악 프로젝트나 녹음 파일은 필요하지 않습니다.

## 테스트

```sh
"$HOME/.local/share/logic-pro-computer-use/venv/bin/python" -m unittest discover -s tests -v
```

테스트는 임시 폴더에서 실행되며 Logic의 열린 세션을 조작하지 않습니다.
