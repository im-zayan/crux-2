# Crux — meet the agent at the tool boundary

Coding agents are capable of using retrieval tools. They often do not reach for
them when a familiar one-shot shell command is available. Crux tests a different
shape: let the agent keep its habit, then insert compact, falsifiable evidence at
the familiar tool boundary.

This Build Week repo contains:

- a funny, interactive side-by-side replay with explicit “illustrative” labels;
- a real matched Harbor run on a pinned large public codebase;
- a local Qwen/Ollama comparison that tests whether evidence changes a weaker
  model's cross-layer reading;
- portable, sanitized replay fixtures and a compressed build log of human steer
  plus Codex project management.

## Show the demo

```bash
npm install
npm run dev
```

Open the printed local URL, play the replay, then reveal the build log.

## Verify it

```bash
npm run build
python3 -m unittest discover -s tests -v
git diff --check
```

The matched OFBiz artifacts live in `demo/fixtures/ofbiz-codex-pair/`. Both
5.6 Sol answers were independently scored correct and citation-supported. The
FTS-enriched answer won narrowly on completeness but used 30 tool calls and 451s
of agent time versus 23 calls and 293s native. This is not presented as a generic
accuracy win.

## Retrieval provenance

Harbor “Crux on” runs in this repo use the small in-container FTS index. The
optional host-only semantic path reuses Zayan's pinned ChunkHound fork with local
Ollama embeddings; it is **not** connected to Harbor and receives no credit for
those benchmark results. See `PROVENANCE.md`, `HARNESS.md`, and `BUILD_LOG.md`.

The earlier prototype and a proprietary ERP-system investigation were genuine
prior work. Build Week's contribution is the generalized hypothesis, observable
harness, portable replay, and new experiments—not pretending the idea appeared
from an empty folder.
