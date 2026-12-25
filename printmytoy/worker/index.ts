import { designCard, socialPage } from './cards'
import { previewPath } from '../src/cards'
import { DurableObject } from 'cloudflare:workers'
import { McpServer } from '@modelcontextprotocol/sdk/server/mcp.js'
import { WebStandardStreamableHTTPServerTransport } from '@modelcontextprotocol/sdk/server/webStandardStreamableHttp.js'
import { z } from 'zod'
import { describe, surfaces, lenses } from '../src/shapes'
import { sites, sides, steps, caps, profiles, examples, maxThickness } from '../src/design'

interface Env {
  ASSETS: Fetcher
  ARMOR?: DurableObjectNamespace

  SESSIONS: DurableObjectNamespace<EditorRoom>
}
const part = z.enum(sites as [(typeof sites)[number], ...(typeof sites)[number][]])
const side = z.enum(sides)
const hex = z.string().regex(/^#[a-fA-F0-9]{6}$/)
const profile = z
  .array(z.number().int())
  .length(4)
  .describe('Wrist, middle, elbow diameters in mm, then roundness. Allowed values ' + JSON.stringify(steps))
const toolStack = z
  .object({
    cap: z.enum(caps),
    jet: z
      .object({
        profile: z.enum(profiles),
        width: z.number().min(20).max(30),
        bell: z.number().min(8).max(22),
        length: z.number().min(16).max(29),
      })
      .strict()
      .optional(),
    color: hex.optional().describe('Cap color, defaults to frame'),
    plugColor: hex
      .optional()
      .describe('Cannon or accelerator. Separate flat bell plug, defaults to visor color.'),
    rings: z
      .array(
        z
          .object({
            height: z.number().min(2).max(26),
            thickness: z.number().min(1.6).max(maxThickness(1)),
            flare: z.number().min(1.6).max(6).optional(),
            profile: z.enum(profiles),
            color: hex.optional(),
          })
          .strict()
      )
      .min(2)
      .max(5)
      .refine((rings) => rings[0]?.thickness <= maxThickness(0), 'Elbow thickness cannot exceed 3.4 mm'),
  })
  .strict()
const toolRules =
  'Forearm only. Replaces sleeve and hand. Elbow to wrist, total height 28 mm. First ring 19–26 mm, others 2–9 mm. Thickness 1.6–3.4 mm at the elbow and 1.6–6.7 mm on later rings. To match the collar width, use its flare (or thickness if straight) plus 0.7 mm on later rings. First ring only, optional flare sets wrist-end thickness from the base thickness to 6 mm. Cannon or accelerator, optional jet sets profile (round, square, hex, octagon), width (20–30), bell (8–22), length (16–29) in mm. On an accelerator, width controls the coils and bell controls the core. Widths are across flats. Leave at least 8 mm difference between cowl width and bell. The cap extends past the 28 mm stack. Cannon or accelerator, set plugColor to a hex color for the separate press-fit face. Use tenths. Omit colors to inherit. Choose a kit to restore the hand.'
const edit = z
  .object({
    part,
    side: side.optional(),
    kit: z.string().max(40).optional(),
    wrist: z
      .literal('wrench')
      .optional()
      .describe('Hand only. Keep the sleeve and replace the fist with a wrench.'),
    color: hex.nullable().optional(),
    profile: profile.optional(),
    tool: toolStack.optional().describe(toolRules),
  })
  .strict()
const dimensions = z
  .record(z.string().min(1).max(36), z.number().finite())
  .describe('Named values from describe_armor in printed mm. Use 0.1 mm increments.')
const shape = z
  .object({
    dimensions: dimensions.optional(),
    surface: z.enum(surfaces).optional(),
    roundness: z.number().int().min(0).max(100).optional(),
    creases: z.array(z.string().max(24)).max(3).optional(),
    visor: z.enum(lenses).optional(),
    calf: dimensions.optional(),
  })
  .strict()
const sculpture = z
  .object({
    part,
    side: side.optional(),
    shape,
    refine: z.boolean().optional(),
    color: hex.nullable().optional(),
  })
  .strict()
const version = z.number().int().nonnegative()
const idPattern = /^\/live\/([0-9a-f-]{36})\/(ws|mcp)$/
export default {
  async fetch(req: Request, env: Env) {
    const url = new URL(req.url),
      match = url.pathname.match(idPattern)
    if (req.method === 'GET' || req.method === 'HEAD') {
      if (url.pathname === previewPath) return designCard(url, env)
      if (['/', '/print', '/customize'].includes(url.pathname)) return socialPage(url, env)
    }
    const origin = req.headers.get('Origin')
    if (url.pathname === '/live/armor') {
      if (
        req.method !== 'POST' ||
        (origin && origin !== url.origin) ||
        !req.headers.get('Content-Type')?.startsWith('application/json')
      )
        return new Response('Invalid geometry request', { status: 403 })
      const length = Number(req.headers.get('Content-Length'))
      if (!length || length > 24576) return new Response('Invalid geometry size', { status: 413 })
      const body = await req.arrayBuffer()
      if (body.byteLength > 24576) return new Response('Too large', { status: 413 })
      const init = {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body,
        redirect: 'manual' as const,
      }
      if (env.ARMOR) return env.ARMOR.getByName('workshop').fetch('http://container/armor', init)
      if (url.hostname === '127.0.0.1' || url.hostname === 'localhost')
        return fetch('http://127.0.0.1:8798/armor', init)
      return new Response('CAD service offline', { status: 503 })
    }
    if (!match || (origin && origin !== url.origin)) return new Response('No session', { status: 403 })
    return env.SESSIONS.get(env.SESSIONS.idFromName(match[1])).fetch(req)
  },
}
export class EditorRoom extends DurableObject<Env> {
  private owner?: WebSocket
  private key = ''
  private times: number[] = []
  private pending = new Map<string, (result: any) => void>()
  private async ask(kind: string, input: unknown) {
    if (!this.owner) throw Error('Open the editor and reconnect')
    if (this.pending.size >= 4) throw Error('Editor busy')
    const id = crypto.randomUUID()
    return new Promise<any>((resolve, reject) => {
      const timeout = setTimeout(() => {
        this.pending.delete(id)
        reject(Error('Editor unavailable. Read the latest revision.'))
      }, 50000)
      this.pending.set(id, (msg) => {
        clearTimeout(timeout)
        this.pending.delete(id)
        resolve(msg)
      })
      this.owner!.send(JSON.stringify({ id, kind, input }))
    })
  }
  private open(req: Request) {
    if (req.headers.get('Upgrade')?.toLowerCase() !== 'websocket' || this.owner)
      return new Response('Room unavailable', { status: 409 })
    const [client, socket] = Object.values(new WebSocketPair())
    this.owner = socket
    socket.accept()
    const close = () => {
      if (this.owner !== socket) return
      this.owner = undefined
      this.key = ''
      for (const done of this.pending.values()) done({ error: 'Disconnected' })
    }
    socket.addEventListener('close', close)
    socket.addEventListener('error', close)
    socket.addEventListener('message', (e) => {
      if (typeof e.data !== 'string' || e.data.length > 320000) return socket.close(1009)
      try {
        const reply = JSON.parse(e.data)
        this.pending.get(reply.id)?.(reply)
      } catch {
        socket.close(1003)
      }
    })
    this.key = crypto.randomUUID()
    socket.send(JSON.stringify({ key: this.key }))
    setTimeout(() => {
      if (socket === this.owner) {
        close()
        socket.close(1000, 'Session expired')
      }
    }, 3600000)
    return new Response(null, { status: 101, webSocket: client })
  }
  async fetch(req: Request) {
    const url = new URL(req.url)
    if (url.pathname.endsWith('/ws')) return this.open(req)
    if (!this.owner || !this.key || url.searchParams.get('key') !== this.key)
      return new Response('Session closed', { status: 403 })
    if (req.method !== 'POST') return new Response(null, { status: 405, headers: { Allow: 'POST' } })
    this.times = this.times.filter((t) => Date.now() - t < 10000)
    if (this.times.length >= 30) return new Response('Try again shortly', { status: 429 })
    this.times.push(Date.now())
    const bytes = await req.text()
    if (bytes.length > 16384) return new Response('Too large', { status: 413 })
    const server = new McpServer(
      { name: 'printmytoy', version: '1.0.0' },
      {
        instructions:
          'Call read_design. Use describe_armor then design_armor for new shapes. Inspect with preview_robot. Submit edits with the current revision. All edits show in the live editor. Never operate a printer.',
      }
    )
    const tool = (kind: string) => async (input: any) => {
      try {
        const result = await this.ask(kind, input)
        if (kind === 'snapshot' && !result.error)
          return { content: [{ type: 'image' as const, data: result.data, mimeType: 'image/jpeg' }] }
        return {
          isError: !!result.error,
          content: [{ type: 'text' as const, text: JSON.stringify(result.error ?? result.data) }],
        }
      } catch (e) {
        return { isError: true, content: [{ type: 'text' as const, text: String(e) }] }
      }
    }
    server.registerTool(
      'read_design',
      {
        description: 'Read the current robot, revision, kits, slots and allowed dimensions.',
        inputSchema: {},
      },
      tool('read')
    )
    server.registerTool(
      'describe_armor',
      {
        description:
          'Get the editable dimensions, defaults, limits, section names and print rules for one site. Front and back torso panels are independent. Head includes the visor, shin includes calf, hand includes the fist guard.',
        inputSchema: { part },
      },
      async ({ part }) => ({
        content: [
          {
            type: 'text' as const,
            text: JSON.stringify(
              part === 'forearm'
                ? { ...describe(part), tool: { rules: toolRules, profiles, examples } }
                : describe(part)
            ),
          },
        ],
      })
    )
    server.registerTool(
      'design_armor',
      {
        description:
          'Generate entirely new armor. Read the revision, then call describe_armor for each part. Set shape.dimensions in printed mm. New shapes use generator defaults unless refine is true. Optional roundness, creases, calf and visor depend on part. First preview streams into the editor. The whole batch is checked against this robot before a single undoable commit. Fix any error and retry. Use preview_robot to inspect the result.',
        inputSchema: { revision: version, edits: z.array(sculpture).min(1).max(16) },
      },
      tool('sculpt')
    )
    server.registerTool(
      'preview_robot',
      {
        description:
          'See the current 3D robot as a JPEG, including any new armor. Uses only the model canvas and preserves the editor camera.',
        inputSchema: { view: z.enum(['current', 'front', 'left', 'right', 'back']).default('current') },
      },
      tool('snapshot')
    )
    server.registerTool(
      'edit_armor',
      {
        description:
          'Change kits, paint, gauntlet profiles or tool stacks (see describe_armor for forearm). A kit resets the profile. Palette order is armor, frame, visor, boots and hips.',
        inputSchema: {
          revision: version,
          edits: z.array(edit).max(24),
          palette: z.array(hex).length(4).optional(),
        },
      },
      tool('edit')
    )
    server.registerTool(
      'build_tool_gauntlet',
      {
        description:
          'Fit an editable wrench, toy arm cannon or particle accelerator. Call describe_armor for forearm examples. ' +
          toolRules,
        inputSchema: { revision: version, side, tool: toolStack },
      },
      tool('build')
    )
    server.registerTool(
      'build_gauntlet',
      {
        description:
          'Build a fresh, fitted sleeve from three widths and roundness, and show on the live figure.',
        inputSchema: { revision: version, side, profile, color: hex.optional() },
      },
      tool('build')
    )
    const transport = new WebStandardStreamableHTTPServerTransport({
      sessionIdGenerator: undefined,
      enableJsonResponse: true,
    })
    await server.connect(transport)
    try {
      return await transport.handleRequest(
        new Request(req.url, { method: 'POST', headers: req.headers, body: bytes })
      )
    } finally {
      await server.close()
    }
  }
}
