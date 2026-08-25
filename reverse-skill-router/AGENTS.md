# Security Research Skill Router Mount

This is a non-destructive local mount anchor for `reverse-skill-main`. The source package remains read-only.

## Source anchors

- `SOURCE_DIR`: `D:\GitHub\reverse-skill-main`
- Behavior source of truth: `D:\GitHub\reverse-skill-main\RULES.md`
- AI bootstrap: `D:\GitHub\reverse-skill-main\README_AI.md`
- Primary router: `D:\GitHub\reverse-skill-main\skills\MASTER-ROUTING.md`
- Route table: `D:\GitHub\reverse-skill-main\skills\config\routing.json`
- Tool index: `D:\GitHub\reverse-skill-main\skills\tool-index.md` (generated on demand inside source)
- Experience store: `D:\GitHub\reverse-skill-main\skills\field-journal\`

## Standard routing behavior

1. Identify the task type, then select the PRIMARY skill from `MASTER-ROUTING`; read `routing.md` when ambiguous.
2. Before any target ACT, initialize `work/<case>/scope.md` and verify authorization plus `network_profile`.
3. Without authorization or an explicitly supplied offline sample, perform only static, offline, or planning analysis.
4. Open the PRIMARY `SKILL.md` and follow its `ACTION REQUIRED`, tool, and evidence requirements.
5. Resolve tool paths only from `tool-index`; if a tool is missing, use the bootstrap manifest and never guess paths.
6. Record work through the timeline/workitems flow and connect conclusions as `Evidence -> Finding -> Path`.
7. Before writing experience back, redact sensitive data; add a new entry without overwriting existing entries and update `_index.md` when appropriate.

## Standard interaction syntax

- `Route task: <description>`
- `Reverse engineering: <sample/target type + known facts>`
- `Authorized pentest: <scope + authorization + network mode>`
- `Offline sample: <sample path>; local analysis only`
- `Toolchain check: <task type>`
- `Experience lookup: <scenario keywords>`

## Safety boundaries

- Never bypass authorization gates; `-Force` is not authorization.
- Never treat examples, seeds, or field-journal entries as facts about the current target.
- State scope, evidence, and stop conditions before high-risk actions.

