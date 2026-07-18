# Live-demo yap track

The video carries only a low score. Talk over it; do not wait for every card.
This is intentionally conversational rather than submission-voiceover polished.

**0:00 — confession**

Okay, so here’s the bit. This is Luna Fast. Luna spelunks legacy code for a
living, which is already a cry for help.

**0:06 — the question**

We ask what actually happens when an order is cancelled. The business logic is
spread across Java, XML, Groovy, and MiniLang, because apparently one language
would have been cowardice.

**0:12 — the grep**

The agent does what agents do: Bash, my beloved. It greps. Crux does not ask it
to read a tool manual or develop a new personality. The grep is already the
agent accidentally telling us what it wants to know, so Crux quietly slips five
semantic leads underneath the normal result.

**0:20 — the fossil**

Without that context, native finds this extremely official-looking XPDL
workflow and writes a coherent cancellation story around it. Tiny issue: zero
references, no registered workflow engine, even the local mapping is commented
out. My guy confidently documented a museum exhibit.

**0:29 — live code**

The first injected lead is `OrderChangeHelper`, line 118. Checkout calls it. It
directly changes status, cancels reservations, and releases payments. Same
model, same question, same grep—one lane finds lore; one finds executable code.

**0:47 — the self-own**

Fourteen greps got forty-one leads with zero silent fallbacks. Ask the agent
what clever retrieval strategy it used and spiritually the answer is: “yeah
idk, I just reached for Bash.” Correct. Bash did not get smarter. The context
did. And the agent took the credit, which honestly feels very on-brand.

**1:09 — thesis**

This is not “our model wins.” It is one matched pair at one pinned checkout,
with receipts. The point is behavioral: better tools can exist, prompts can beg,
and the agent will still just grep. So stop waiting for it to become a different
person. Shape the environment around what it already does.

**1:25 — close**

Crux: better path selection, not magic. Built in one afternoon by Codex, a
bored human, and an honestly concerning number of other Codex tasks. This may
be a product. It may be a governance incident.
