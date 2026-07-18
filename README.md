# Crux — meet the agent at the tool boundary

Coding agents are capable of using retrieval tools. They often do not reach for
them when a familiar one-shot shell command is available. Crux tests a different
shape: let the agent keep its habit, then insert compact, falsifiable evidence at
the familiar tool boundary.

This Build Week repo contains:

- a funny, interactive, curated summary of one recorded OpenCode pair;
- a real matched Harbor run on a pinned large public codebase;
- a local Qwen/Ollama comparison that tests whether evidence changes a weaker
  model's cross-layer reading;
- portable, sanitized replay fixtures and a compressed build log of human steer
  plus Codex project management.
- an OpenCode plugin and SDK runner that intercepts ordinary Bash or built-in
  grep calls without requiring the model to select a new retrieval tool.

## Show the demo

```bash
npm install
npm run dev
```

Open the printed local URL, play the six-moment summary, inspect the fossil
receipt, then reveal the build log.

## Verify it

```bash
npm run build
python3 -m unittest discover -s tests -v
git diff --check
```

Run an isolated OpenCode condition with:

```bash
npm run bench:opencode -- \
  --condition native \
  --directory /path/to/ofbiz-framework \
  --revision 2bc6eefafc91857d2de72c968e1b197790f5451d \
  --prompt bench/prompts/ofbiz-cancel.md \
  --output runs/opencode/example.json
```

Set `--condition crux` to enable the project-local boundary plugin. Each run
starts its own server, verifies the checkout revision, and refuses to overwrite
an existing typed session capture. A Crux run additionally needs the documented
`.opencode/plugins/crux.js` overlay and retrieval environment from `HARNESS.md`.

The matched OFBiz artifacts live in `demo/fixtures/ofbiz-codex-pair/`. Both
5.6 Sol answers were independently scored correct and citation-supported. The
FTS-enriched answer won narrowly on completeness but used 30 tool calls and 451s
of agent time versus 23 calls and 293s native. This is not presented as a generic
accuracy win.

The current show pair is summarized in
`demo/fixtures/opencode-ofbiz-semantic-pair.json`: Luna Fast native used 51
tools in 166.3s; semantic-fast used 41 tools in 161.7s, with 14/14 eligible
greps enriched and no retrieval errors or fallback. An independent Terra-high
judge preferred the semantic answer's coverage while flagging one imprecise mechanism
explanation. One pair is not a causal benchmark.

The strongest difference is mechanically checkable offline: native anchored its
full-cancellation story on an unreferenced XPDL artifact, while Crux injected the
live `OrderChangeHelper.cancelOrder` entry point. Commands, source checksums, and
the exact pinned revision live in `demo/fixtures/ofbiz-judgment/receipts.json`.

## Retrieval provenance

Harbor “Crux on” runs in this repo use the small in-container FTS index. A
separate OpenCode run proved the host-only semantic path against the exact
pinned OFBiz revision: 41 ChunkHound/Voyage leads reached 14 built-in grep calls,
with no FTS fallback. It receives no credit for earlier Harbor FTS results. See
`PROVENANCE.md`, `HARNESS.md`, and `BUILD_LOG.md`.

The earlier prototype and a proprietary ERP-system investigation were genuine
prior work. Build Week's contribution is the generalized hypothesis, observable
harness, portable replay, and new experiments—not pretending the idea appeared
from an empty folder.
