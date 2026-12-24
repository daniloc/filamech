import { assertRevision, change, sites, steps, type Catalog, type Design } from './design.ts'
export function connect(
  catalog: Catalog,
  current: () => { revision: number; design: Design },
  apply: (d: Design, rev: number) => Promise<void>,
  status: (s: string, url?: string) => void,
  snapshot?: (view: string) => string
) {
  const path = '/live/' + crypto.randomUUID()
  const socket = new WebSocket(location.origin.replace(/^http/, 'ws') + path + '/ws')
  socket.onclose = () => status('Disconnected')
  socket.onerror = () => status('Could not reach the relay')
  socket.onmessage = async (e) => {
    const { id, key, kind, input } = JSON.parse(e.data)
    if (key) return status('Ready for an agent', location.origin + path + '/mcp?key=' + key)
    try {
      const { revision, design } = current()
      if (kind === 'snapshot') {
        if (!snapshot) throw Error('The 3D viewer is unavailable')
        socket.send(JSON.stringify({ id, data: snapshot(input.view) }))
        status('Agent viewed the robot')
        return
      }
      if (kind !== 'read') {
        assertRevision(input.revision, revision)
        const edits =
          kind === 'build'
            ? [
                {
                  part: 'forearm',
                  side: input.side,
                  ...(input.tool ? { tool: input.tool } : { profile: input.profile }),
                  ...(input.color ? { color: input.color } : {}),
                },
              ]
            : input.edits
        const next = change(design, catalog, edits, input.palette)
        if (socket.readyState !== WebSocket.OPEN) return
        if (kind === 'sculpt') status('Building custom armor…')
        await apply(next, revision)
      }
      const data = { ...current(), kits: catalog.robots.map((r) => r.id), parts: sites, profile: steps }
      if (socket.readyState === WebSocket.OPEN) socket.send(JSON.stringify({ id, data }))
      status(
        kind === 'read' ? 'Agent read the design' : 'Agent updated the robot · revision ' + data.revision
      )
    } catch (error) {
      if (socket.readyState === WebSocket.OPEN) socket.send(JSON.stringify({ id, error: String(error) }))
      status('Edit rejected · ' + String(error))
    }
  }
  return socket
}
