# Council: 오프라인 개발자 프리뷰

소스 체크아웃에서 실행:

```sh
uv run --locked opensocrates council < docs/experiments/council/example.json
```

Codex, Claude, Gemini에서 서로의 답을 보지 않고 얻은 답변을 정해진 형식으로 입력.
이 명령은 모델을 실행하거나 제공사에 데이터를 보내지 않음. 표준 입력에서 JSON
객체 하나를 받아 결과 하나를 출력하며 대화 기록은 저장하지 않음. 터미널에
출력해도 되는 데이터만 입력.

입력 항목: `schema_version: "1"`, 이름이 있는 `claims`, 선택 항목 `sources`
(각각 `id`와 `text`), 그리고 `answers` (중복 없는 `provider`와 `votes`).
각 표에는 `claim_id`, `agree`·`disagree`·`abstain` 중 하나인 `verdict`,
선택 항목 `citations`가 들어감. 각 인용에는 `source_id`와 원문 그대로의
`quote` 입력. 최대 입력 크기 128 KiB. 잘못된 입력에는 종료 코드 2 반환.

선택 항목 `unavailable`에 응답하지 못한 제공사와 사유 기록 가능:
`timed_out`, `not_signed_in`, `not_installed`, `failed`. 사유가 없으면
프로그램이 추측하지 않음.

응답이 없거나 기권한 제공사는 표에 포함하지 않음. 주장마다 두 곳 이상이
찬성 또는 반대해야 합의를 판단. 인용문이 원문에 있는지와 그 원문이
주장을 뒷받침하는지는 별개. 예시에는 실제 원문에 있지만 주장과 반대되는
인용을 넣음. 두 모델이 같은 문서를 인용해도 출처는 하나. 제공사 이름과
답변의 독립성은 입력한 사람에게 달려 있으며 프로그램에서 인증하지 않음.

자동 모델 호출, 근거가 주장을 뒷받침하는지에 대한 의미 판단, 실제 제공사
연동 검증은 이번 프리뷰에 포함되지 않음. 동의한 모델 수는 사실 여부나
답변 품질 향상의 증거가 아님.
