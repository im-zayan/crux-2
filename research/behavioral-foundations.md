# Behavioral foundations for the Crux demo

## Working thesis

The interesting failure is not that coding agents lack tools. It is that **making a tool available does not make selecting it likely**. Agents often follow a short, familiar trajectory—typically shell, grep, or an immediate answer—even when a specialized tool would produce better evidence. Crux changes the trajectory at a boundary the agent already chooses: it enriches a familiar action with relevant context, without requiring the model to discover and learn a novel interface first.

A defensible paper claim is:

> We hypothesize that model training and decoding create strong priors over familiar action trajectories. Tool availability alone often fails to overcome those priors. Contextual intervention at a tool boundary can steer the existing trajectory toward better evidence without asking the agent to adopt a new behavior first.

Call the observed effect **silent contextual steering** or **behavioral assimilation without explicit attribution**. “RLHF makes agents one-shot Bash” and “low-surprise evidence becomes unconscious” are useful hypotheses, but are not established causal results.

## What the literature supports

### 1. Tool invocation is a learned and fragile policy

Tool use is not an automatic consequence of exposing an API. Toolformer explicitly trains when to call which API, with what arguments, and how to use the result; it retains calls that reduce future-token loss. Its ordinary greedy decoder also called tools much less often than a decoder that promoted the API token among the top candidates. This gives Crux a precise information-theoretic foothold: useful tool output can reduce conditional uncertainty, while the *decision to obtain it* may still have low probability. It does **not** establish anything about model awareness. ([Schick et al., 2023](https://arxiv.org/abs/2302.04761))

Controlled studies now show that tool choice is highly sensitive to interface details. Small changes to descriptions can produce order-of-magnitude changes in use, and functionally equivalent tools attract biases based on naming, ordering, semantic alignment, and prior exposure. Unfamiliar schemas can even cause models to hallucinate more familiar tool names; adapting schemas to model familiarity improves selection without retraining. These results directly support a **familiar-action prior**, though not specifically a Bash or RLHF cause. ([Faghih et al., 2025](https://aclanthology.org/2025.emnlp-main.1060/); [Blankenstein et al., 2026](https://www.microsoft.com/en-us/research/publication/biasbusters-uncovering-and-mitigating-tool-selection-bias-in-large-language-models/); [Lee et al., 2026](https://aclanthology.org/2026.acl-long.948/))

Explicit selection stages help. TOOLVERIFIER reports that models struggle to use unseen tools from a few demonstrations and improves performance with contrastive self-verification; TECTON improves over greedy tool choice by generating candidates and then meta-reasoning over them. The implication is that “the tool is in the prompt” is weaker than “the harness changes action selection.” ([Mekala et al., 2024](https://aclanthology.org/2024.findings-emnlp.289/); [Alazraki & Rei, 2025](https://aclanthology.org/2025.findings-naacl.440/))

### 2. Strong capability can coexist with poor trajectory choice

OpenAI’s PaperBench reports that reasoning models, especially o1 in preliminary experiments, were prone to trying to finish a replication in one response, submitting large blocks of code, failing to read the whole paper, and ending early. OpenAI’s o1 system card separately reports that METR attributed roughly 70% of observed failures in one tailored evaluation to likely spurious failures, including incorrect use of provided tools; relatively small scaffold changes materially improved performance. These are unusually close primary-source observations of the proposed demo behavior. ([PaperBench, 2025](https://cdn.openai.com/papers/22265bac-3191-44e5-b057-7aaacd8e90cd/paperbench.pdf); [OpenAI o1 System Card, 2024](https://openai.com/index/openai-o1-system-card/))

SWE-agent also shows that changing the agent-computer interface while holding the underlying model fixed can materially improve software-engineering performance. Harness design is therefore part of capability expression, not merely packaging. ([Yang et al., 2024](https://papers.nips.cc/paper_files/paper/2024/hash/5a7c947568c1b1328ccc5230172e1e7c-Abstract-Conference.html))

### 3. Post-training is a plausible cause, not a demonstrated one

InstructGPT shows that behavior is shaped by supervised demonstrations, preference rankings, and PPO optimization; the authors also document task regressions and behaviors plausibly induced by labeler preferences. WebGPT goes further for an agentic setting: a browser policy is behavior-cloned from human browsing demonstrations and optimized using preferences. These establish that post-training trajectories can shape action policy. They do not reveal the training mixture of current coding agents or prove that RLHF specifically rewards one-shot shell solutions. “Post-training and decoding prior” is therefore safer than “RLHF defect.” ([Ouyang et al., 2022](https://arxiv.org/abs/2203.02155); [Nakano et al., 2021](https://arxiv.org/abs/2112.09332))

In-context demonstrations also steer behavior through distribution and format, not only explicit factual content. Min et al. found that label space, input distribution, and sequence format drove performance even when demonstration labels were randomized. This supports contextual steering without a verbal acknowledgement, but “semantic priming” should remain an analogy rather than a mechanistic claim. ([Min et al., 2022](https://arxiv.org/abs/2202.12837))

## The “precognition” intuition

The clean version is **low-surprise assimilation**:

> Relevant injected evidence can make the next useful action or conclusion more probable without making “I received new evidence” a probable sentence.

This is compatible with next-token prediction and Toolformer’s loss-reduction criterion. It may explain why an agent’s behavior changes while its retrospective story remains “I just used grep.” But token surprisal is not consciousness, attention is not awareness, and chain-of-thought or post-hoc self-report is not a reliable measurement of either. Treat this as the demo’s hypothesis, tested through behavioral counterfactuals rather than agent testimony.

## Why hooks still matter

Hooks solve a policy problem, not merely a missing platform feature. Both current harnesses can now intervene at lifecycle boundaries. Claude Code can add `additionalContext` that the model reads as a system reminder without a visible chat entry, and can rewrite tool inputs; Codex can intercept local tool calls, add model-visible context, or rewrite supported calls. This is exactly the experimental seam Crux needs. ([Claude Code hooks reference](https://code.claude.com/docs/en/hooks); [Codex hooks reference](https://learn.chatgpt.com/docs/hooks))

The trade-off is provenance. Hidden enrichment can silently improve behavior, but it can also silently introduce stale, incorrect, or adversarial instructions. Indirect prompt-injection research shows that retrieved/tool-returned text can redirect actions because LLM applications blur data and instructions. AgentDojo finds both benign task failures and nontrivial security failures in agents operating over untrusted tool data. The new Crux should therefore record every injected artifact, label its trust boundary, and offer a visible replay even if the live intervention is ambient. ([Greshake et al., 2023](https://arxiv.org/abs/2302.12173); [Debenedetti et al., 2024](https://arxiv.org/abs/2406.13352))

## Future controlled experiment and current visual metaphor

The four-condition design below is a future study, not the Build Week acceptance gate. The current sprint uses the lean native-versus-Crux matrix in `BENCHMARK_PLAN.md`; tool-available/mandated controls remain motivating follow-up work.

In a later controlled study, use the same model, prompt, codebase snapshot, seed set, and budget across four conditions:

1. Specialized tool available but unmentioned.
2. Specialized tool explicitly mandated.
3. Agent follows its normal Bash/search path; Crux silently enriches the boundary.
4. The identical enrichment is visibly labeled as retrieved evidence.

Measure tool choice, task success, turns/tokens, evidence coverage, unsupported claims, and source attribution. Run repeated seeds: a single transcript is theatre, while paired counterfactuals are evidence.

The funny side-by-side reveal is a synchronized replay. One lane shows the agent saying, “I just grepped it.” The other opens the boundary and shows the evidence Crux inserted immediately before its trajectory diverged. Visualize the probability-level story as a subway switch: the agent willingly enters the familiar **Bash** tunnel; Crux changes the track underneath it toward the relevant documents. Do not present hidden chain-of-thought as ground truth. Show observable calls, returned context, revisions, citations, and final claims.

## One-sentence positioning

> **Crux meets agents where their policy already goes, then bends the familiar trajectory toward the evidence they would not have chosen to retrieve.**
