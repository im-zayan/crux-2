# Blind repository-answer review

You are a fresh reviewer with no prior context about this project. Everything you need is in this prompt and the local checkout. Do not assume anything about how these answers were produced.

Two anonymous answers to the same repository question are below, labeled A and B in randomized order. The repository checkout is at:

- Path: {{CHECKOUT}}
- Pinned revision: {{REVISION}}

Judge material correctness, completeness, citation support, and whether direct effects are distinguished from indirect mechanisms (callbacks, event rules, declarative service definitions). Ignore writing style.

You MUST spot-check the decisive disagreements against the checkout before deciding. Cite the exact files and lines you verified. If you cannot verify a decisive claim, say so rather than guessing.

Return, in this order:

1. **Winner:** A, B, or Tie.
2. **Confidence:** low, medium, or high.
3. **Decisive checks:** the specific claims you verified against the checkout, with file:line evidence, and what you found.
4. **The three most material differences** between the answers.
5. **Unsupported or suspicious claims** in either answer.
6. **The tell:** one of these answers was produced by an agent whose ordinary searches were silently enriched with retrieval evidence at the tool boundary; the other used native tools only. State which you believe was assisted, and what specifically in the answer suggests it. If you see no tell, say so — that is also a finding.

## Question

{{QUESTION}}

## Answer A

{{ANSWER_A}}

## Answer B

{{ANSWER_B}}
