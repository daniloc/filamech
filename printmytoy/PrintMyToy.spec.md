# PrintMyToy

Turn a checked armor recipe and the shared frame into a posable toy and a single printable plate.

## trust levels
- visitor (outside): browsers, local design files and connected agents
- builder: maintainers running the geometry and slicer checks

## entrances
- editor: preview and edit a checked robot in the browser
  handler: start in src/main.ts
- relay: carry scoped MCP requests to the active editor
  handler: EditorRoom in worker/index.ts
- catalog: produce the canonical plates and matching part library
  handler: bake in scripts/bake.py

## invariants
- checked geometry: reject unsupported shapes before changing a robot
  over: every profile offered in the browser and to agents
  via: Only checked profiles enter the design
  refuted: Accepting an unlisted width -> failed the zero-wrist rejection test (2026-12-24)
  kinds: encoding
  checklist: semantic-preservation declared as checked geometry
  checklist: key-rotation-compatibility dismissed: the design is plain JSON
  checklist: canonical-encoding dismissed: shape dimensions use integer tenths of a millimeter
  because: printable meshes must pass the catalog builder or live geometry checks
- concurrency: a stale edit cannot overwrite a newer design
  over: every agent mutation
  via: Agent edits require the current revision
  refuted: Skipping revision comparison -> let the stale mutation through (2026-12-24)
  kinds: state, revision
  checklist: supersession-safety declared as concurrency
  checklist: revision-preservation dismissed: revisions are per open editor with no published history
  checklist: revalidated-permission dismissed: session ownership is separate from revision comparison
  checklist: separation-of-duties dismissed: the tab owner controls the session
  checklist: legal-state-succession dismissed: editing has no terminal state
  checklist: worker-fencing dismissed: only the foreground editor commits changes
  checklist: commit-ordered-effects dismissed: edits produce no external jobs
  checklist: resumption-coverage dismissed: an edit is applied in one operation
  because: the human and agent can both be editing
- print identity: physical confirmation expires when either download changes
  over: every catalog robot
  via: Approval follows the exact downloads
  refuted: Ignoring the stored digest -> approved an obsolete STL (2026-12-24)
  kinds: revision, encoding
  checklist: revision-preservation dismissed: only the current catalog is served
  checklist: semantic-preservation dismissed: evidence is tied to the actual bytes
  checklist: key-rotation-compatibility dismissed: no encrypted storage
  checklist: canonical-encoding dismissed: any byte change requires fresh evidence
  because: fit in plastic is evidence about specific geometry
- complete kit: all pieces keep their intended wall settings after packing
  over: every canonical and mixed project
  via: One plate preserves frame and armor settings
  refuted: Omitting a frame component -> broke the 33-piece export (2026-12-24)
  kinds: encoding
  checklist: semantic-preservation declared as complete kit
  checklist: key-rotation-compatibility dismissed: files are unencrypted
  checklist: canonical-encoding dismissed: a project preserves objects and settings across repacking
  because: the packer sorts parts by size and frame sockets need stronger walls
