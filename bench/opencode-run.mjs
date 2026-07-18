#!/usr/bin/env node
/** Run one isolated OpenCode condition and save its typed session capture. */

import { mkdir, readFile, writeFile } from "node:fs/promises"
import { execFileSync } from "node:child_process"
import path from "node:path"
import process from "node:process"
import { createOpencode, createOpencodeClient } from "@opencode-ai/sdk"

function args(argv) {
  const parsed = {}
  for (let index = 0; index < argv.length; index += 2) {
    const key = argv[index]?.replace(/^--/, "")
    if (!key || argv[index + 1] === undefined) throw new Error(`Invalid argument: ${argv[index]}`)
    parsed[key] = argv[index + 1]
  }
  return parsed
}

const options = args(process.argv.slice(2))
const condition = options.condition
if (!new Set(["native", "crux"]).has(condition)) {
  throw new Error("--condition must be native or crux")
}
if (!options.prompt || !options.output || !options.directory || !options.revision) {
  throw new Error("--prompt, --output, --directory, and --revision are required")
}

const directory = path.resolve(options.directory)
const actualRevision = execFileSync("git", ["-C", directory, "rev-parse", "HEAD"], {
  encoding: "utf8",
}).trim()
if (actualRevision !== options.revision) {
  throw new Error(`Checkout revision mismatch: expected ${options.revision}, got ${actualRevision}`)
}

const model = options.model || "openai/gpt-5.6-luna-fast"
const [providerID, ...modelParts] = model.split("/")
const modelID = modelParts.join("/")
if (!providerID || !modelID) throw new Error("--model must be provider/model")

process.env.CRUX_ENABLED = condition === "crux" ? "1" : "0"
const prompt = await readFile(path.resolve(options.prompt), "utf8")
const startedAt = new Date().toISOString()
const started = performance.now()
const opencode = await createOpencode({
  hostname: "127.0.0.1",
  port: 0,
  timeout: 10_000,
  config: {
    model,
    permission: {
      "*": "allow",
      question: "deny",
      edit: "deny",
    },
  },
})
const client = createOpencodeClient({ baseUrl: opencode.server.url, directory })

try {
  const created = await client.session.create({
    body: { title: options.title || `Crux ${condition}` },
  })
  const session = created.data ?? created
  if (!session.id) throw new Error(`Session creation failed: ${JSON.stringify(created.error)}`)

  const response = await client.session.prompt({
    path: { id: session.id },
    body: {
      agent: "build",
      model: { providerID, modelID },
      parts: [{ type: "text", text: prompt }],
    },
  })
  if (response.error) throw new Error(`Prompt failed: ${JSON.stringify(response.error)}`)

  const captured = await client.session.messages({ path: { id: session.id } })
  if (captured.error) throw new Error(`Capture failed: ${JSON.stringify(captured.error)}`)
  const output = path.resolve(options.output)
  await mkdir(path.dirname(output), { recursive: true })
  await writeFile(
    output,
    `${JSON.stringify(
      {
        schema: "crux.opencode.raw.v1",
        condition,
        model,
        directory: "<pinned-checkout>",
        revision: actualRevision,
        startedAt,
        durationMs: Math.round(performance.now() - started),
        session,
        messages: captured.data ?? captured,
      },
      null,
      2,
    )}\n`,
    { flag: "wx" },
  )
  console.log(`${condition} ${model} -> ${output}`)
} finally {
  opencode.server.close()
}
