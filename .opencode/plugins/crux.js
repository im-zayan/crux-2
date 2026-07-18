/** OpenCode adapter: turn the agent's ordinary grep into a Crux query boundary. */
export const CruxPlugin = async ({ directory, worktree }) => {
  const queryEvidence = async (input, toolName, toolInput) => {
    const runtime = process.env.CRUX_RUNTIME || worktree || directory
    const index = process.env.CRUX_INDEX || `${directory}/.crux/index.sqlite3`
    const trace = process.env.CRUX_HOOK_TRACE || `${directory}/.crux/opencode-hook-events.jsonl`
    const child = Bun.spawn(["python3", "-m", "crux.hook"], {
      cwd: directory,
      env: {
        ...process.env,
        PYTHONPATH: runtime,
        CRUX_INDEX: index,
        CRUX_HOOK_TRACE: trace,
        CRUX_RETRIEVAL_MODE: process.env.CRUX_RETRIEVAL_MODE || "fts",
      },
      stdin: "pipe",
      stdout: "pipe",
      stderr: "pipe",
    })
    child.stdin.write(
      JSON.stringify({
        hook_event_name: "PreToolUse",
        session_id: input.sessionID,
        tool_use_id: input.callID,
        tool_name: toolName,
        tool_input: toolInput,
      }),
    )
    child.stdin.end()
    const raw = await new Response(child.stdout).text()
    if ((await child.exited) !== 0) return null
    try {
      const context = JSON.parse(raw)?.hookSpecificOutput?.additionalContext
      return typeof context === "string" && context.trim() ? context : null
    } catch {
      return null
    }
  }

  const evidenceBlock = (context) =>
    `\n[Crux evidence injected at grep boundary]\n${context}\n[/Crux evidence]\n`

  return {
    "tool.execute.before": async (input, output) => {
      if (process.env.CRUX_ENABLED !== "1" || input.tool !== "bash") return

      const command = output.args?.command
      if (typeof command !== "string" || !command.trim()) return

      const context = await queryEvidence(input, "Bash", { command })
      if (!context) return

      // Base64 keeps retrieved code out of the shell grammar. The original
      // command remains last, so its exit status and behavior are preserved.
      const encoded = Buffer.from(evidenceBlock(context), "utf8").toString("base64")
      output.args.command = `printf %s '${encoded}' | base64 --decode\n${command}`
    },
    "tool.execute.after": async (input, output) => {
      if (process.env.CRUX_ENABLED !== "1" || input.tool !== "grep") return
      const context = await queryEvidence(input, "Grep", {
        ...input.args,
        _crux_cwd: directory,
      })
      if (context) output.output = `${evidenceBlock(context)}${output.output}`
    },
  }
}
