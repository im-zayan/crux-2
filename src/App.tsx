import { useEffect, useMemo, useState } from 'react'
import { AnimatePresence, motion, useReducedMotion } from 'motion/react'
import {
  ArrowCounterClockwise,
  CaretLeft,
  CaretRight,
  CheckCircle,
  Clock,
  Eye,
  FileCode,
  Info,
  Pause,
  Play,
  Sparkle,
  TerminalWindow,
  WarningCircle,
} from '@phosphor-icons/react'
import { buildLog, externalReview, lanes, task, type Lane, type ReplayEvent } from './replay-fixture'

const MAX_STEP = Math.max(...Object.values(lanes).map((lane) => lane.events.length)) - 1

function EventGlyph({ kind }: Pick<ReplayEvent, 'kind'>) {
  const props = { size: 17, weight: 'bold' as const, 'aria-hidden': true }
  if (kind === 'tool') return <TerminalWindow {...props} />
  if (kind === 'intervention') return <Sparkle {...props} />
  if (kind === 'answer') return <CheckCircle {...props} />
  if (kind === 'claim') return <WarningCircle {...props} />
  return <FileCode {...props} />
}

function EventCard({ event, active, lane }: { event: ReplayEvent; active: boolean; lane: Lane }) {
  const reducedMotion = useReducedMotion()
  return (
    <motion.article
      layout
      initial={reducedMotion ? false : { opacity: 0, y: 14 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.28 }}
      className={`event event-${event.kind} ${active ? 'event-active' : ''} ${lane === 'crux' && event.kind === 'intervention' ? 'event-crux' : ''}`}
    >
      <div className="event-stamp"><span>{event.at}</span><EventGlyph kind={event.kind} /></div>
      <div className="event-body">
        <h3>{event.title}</h3>
        <p>{event.detail}</p>
        {event.command && <pre><code>$ {event.command}</code></pre>}
        {event.evidence && (
          <div className="evidence-stack">
            <span className="evidence-label">Representative inserted evidence</span>
            {event.evidence.map((item) => (
              <div className="evidence" key={item.path}>
                <div><code>{item.path}</code><span>{item.lines}</span></div>
                <p>{item.quote}</p>
              </div>
            ))}
          </div>
        )}
      </div>
    </motion.article>
  )
}

function AgentLane({ lane, step }: { lane: Lane; step: number }) {
  const detail = lanes[lane]
  const visible = detail.events.slice(0, Math.min(step + 1, detail.events.length))
  const current = visible.at(-1)
  return (
    <section className={`lane lane-${lane}`} aria-label={detail.label}>
      <header className="lane-heading">
        <div>
          <span className="lane-kicker">{lane === 'baseline' ? 'Crux off' : 'Crux on'}</span>
          <h2>{detail.label}</h2>
          <p>{detail.note}</p>
        </div>
        <div className="lane-status"><span className="status-light" />{current?.at ?? 'ready'}</div>
      </header>
      <div className="event-feed">
        <AnimatePresence initial={false}>
          {visible.map((event, index) => <EventCard key={`${lane}-${index}`} event={event} active={index === visible.length - 1} lane={lane} />)}
        </AnimatePresence>
        {visible.length < detail.events.length && <div className="future-event">Awaiting the next observable action</div>}
      </div>
    </section>
  )
}

