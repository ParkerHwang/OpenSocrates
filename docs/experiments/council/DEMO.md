# Council · Two-ballot demo

**Fictional ballots. No AI calls, sign-in, or upload.** Both provider labels are
illustrative; they do not identify who generated these hand-written votes.
[한국어](DEMO.ko.md)

Suppose you're about to announce a museum exhibit. Two reviewers say the link is
public and quote the same line: “The link only works on the museum's internal
network.” The votes match and the quote is real **within the fictional source**.
The quote does not support the claim.

| Claim | Votes | What Council reports |
| --- | --- | --- |
| Anyone can open the link | 2 agree | Quotes match; support unverified. One distinct source, not two. |
| The exhibit is ready to announce | 1 agree, 1 disagree | Split. |
| A weekend guide was booked | 1 disagree, 1 missing | Insufficient quorum. No panel verdict. |

The first example deliberately contradicts the claim. A human can see that.
The current comparator checks whether a quote appears in the supplied source;
it does **not** decide whether the quote proves or contradicts the claim.

Want to inspect the actual JSON? In a checkout containing this preview, run the
offline comparator with the [included fictional ballot packet](two-seat-demo.json).
Once development dependencies are available, run:

```sh
printf '%s\n' 'Fictional ballots · no AI calls'
uv run --locked --offline opensocrates council < docs/experiments/council/two-seat-demo.json
```

Feedback: in [the Council preview issue](https://github.com/ParkerHwang/OpenSocrates/issues/172),
tell us what you'd check next based on this result, or share a fictional case
where this layout would hide the important disagreement. Don't paste private
sources or real transcripts.

This is not an installer, a live preview, or part of the stable release. It does
not verify model authorship, independence, or semantic support. Live account
connection and a downloaded clean-Mac install are separate work.
