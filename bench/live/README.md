# Live act: unforgeable question, blind cross-vendor judge

The live flourish for the demo. It is NOT part of the frozen replay path — if
anything here fails on stage, fall back to the recorded pair and the receipt
panel with nothing lost.

## The act

1. The audience picks a live question about the pinned OFBiz checkout.
2. Both lanes run it live: native and Crux-semantic, same model, same SHA.
3. A **fresh Fable instance** — zero project context, blinded, randomized A/B —
   judges both answers against the checkout with read-only tools, on screen.
4. The verdict is read aloud, then the sealed coin flip is revealed.

Why it lands: the audience chose the question seconds earlier, so nothing could
be pre-recorded; the judge is a different vendor's model that cannot know which
lane is which; and the judge must cite file:line evidence it verified live. The
final prompt item asks the judge to guess *which answer was enriched* and name
the tell — that guess, right or wrong, is the money moment.

## Honesty rules (say them on stage)

- The judge may return **Tie** or prefer native. That outcome ships too. The
  demo's brand is that the machinery bites; do not hedge it live.
- One live pair is an anecdote, not a benchmark. Say so.
- The session judge from the build day is disqualified — it has seen the runs.
  Only a fresh instance judges.

## Question bank (pre-vetted shape, audience picks/parametrizes)

Cross-layer lifecycle questions where vocabulary diverges from implementation
names — same shape as the cancellation question, unrehearsed content:

- What happens end to end when a return is accepted? (state, stock, refunds,
  accounting, notifications)
- What happens when a payment authorization expires or is declined after order
  approval?
- What happens when an order ships partially? (issuance, invoicing, status
  rollup)
- Who and what gets notified when an order is put on hold, and by which
  mechanism?

Vet for: answerable from the repo, spans Java + service XML + ECA layers,
requires direct-vs-indirect distinction. Avoid questions needing runtime or
seed-data-only knowledge.

## Run book

Prep (before the slot):

```bash
# 1. Checkout at the pinned revision (same as the recorded pair)
git -C <checkout> rev-parse HEAD   # must equal the pinned SHA
# 2. Semantic bridge up and healthy at that SHA; plugin lane smoke-tested
#    (same setup as the recorded semantic run — see BUILD_LOG "Semantic means semantic")
# 3. Rehearse once end-to-end with a bank question. Time it.
```

Live:

```bash
Q=runs/live/question.md            # write the audience's question here
mkdir -p runs/live && $EDITOR $Q

# Both lanes, exactly as the recorded pair was produced (parallel terminals):
node bench/opencode-run.mjs --prompt $Q --output runs/live/native.json \
  --directory <checkout> --revision <SHA>          # native lane
node bench/opencode-run.mjs --prompt $Q --output runs/live/semantic.json \
  --directory <checkout> --revision <SHA>          # crux lane (with plugin env)

# Extract the two final answers to markdown, then judge blind:
bench/live/blind-judge.sh judge runs/live/native-final.md \
  runs/live/semantic-final.md $Q <checkout> <SHA> runs/live/verdict-01

# After reading the verdict aloud:
bench/live/blind-judge.sh reveal runs/live/verdict-01
```

Outputs land under ignored `/runs/`, so nothing live touches the frozen demo.

## Timing script (~9 minutes)

- 0:00 take the question, start both lanes in the background
- 0:30–3:30 walk the replay + receipt panel while the lanes run
- 3:30 answers land; start the blind judge on screen (its live grepping of the
  checkout is watchable — leave the terminal up)
- 3:30–6:30 build-log reveal while the judge works
- 6:30 read the verdict; ask the audience to vote A/B first if time allows
- 7:00 reveal the coin flip; land the tell
- Fallback at any failure: recorded pair + receipt panel + digest.

## Blinding mechanics

`blind-judge.sh` coin-flips A/B from `/dev/urandom`, seals the mapping in
`mapping.json` (nobody on stage opens it until after the verdict), refuses to
run if the checkout is not at the pinned revision, and invokes
`claude -p --model claude-fable-5` with `--add-dir <checkout>` and read-only
tools (`Read`, `Grep`, `Glob`; `Bash`/`Write`/`Edit` disallowed). The judge
therefore cannot reach the network, this repo, or the run metadata — only the
question, the two blinded answers, and the checkout.
