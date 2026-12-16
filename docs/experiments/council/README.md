# Council: offline developer preview

From a source checkout, run:

```sh
uv run --locked opensocrates council < docs/experiments/council/example.json
```

Supply structured answers collected independently from Codex, Claude, or Gemini.
This offline command does not run any model or send anything to a provider. It reads one
JSON object from stdin, prints one JSON report, and does not save a transcript.
Use only data you intend to send to your terminal output.

The input has `schema_version: "1"`, named `claims` and optional `sources`
(each with `id` and `text`), and `answers` (each with a distinct `provider`
and `votes`). A vote has a `claim_id`, a `verdict` of `agree`, `disagree`
or `abstain`, and optional `citations` with a `source_id` and verbatim `quote`.
Input is capped at 128 KiB. Malformed input exits with code 2.

The optional `unavailable` map records `timed_out`, `not_signed_in`,
`not_installed` or `failed` for providers without answers. The report does not
guess why an absent provider did not respond.

An absent or abstaining provider is not a vote. At least two providers must
cast a substantive vote on a claim. The report separates agreement from
a quote actually appearing in the supplied source, and never treats that
match as proof that the source supports the claim. The example deliberately
contains a matched quote that contradicts the claim. Two models quoting
the same source do not supply two independent sources. Dedupe uses only supplied
source IDs, not URLs. Quote matching uses Unicode NFC and requires at least
eight non-whitespace characters. Short quotes, unknown sources and absent
quotes are reported separately. The report gives the
result among actual voters when others are absent or abstain. Provider names and
decision independence are caller-supplied, not authenticated.

The offline command does not call providers. Semantic evidence review and
authenticated API qualification are not part of either preview mode. The number of agreeing models is not evidence
of truth or of a quality improvement.

## Optional provider API preview

Live mode sends the same question, predefined claims and supplied excerpts to
each selected provider in parallel, without sharing answers between providers.
To use it, supply a packet containing `schema_version`, `question`, `claims`
and optional `sources` (omit offline `answers` and `unavailable`), then run:

```sh
uv run --locked opensocrates council --live \
  --model "openai=$OPENAI_MODEL" --model "claude=$CLAUDE_MODEL" \
  --model "gemini=$GEMINI_MODEL" < packet.json
```

Choose at least two providers and explicitly set model IDs supported by their
APIs. In this mode `openai` means the OpenAI API, not the Codex CLI. Set
`OPENAI_API_KEY`, `ANTHROPIC_API_KEY` and/or `GEMINI_API_KEY` in the environment
before you run the command. These are provider API credentials: ChatGPT, Claude
Code, and Gemini subscriptions/CLI logins do not supply them. API requests can
incur separate charges. Never pass keys as command-line arguments. No request
is made if fewer than two selected providers have keys.

Only choose providers you intend to receive your question and excerpts. The
command uses tool-free generation endpoints and writes answers to stdout, not
a transcript file. Provider-side processing and retention are governed by the
services' terms. The 128 KiB packet and 3,072 requested output-token caps are
per request. HTTPS connects directly instead of using environment proxies.
Answers are returned as supplied, not verified; different providers can still
share training sources and correlated errors. Timeouts, missing credentials,
rejected credentials, rate limits and malformed replies are
reported separately from dissent; the report does not retry automatically. It
does not decide if a quoted passage supports a claim. This integration is
tested with simulated provider replies, not authenticated live calls.

API contracts: [OpenAI Responses](https://platform.openai.com/docs/api-reference/responses/create),
[Claude Messages](https://platform.claude.com/docs/en/api/messages/create),
[Gemini generateContent](https://ai.google.dev/api/generate-content).

Live mode exits with code 3 if fewer than two providers respond, while still
printing the partial report. Each request uses a 20-second socket timeout and
checks a 20-second target deadline between response reads; this isn't a hard
wall-clock deadline. Claims must be supplied by the caller; the preview does
not automatically derive claims from a free-form question.
