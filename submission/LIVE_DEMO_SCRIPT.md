# Live-demo script

The 90-second submission cut ends at **Same brain. Better path. Not magic.**
The 100-second live cut adds the optional post-credit beat.

## Main cut

**0:00 — The problem**

Coding agents are great at reading code. They're bad at knowing *what* to read.
Give them semantic search, docs, instructions—they still reach for familiar,
one-shottable Bash. My beloved.

The first Crux ran on Claude Code hooks because Codex had none. Codex has hooks
now. The behavior didn't get the memo.

**0:20 — What Crux does**

So Crux stopped asking the agent to change. A grep pattern is already a tiny
confession: *this is what I'm trying to understand.* Let grep run; quietly slip
compact semantic evidence underneath.

That's it. That's “Crux on.”

**0:35 — The experiment**

Same model. Same question. Same pinned twenty-year-old repository. One difference.

The question: what actually happens when an order is cancelled?

**0:45 — Native**

Native finds an official-looking XPDL workflow and builds a confident,
fully-cited explanation around it.

Tiny problem. **Nothing executes that file.**

*[Pause for one full second.]*

Zero live references. No workflow engine. Even its local mapping is commented
out. My guy documented a museum exhibit.

**1:05 — Crux**

Rewind. Same model, question, and grep. Crux adds five leads underneath. Lead
one: `OrderChangeHelper`, line 118—the live path called from checkout. Changes
status. Cancels reservations. Releases payments. Directly.

**1:20 — The insight and close**

The agent never chose semantic search. Ask it what clever strategy it used and,
spiritually, the answer is: *“idk. i just reached for bash.”*

Exactly. Bash didn't get smarter. The context did.

One matched pair: a mechanism demo, not a benchmark. Legacy codebases punish bad
path selection; meaning is spread across Java, XML, config, and fields whose
names are lies.

**Same brain. Better path. Not magic.**

## Optional post-credit beat

One more thing. This demo was built today, mostly by Codex, steered by about
fifty text messages. Every claim you just saw survived an independent review by
a rival vendor's model. The build log—including the part where the *builder*
ignored a better tool and hand-rolled one—is in the repo.

*[Beat.]*

It reenacted the thesis. We kept the receipts.
