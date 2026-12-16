# Council: offline developer preview

From a source checkout, run:

```sh
uv run --locked opensocrates council < docs/experiments/council/example.json
```

Supply structured answers collected independently from Codex, Claude, or Gemini.
This command does not run any model or send anything to a provider. It reads one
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
the same source do not supply two independent sources. Provider names and
decision independence are caller-supplied, not authenticated.

Automatic fan-out, semantic evidence review and live provider qualification
are not part of this preview. The number of agreeing models is not evidence
of truth or of a quality improvement.
