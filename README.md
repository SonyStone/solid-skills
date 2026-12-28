# solid-skills

Agent skills for [Solid 2](https://docs.solidjs.com), for Claude Code, Codex and other agents that read `SKILL.md`.

- [`solid-jsx-architecture`](skills/solid-jsx-architecture/SKILL.md): opinionated rules for component, factory, context and resource-lifetime boundaries. The examples were run against Solid 2.0.6.
- [`solid-primitives`](skills/solid-primitives/SKILL.md): a searchable catalogue of [Solid Primitives](https://github.com/solidjs-community/solid-primitives) for Solid 2, and rules for choosing between them.

The skills leave Solid's API reference to Solid: `solid-js` ships its own agent skills in `node_modules/solid-js/skills`, matching the installed version.

Related skills by others:

- [Solid Primitives](https://github.com/solidjs-community/solid-primitives/tree/main/.agents/skills/solid-primitives) has its own `solid-primitives` skill, aimed largely at contributors to that repository. It has the same name as the one here, so install only one of them in a project.
- [`lxsmnsyc/solid-skills`](https://github.com/lxsmnsyc/solid-skills) covers building whole Solid 2 apps: routing, server functions, hydration, forms, testing, migration.

## Install

In a project:

```sh
npx skills add SonyStone/solid-skills --skill '*' --agent claude-code codex
```

This writes the skills to `.agents/skills`, links them into `.claude/skills` and records them in `skills-lock.json`. Update later with `npx skills update`.

## Refresh the catalogue

```sh
git clone --depth 1 https://github.com/solidjs-community/solid-primitives /tmp/solid-primitives
python3 catalogue/build.py --source /tmp/solid-primitives
```

The script takes versions, categories and exported names from the checkout. It lists packages that need a new or removed description in `catalogue/purposes.json` and utilities that need a group in `catalogue/utilities.json`; edit those by hand and run it again.

The catalogue does not bundle package READMEs. An installed package already carries the README for its version, and the skill tells the agent where to read the README of a package that is not installed.

## License

[MIT](LICENSE). The catalogue is derived from Solid Primitives, also MIT: see [its notice](skills/solid-primitives/LICENSE-solid-primitives.txt).