function App() {
  const [step, setStep] = useState(0)
  const [playing, setPlaying] = useState(false)
  const [reveal, setReveal] = useState(false)
  const reducedMotion = useReducedMotion()
  const next = () => setStep((value) => Math.min(MAX_STEP, value + 1))

  useEffect(() => {
    if (!playing || reducedMotion) return
    const timer = window.setInterval(() => {
      setStep((value) => {
        if (value >= MAX_STEP) {
          setPlaying(false)
          return value
        }
        return value + 1
      })
    }, 1600)
    return () => window.clearInterval(timer)
  }, [playing, reducedMotion])

  const progress = useMemo(() => Math.round((step / MAX_STEP) * 100), [step])

  return (
    <main>
      <div className="scanline" aria-hidden="true" />
      <nav className="topbar" aria-label="Crux navigation">
        <a className="mark" href="#top" aria-label="Crux replay"><span>crux</span><i /></a>
        <div className="topbar-meta"><span>Build Week experiment</span><span className="meta-divider" /><span>replay fixture 01</span></div>
      </nav>

      <header className="hero" id="top">
        <div className="hero-copy">
          <p className="eyebrow"><span />The capability-policy gap</p>
          <h1>I just reached<br />for <em>Bash.</em></h1>
          <p className="hero-deck">Two Luna Fast agents enter the same unfamiliar codebase. One boundary turns a habitual grep into the evidence the agent meant to find.</p>
        </div>
        <aside className="thesis-card">
          <Sparkle size={24} weight="fill" aria-hidden="true" />
          <p>Crux does not ask the agent to abandon its habits. It meets the habit at the boundary and changes what arrives next.</p>
          <span>Intent-conditioned search enrichment</span>
        </aside>
      </header>

      <section className="prompt-panel" aria-labelledby="prompt-title">
        <div className="prompt-label"><Info size={18} weight="bold" /> Shared task</div>
        <p id="prompt-title">{task}</p>
      </section>

      <aside className="qualification-note" aria-label="Replay and qualification note">
        <div><Info size={20} weight="fill" /></div>
        <p><strong>Curated from a recorded OpenCode pair.</strong> Same Luna Fast model, task, repository SHA, and native tools. One run per condition.</p>
        <p><span>Injection gate</span> Semantic: 14/14 eligible greps enriched, 41 leads, zero fallback or retrieval errors.</p>
      </aside>

      <section className="local-signal" aria-labelledby="local-signal-title">
        <div className="signal-heading">
          <p className="eyebrow"><span />The actual result</p>
          <h2 id="local-signal-title">Forcing more context did not make Codex better.</h2>
          <p>Same pinned repository. Same cancellation question. Three Codex capability levels, each run native and with Crux FTS. An independent reviewer checked the answers against the code.</p>
        </div>
        <div className="ladder" role="table" aria-label="Codex capability ladder results">
          <div className="ladder-row ladder-head" role="row">
            <span role="columnheader">Model</span><span role="columnheader">Native</span><span role="columnheader">Crux FTS</span><span role="columnheader">Read</span>
          </div>
          <div className="ladder-row" role="row">
            <strong role="cell">Sol · high</strong><span role="cell">23 tools · 293s</span><span role="cell">30 tools · 451s</span><em role="cell">Tie on rubric. FTS adds valid detail.</em>
          </div>
          <div className="ladder-row" role="row">
            <strong role="cell">Luna · low</strong><span role="cell">8 tools · 65s</span><span role="cell">9 tools · 101s</span><em role="cell">Native wins on citation precision.</em>
          </div>
          <div className="ladder-row" role="row">
            <strong role="cell">Spark · low</strong><span role="cell">80 tools · 136s</span><span role="cell">71 tools · 194s</span><em role="cell">Native wins on correctness.</em>
          </div>
        </div>
        <p className="signal-caveat">One task and one run per condition: sane hackathon evidence, not a model leaderboard. Times are agent execution; quality was judged from cited checked-out behavior.</p>
        <div className="frontier-result">
          <span>The semantic pair</span>
          <strong>Better coverage. Still imperfect.</strong>
          <p>Terra-high preferred the semantic answer because it found the direct cancellation orchestrator native missed, while also flagging one imprecise mechanism description. The run used 41 tools / 161.7s versus native at 51 / 166.3s; one pair is not causal proof.</p>
        </div>
      </section>

      <section className="replay" aria-label="Side-by-side agent replay">
        <div className="replay-head">
          <div><p className="eyebrow"><span />Trace-backed summary</p><h2>Same question. Six observable moments.</h2></div>
          <div className="metric-set" aria-label="Replay metrics">
            <span><Clock size={16} /> {progress}% replayed</span>
            <span><Eye size={16} /> no hidden reasoning</span>
          </div>
        </div>

        <div className="lanes"><AgentLane lane="baseline" step={step} /><AgentLane lane="crux" step={step} /></div>

        <div className="replay-controls">
          <button type="button" onClick={() => { setStep(0); setPlaying(false) }} className="icon-button" aria-label="Restart replay"><ArrowCounterClockwise size={20} /></button>
          <button type="button" onClick={() => setStep((value) => Math.max(0, value - 1))} className="icon-button" aria-label="Previous event" disabled={step === 0}><CaretLeft size={20} /></button>
          <button type="button" onClick={() => setPlaying((value) => !value)} className="play-button" aria-label={playing ? 'Pause replay' : 'Play replay'}>{playing ? <Pause size={18} weight="fill" /> : <Play size={18} weight="fill" />}{playing ? 'Pause' : 'Play replay'}</button>
          <button type="button" onClick={next} className="icon-button" aria-label="Next event" disabled={step === MAX_STEP}><CaretRight size={20} /></button>
          <span className="step-count">event {step + 1} / {MAX_STEP + 1}</span>
        </div>
      </section>

      <section className="verdict" aria-labelledby="verdict-title">
        <div className="verdict-head">
          <p className="eyebrow"><span />The receipt</p>
          <h2 id="verdict-title">In this run, native confidently documented a fossil.</h2>
          <p>The checkout is the authority. Fable’s 93–58 reviewer rubric appears below, attached to its caveats.</p>
        </div>
        <div className="lead-arrow">
          <span>Crux lead #1</span>
          <code>OrderChangeHelper.java:L118</code>
          <strong>↓ the live entry point native missed</strong>
        </div>
        <div className="receipt-grid">
          <article>
            <span>01 · fossil</span>
            <h3>The native answer anchors on XPDL.</h3>
            <p>Its full-cancellation story says the workflow directly calls the status services.</p>
            <code>orderProcessXPDL.xml:L349–377</code>
          </article>
          <article>
            <span>02 · dead end</span>
            <h3>Nothing live points back.</h3>
            <p>Repo-wide references outside the file: zero. The registered service-engine list contains no XPDL/workflow engine; even the local XPDL DTD mapping is commented out.</p>
            <code>serviceengine.xml:L47–61</code>
          </article>
          <article className="receipt-live">
            <span>03 · live path</span>
            <h3>The injected lead is executable code.</h3>
            <p><code>CheckOutHelper</code> calls <code>OrderChangeHelper.cancelOrder</code>, which directly changes status, cancels reservations, and releases payment authorizations.</p>
            <code>CheckOutHelper.java:L1261 → OrderChangeHelper.java:L116–136</code>
          </article>
        </div>
        <p className="verdict-caveat">Independent evidence review found the fossil; we reproduced the checks locally. The semantic answer still contained one imprecise mechanism description. Better path selection here, not magic.</p>
      </section>

      <section className="external-review" aria-labelledby="external-review-title">
        <header className="external-review-head">
          <div>
            <p className="eyebrow"><span />External review dossier</p>
            <div className="review-disclosures" aria-label="Review disclosures">
              <strong>Commissioned</strong><strong>Post-hoc</strong><strong>Non-blinded</strong>
            </div>
            <h2 id="external-review-title"><em>{externalReview.answerScores.semantic}</em> semantic.<br /><span>{externalReview.answerScores.native}</span> native.</h2>
            <p className="review-headline-summary"><strong>+{externalReview.answerScores.gap} points.</strong> Fable’s aggressive, repository-verified rubric penalized native for building the wrong causal model on dead code—not for fabricated citations. One pair; not a universal benchmark.</p>
          </div>
          <dl className="review-provenance">
            <div><dt>Reviewer</dt><dd>{externalReview.reviewer}</dd></div>
            <div><dt>Honest label</dt><dd>{externalReview.honestLabel}</dd></div>
            <div><dt>Method</dt><dd>{externalReview.method}</dd></div>
          </dl>
        </header>

        <section className="review-findings" aria-labelledby="review-findings-title">
          <div className="review-section-heading">
            <span>01 · Mechanical findings</span>
            <h3 id="review-findings-title">The decisive claims are rerunnable.</h3>
          </div>
          <ol>
            {externalReview.findings.map((finding) => (
              <li key={finding.title}>
                <h4>{finding.title}</h4>
                <p>{finding.detail}</p>
                <code>{finding.receipt}</code>
              </li>
            ))}
          </ol>
        </section>

        <section className="review-scorecard" aria-labelledby="review-scorecard-title">
          <div className="review-section-heading">
            <span>02 · Meta-experiment scorecard</span>
            <h3 id="review-scorecard-title">The review graded the whole build too.</h3>
          </div>
          <div className="review-score-grid">
            <div className="review-verdict">
              <span>Answer-pair verdict</span>
              <strong>{externalReview.verdict}</strong>
              <p>{externalReview.comparison}</p>
            </div>
            <div className="score-list" aria-label="External review scores">
              {externalReview.scores.map((item) => (
                <div key={item.label}>
                  <label htmlFor={`review-score-${item.label.replace(/\W+/g, '-').toLowerCase()}`}>{item.label}<strong>{item.score}</strong></label>
                  <meter id={`review-score-${item.label.replace(/\W+/g, '-').toLowerCase()}`} min="0" max="100" value={item.score}>{item.score} out of 100</meter>
                </div>
              ))}
            </div>
          </div>
        </section>

        <section className="review-integrity" aria-labelledby="review-integrity-title">
          <div className="review-section-heading">
            <span>03 · Process integrity</span>
            <h3 id="review-integrity-title">The machinery demonstrably bit.</h3>
          </div>
          <ul>
            {externalReview.integrity.map((item) => <li key={item}>{item}</li>)}
          </ul>
        </section>

        <div className="review-assessments">
          <section aria-labelledby="review-steering-title">
            <span>04 · Human steering</span>
            <h3 id="review-steering-title">High leverage is not autonomy.</h3>
            <p>{externalReview.steering}</p>
            <aside className="steering-tax">
              <strong>THE STEERING TAX</strong>
              <p>{externalReview.steeringTax}</p>
            </aside>
          </section>
          <section aria-labelledby="review-training-title">
            <span>05 · Training-harness squint</span>
            <h3 id="review-training-title">A real skeleton. The wrong scale.</h3>
            <p>{externalReview.trainingAssessment}</p>
          </section>
        </div>

        <aside className="review-limitations" aria-label="External review limitations">
          <strong>Limitations stay attached</strong>
          <p>{externalReview.limitations}</p>
        </aside>
      </section>

      <section className="reading" aria-labelledby="reading-title">
        <div><p className="eyebrow"><span />What changed</p><h2 id="reading-title">The grep became the interface.</h2></div>
        <p>The Crux lane reaches for the same shell command. Its pattern reveals the current hypothesis. Crux adds compact, falsifiable leads while preserving the original grep; on failure, nothing is injected.</p>
      </section>

      <section className="reveal" aria-labelledby="reveal-title">
        <div className="reveal-intro">
          <p className="eyebrow"><span />End reveal</p>
          <h2 id="reveal-title">The day built its own case.</h2>
          <p>Nineteen timed beats from a one-day sprint that turned a hunch born in a proprietary ERP system into a trace-backed live experiment, a replay-safe stage artifact, and a meta-experiment in AI-led execution. Times are BST: exact ranges come from recorded run and review artifacts; decision-only beats use bounded windows between them. Keep scrolling.</p>
          <button type="button" className="reveal-button" aria-expanded={reveal} aria-controls="build-log" onClick={() => setReveal((value) => !value)}>{reveal ? 'Hide build trace' : 'Reveal build trace'} <CaretRight size={17} /></button>
        </div>
        <AnimatePresence initial={false}>
          {reveal && (
            <motion.div id="build-log" className="build-log" initial={reducedMotion ? false : { opacity: 0, y: 18 }} animate={{ opacity: 1, y: 0 }} exit={reducedMotion ? undefined : { opacity: 0, y: 12 }}>
              {buildLog.map((entry, index) => (
                <article key={`${entry.actor}-${entry.title}`}>
                  <span className="build-log-number">{String(index + 1).padStart(2, '0')}</span>
                  <div className="build-log-copy">
                    <small><time>{entry.time}</time><span>{entry.actor}</span></small>
                    <h3>{entry.title}</h3>
                    <p className="build-log-detail">{entry.detail}</p>
                    <p className="build-log-consequence"><span>Visible consequence</span>{entry.consequence}</p>
                    <code>{entry.source}</code>
                  </div>
                </article>
              ))}
            </motion.div>
          )}
        </AnimatePresence>
      </section>

      <footer><span>Crux is a demo hypothesis, not a vendor leaderboard.</span><span>It will take the credit. Let it.</span></footer>
    </main>
  )
}

export default App
