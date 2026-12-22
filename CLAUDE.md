# setup

Manage OS settings, general shell configuration, tool settings, and helper scripts.
Agent-specific settings, plugins, AI tool aliases, and the Orca, cmux, and herdr settings live in agent-settings (private). The copies under `plugins/` are retired; do not edit them.

- Do not duplicate tool implementations or settings in the agent settings repository.
- Follow KISS, YAGNI, and DRY. Update README.md and this file when the structure changes.
- Tests must use temporary HOME directories and must not modify the real home or services.

## Public Repository Boundaries

- Shell settings were restored at the user's request. Defer shell portability and personal-setting separation; preserve initialization, PATH, and aliases.
- Put machine-specific shell overrides in `~/.zshrc.local`, outside this public repository.
- Preserve existing automatic make login, GUI PATH propagation, and PromptLine updates. Do not source real settings or invoke external integrations during validation.
- Do not commit credentials or local settings. Do not expose authentication values in logs or reports.
- Validate shell scripts with `zsh -n` and compare them with the pre-change backup. `tests/startup.bats` loads real user startup settings and must not run automatically.
- Use `~/ghq/github.com/nkmr-jp/setup` for this repository's path in documentation and comments. Write documentation and comments in English.

`iterm-run <command>` remains defined in `zsh/init.zsh`.

`shell/redact-env.sh` (bash/zsh common subset, must work in `/bin/bash` 3.2 with `set -u`) wraps `env`, `printenv`, `ps`, and `pgrep` as functions in every shell: interactive zsh via `zsh/redact-env.zsh`, and non-interactive zsh and bash (agents' commands and scripts) via `shell/env.sh`, which `.zshenv` (symlinked to `~/.zshenv`) sources and exports as `BASH_ENV`. `shell/env.sh` also loads Aikido safe-chain for the same shells, minus the `python`/`python3` wrappers (startup cost) and not inside Codex's sandbox (`CODEX_SANDBOX`; safe-chain cannot listen there). `zsh/redact-env.zsh` additionally rewrites typed `export`/`set`/`typeset`/`declare` listing lines in the accept-line widget, piping their output through `redact` (agent-settings' `claude/bin/redact-bash-output.py --filter`). Never wrap those builtins as functions or aliases: a wrapper makes `typeset` local and `set --` act on the wrapper. `redact` fails closed when the filter is missing. Validate with `bats tests/redact-env.bats` (env -i, dummy token only; never run the wrappers against the real environment from an agent session).

Git settings were restored to the original `gitconfig` at the user's request. Separation through a local Git include is deferred.

T3 Code settings moved to the private nkmr-jp/agent-settings repository (`t3code/`, linked with `bin/link-config.sh --install t3code`).

`zed/` holds Zed's `keymap.json` and `settings.json`, symlinked individually into `~/.config/zed/` (Zed canonicalizes the path before writing, so the links survive).
