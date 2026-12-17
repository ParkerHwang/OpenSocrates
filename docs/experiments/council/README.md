# Council: offline developer preview

[See the no-login two-ballot demo](DEMO.md). It uses fictional ballots, not live AI.

From a checkout containing this preview, run:

```sh
uv run --locked opensocrates council < docs/experiments/council/example.json
```

If you installed a candidate build from this checkout, run `opensocrates council`
with the same input. The example file lives in the checkout; the command is
not a promise that an existing stable installation includes the preview.

Supply structured answers collected independently from Codex, Claude, or Gemini.
This offline command does not run any model or send anything to a provider. It reads one
JSON object from stdin, prints one JSON report, and does not save a transcript.
Use only data you intend to send to your terminal output.

The input has `schema_version: "1"`, named `claims` and optional `sources`
(each with `id` and `text`), and `answers` (each with a distinct `provider`
and `votes`). A vote has a `claim_id`, a `verdict` of `agree`, `disagree`
or `abstain`, and optional `citations` with a `source_id` and verbatim `quote`.
The cap is 128 KiB (131,072 bytes) of UTF-8 stdin before JSON parsing,
including whitespace and escape sequences. For example, a Korean syllable such
as `한` takes three UTF-8 bytes when written literally but six ASCII bytes as
`\ud55c` on the wire. Malformed input exits with code 2; a valid report with
insufficient quorum still exits 0.

The optional `panel` lists two or three distinct provider labels from
`codex`, `claude`, and `gemini` (all three by default). An omitted label is
`not_selected`, not missing; an answer or failure for an unselected provider is
invalid. A provider that returns answers but leaves one claim unanswered remains
`responded` at the provider level and is missing only for that claim.

The optional `unavailable` map records `timed_out`, `not_signed_in`,
`not_installed`, `not_authorized`, `not_run`, `rate_limited`, or `failed` for selected
providers without answers. The report does not
guess why an absent provider did not respond.

An absent or abstaining provider is not a vote. At least two providers must
cast a substantive vote on a claim. The report separates agreement from
a quote actually appearing in the supplied source, and never treats that
match as proof that the source supports the claim. The example deliberately
contains a matched quote that contradicts the claim. Two models quoting
the same source do not supply two independent sources. Dedupe uses only supplied
source IDs, not URLs. Quote matching applies Unicode NFC and collapses each
run of whitespace (including line breaks) to one space on both sides. Word
boundaries stay intact; no fuzzy matching or punctuation changes. At least
eight non-whitespace characters are required. Short quotes, unknown sources and
absent quotes are reported separately. The report gives the
result among actual voters when others are absent or abstain. Provider names and
decision independence are caller-supplied, not authenticated.

`matched_by` lists agreeing providers with at least one quote found in a
supplied excerpt. Agreement is reported separately when none, some, or all
agreeing votes contain a matched quote. “All” means agreeing votes, not the
entire selected panel; the separate vote scope and missing/abstaining counts
show who did not participate. Every matched-quote status leaves support
unverified, even if all agreeing providers quote the same excerpt.

This preview does not authenticate providers, verify semantic support, or establish
improved answer quality. It does not connect to provider APIs or invoke native CLI tools.
