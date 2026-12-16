# Council: 오프라인 개발자 프리뷰

소스 체크아웃에서 실행:

```sh
uv run --locked opensocrates council < docs/experiments/council/example.json
```

Codex, Claude, Gemini에서 서로의 답을 보지 않고 얻은 답변을 정해진 형식으로 입력.
이 오프라인 명령은 모델을 실행하거나 제공사에 데이터를 보내지 않음. 표준 입력에서 JSON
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
인용을 넣음. 두 모델이 같은 문서를 인용해도 출처는 하나. 출처 중복 제거는 입력한 ID 기준이며 URL 동일성은
판단하지 않음. 인용 원문 대조에는 유니코드 NFC를 적용하며 공백을 빼고
최소 8글자가 필요. 너무 짧은 인용, 없는 출처, 원문에 없는 인용은 구분. 응답이 없거나 기권한
곳이 있으면 실제 투표 참여자만을 기준으로 한 결과임을 표시. 제공사 이름과
답변의 독립성은 입력한 사람에게 달려 있으며 프로그램에서 인증하지 않음.

오프라인 명령은 제공사를 호출하지 않음. 두 모드 모두 근거가 주장을
뒷받침하는지 의미 판단을 하지 않으며 실제 인증 호출은 미검증. 동의한 모델 수는 사실 여부나
답변 품질 향상의 증거가 아님.

## 선택 기능: 제공사 API 프리뷰

같은 질문·주장 목록·출처 발췌문을 선택한 제공사에 병렬로 전송. 서로의
답변은 전달하지 않음. 입력 파일에는 `schema_version`, `question`,
`claims`, 선택 항목 `sources`를 포함하고, 오프라인 전용인 `answers`와
`unavailable`은 제외.

```sh
uv run --locked opensocrates council --live \
  --model "openai=$OPENAI_MODEL" --model "claude=$CLAUDE_MODEL" \
  --model "gemini=$GEMINI_MODEL" < packet.json
```

제공사를 두 곳 이상 선택하고 각 API가 지원하는 모델 ID를 직접 지정.
여기서 `openai`는 Codex CLI가 아니라 OpenAI API를 뜻함. 선택한 곳에
따라 환경 변수 `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY` 설정.
ChatGPT·Claude Code·Gemini 구독이나 CLI 로그인은 API 키를 대신하지 않음.
API 사용료는 별도로 발생할 수 있음. 키를 명령줄 인자로 넣지 말 것.
선택한 제공사 중 키가 있는 곳이 두 곳 미만이면 호출하지 않음.

질문과 발췌문을 받아도 되는 제공사만 선택. 도구 호출이 없는 생성 API를
사용하고 결과는 표준 출력으로 전달하며 대화 파일을 저장하지 않음.
제공사 자체의 데이터 처리·보관에는 각 서비스 약관 적용. 요청당 입력
128 KiB, 출력 토큰 요청 상한 3,072. 환경 변수에 설정된 프록시를 거치지
않고 HTTPS로 직접 연결. 답변은 검증 없이 전달하며, 다른 제공사라도
공통 학습 자료를 써서 같은 오류를 낼 수 있음. 시간 초과, 키 누락,
키 거부, 호출 한도, 응답 형식 오류는 반대 의견과 따로 표시하며 자동 재시도하지
않음. 인용문이 실제 주장을 뒷받침하는지는 판단하지 않음. 모의 응답으로
검증한 연동이며 실제 인증 호출은 검증하지 않음.

API 명세:
[OpenAI Responses](https://platform.openai.com/docs/api-reference/responses/create),
[Claude Messages](https://platform.claude.com/docs/en/api/messages/create),
[Gemini generateContent](https://ai.google.dev/api/generate-content).

두 곳 미만에서 답을 받으면 일부 결과를 출력한 뒤 종료 코드 3 반환.
요청마다 소켓 제한 시간 20초 적용, 응답을 읽는 사이에도 20초 경과 여부
확인. 전체 실행 시간이 반드시 20초 이내라는 뜻은 아님. 주장 목록은
직접 입력해야 하며 자유 형식 질문에서 자동으로 추출하지 않음.
