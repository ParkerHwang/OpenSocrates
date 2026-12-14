# OpenSocrates 1.5 post-installation setup guide

[한국어](setup-guide.ko.md) · [Install commands and supported platforms](../README.md) · [v1.5.3 downloads](https://github.com/ParkerHwang/OpenSocrates/releases/tag/v1.5.3)

After installation, check **only the apps you use**. Codex requires hook trust
approval. Claude account skills need the required capability and the skill to
be enabled, plus a one-time standing instruction for use without naming the
skill. Claude Code needs its plugin enabled. In Antigravity, check the
installed rule and skill.

Instruction steps were updated on October 12, 2026. The October 10 screenshots
come from Claude Desktop 2.31226.1 and Antigravity 2.22.0 on macOS. Codex CLI 0.145.0 commands and
the official hook guide were inspected. No Windows screenshots are included.
Menu names may vary by app version, language and account policy.

Current installation commands target v1.5.3. The screenshots retain the dated
v1.5.0 interface and product labels; check that your actual installed version is
1.5.3. See the [v1.5.2 language guide](v1.5.2.md) and
[locale settings](settings.md) for ten-language instruction selection. French,
German, Italian, Spanish and Portuguese share Latin script and need an explicit
or saved choice. The npm installer has no `--locale` option.

## What is automatic?

| Where you use it | What the installer handles | What to check afterward |
| --- | --- | --- |
| Codex | Package verification, plugin registration and activation | OpenSocrates hook trust in `/hooks`, any required approval, then a fresh conversation |
| Claude web / Desktop Chat / Cowork | Account ZIP verification and export | Code execution and skill enabled in the correct account; standing instruction saved for use without naming the skill |
| Claude Code, local Mac | Native plugin installation, registration and activation | Plugin enabled in local Code, then a fresh session |
| Antigravity | Rule and skill files in the selected global or workspace scope | Rule and skill visible in that scope in the app, then a fresh conversation |

**`--host all` means Codex only.** Specify each other app separately. Claude on
Windows uses the account skill. v1.5.3 has no native Windows Claude Code package.

## Ask an agent to finish setup

Paste the following request into an agent that can access your computer and
files. Adjust the target apps as needed. This request uses the v1.5.3
installer commands and host interfaces; it does not add a separate `setup`
command.

```text
Finish installing and setting up OpenSocrates 1.5.3 on this computer.
The targets are Codex, Claude and Antigravity that are currently installed here.
Official setup guide:
https://github.com/ParkerHwang/OpenSocrates/blob/main/docs/setup-guide.md

First check the operating system, required runtimes, current versions and
enabled states. Install any missing integration and update existing ones
with the official 1.5.3 package. Leave correctly configured items alone.

Distinguish Codex, the Claude account skill, local Mac Claude Code and Antigravity.
Respect that --host all handles Codex only.
Avoid duplicate global and workspace Antigravity entries. Preserve intentionally
disabled test copies and unrelated settings.
Before replacing a Claude account skill, back up its files and enabled state.
For use without naming the account skill, append the standing instruction in
section 2-4 to the account's Instructions for Claude (older Cowork: Global
instructions). Preserve existing instructions; configure each account I use.
Explicitly choose my desired reasoning instruction language. Distinguish the
native retained selector locale setting from account activation and the explicit
locale field in stateless decision JSON. Do not add an unsupported --locale
option to the installer.

Proceed with installation, file verification, plugin registration, permitted
ordinary settings and completion checks. If a step requires my login,
organization administrator access or actual host hook trust approval, open
that screen and explain what I need to click and why.
Do not fabricate approval records, use approval-bypass options or lower
security settings across the app.

Verify without additional model-answer tests.
At the end, report each app's installed version, enabled state, hook approval
where applicable, actions I need to take and anything you could not verify.
Do not mark an unobserved state as complete.
```

If the agent cannot access app interfaces, let it handle CLI installation and
verification, then follow the screen steps below yourself. Account login and
organization policies cannot be resolved by the installer.

<a id="codex-first-use"></a>

## Codex first use, from sign-in to removal

This path uses the published **1.5.3** release. It installs a Codex plugin and
seven hooks. It does not install the experimental
[essential-core skill](experiments/v2-essential-core/README.md), which is a
separate plain-text file that you copy into a project yourself.

1. **Sign in to Codex first.** The installer checks this and stops with
   `Not logged in` if you are signed out.

   ```sh
   codex login status
   ```

   If it reports that you are not logged in, run `codex login`, finish signing
   in, and run `codex login status` again.

2. **Install and check the state.**

   ```sh
   npx --yes opensocrates@1.5.3 install --host codex
   npx --yes opensocrates@1.5.3 status --host codex
   ```

   Look for `OpenSocrates 1.5.3 is installed.` That line alone does not mean the
   hooks are approved.

3. **Approve the hooks** in interactive Codex, as described in
   [section 1](#1-codex-review-and-approve-opensocrates-hooks).

4. **Try one task** in a fresh Codex conversation. Copy this request as is:

   > We were about to buy a hosted tool, but now the workflow has to run offline.
   > We have not checked whether the tool works offline. Should we buy, build our
   > own, or handle it manually for now? Name the one check that would most
   > change the answer.

   Things to look for in the answer: whether it keeps the offline requirement
   separate from preferences, whether it marks "works offline" as unchecked
   rather than assuming it, and whether it names a check that could change the
   recommendation. These are things to read for, not a score. An ordinary answer
   can do them too, and one example does not show general benefit.

5. **Stop using it.** Use the same version you installed.

   ```sh
   npx --yes opensocrates@1.5.3 remove --host codex
   ```

   This removes the Codex registration and installer-managed folders. It says
   that it is not a complete uninstall, lists any OpenSocrates paths that remain,
   and keeps your Codex hook approvals. To also remove the remaining payload
   that the installer can prove it owns, close Codex and run:

   ```sh
   npx --yes opensocrates@1.5.3 remove --host codex --purge
   ```

   Purge refuses files that are unknown, changed, linked or in use, and tells
   you what is left. Add `--reset-trust` only if you also want the seven exact
   OpenSocrates hook approvals removed from your Codex settings. Your
   conversations, projects and other Codex settings are kept in every case.

## 1. Codex: review and approve OpenSocrates hooks

Hooks are small programs that run at events such as session start. Codex manages
plugin installation and hook trust separately. New or changed hooks are skipped
until reviewed and approved. [Official OpenAI hook guide](https://learn.chatgpt.com/docs/hooks)

1. Check the installation state first.

   ```sh
   npx --yes opensocrates@1.5.3 status --host codex
   ```

2. Start **interactive Codex** in a terminal in your usual project folder.

   ```sh
   codex
   ```

3. Enter `/hooks` in the Codex input field. This is not a command for your shell.
4. Find entries from `opensocrates@opensocrates`. Review their commands and
   origin, then approve the OpenSocrates entries you trust using the host's
   trust controls. Already trusted entries need no new approval.
5. Check that all seven OpenSocrates entries are approved, then start a fresh
   conversation.

| OpenSocrates hooks | What to check |
| --- | --- |
| SessionStart / UserPromptSubmit | Entry at session start and request submission |
| PreToolUse / PostToolUse | Retained host integration |
| PreCompact / Stop / SessionEnd | Context, response and session-end lifecycle integration |

**Complete when:** the plugin is enabled, the current OpenSocrates hook
definitions are trusted and you can start a fresh conversation. An “installed”
result from `status` alone does not verify activation or hook approval.
A separate `codex hooks` shell command and `opensocrates diagnose --host codex`
are not supported verification paths in this version.

The Codex section follows the official CLI procedure. Actual screenshots are
in the Claude and Antigravity sections below; the [capture scope](assets/setup-v1.5/README.md)
is recorded separately.

## 2. Claude account skill: enable it and add account instructions

This section is for **web Chat, ordinary Desktop Chat and Cowork**. The local
Claude Code plugin is separate. If your browser and Desktop use different
accounts, check each account's settings separately.

### 2-1. Check the capability required for Skills

For a personal account, open `Settings → Capabilities` and confirm that
**Cloud code execution and file creation** is enabled. If Team or Enterprise
settings are locked, ask your organization administrator to check whether
Skills and code execution are allowed.
[Official Claude Skills guide](https://support.claude.com/en/articles/12512180-use-skills-in-claude)

![Actual Claude Capabilities screen with code execution and file creation enabled](assets/setup-v1.5/claude-capabilities.jpg)

Figure 1. Check **Cloud code execution and file creation** at the top. Network
access and the all-domains setting below it are not additional requirements for
installing OpenSocrates. You do not need to copy those existing settings from
the screenshot.

### 2-2. Upload or replace the account ZIP

For a first installation, go to
`Customize → Skills → + → Create skill → Upload a skill`. If the menu names
have changed, find upload in the Skills creation menu. Use
**`opensocrates-1.5.3-claude-chat-skills.zip`**, not the native Code
`claude-plugin.zip`.

Download the account file from the
[release page](https://github.com/ParkerHwang/OpenSocrates/releases/tag/v1.5.3),
or export it to a new absolute filename in an existing directory:

```sh
npx --yes opensocrates@1.5.3 export --host claude-chat --output /absolute/path/opensocrates-1.5.3-account.zip
```

If OpenSocrates is already present, use that skill's `… → Download` to back it
up, record its enabled state, then choose `… → Replace`. Leave other skills alone.

![Download and Replace menu for an existing Claude skill](assets/setup-v1.5/claude-replace-menu.jpg)

Figure 2. Use **Download → Replace** to preserve the existing skill before
replacing it.

![Actual Claude account skill replacement form for selecting a ZIP](assets/setup-v1.5/claude-upload-form.jpg)

Figure 3. Select the account ZIP and click **Upload**. This screenshot shows
replacement of an existing skill; the title may differ when adding one for the
first time.

### 2-3. Confirm that the skill is enabled

After upload, check the `opensocrates` toggle. Leave it blue and enabled, then
start a fresh conversation.

![Actual Claude OpenSocrates account skill with its toggle enabled](assets/setup-v1.5/claude-skill-enabled.jpg)

Figure 4. The toggle on the right is enabled. The `v4` beneath the name is the
revision number for this skill in the Claude account. **It is separate from the
OpenSocrates product version, 1.5.0 in this historical screenshot.** To check
the current product version, look for `OpenSocrates 1.5.3` in `Contents → SKILL.md`.

<a id="claude-standing-instructions"></a>

### 2-4. Add a standing instruction for use without a name cue

An enabled skill can be missed by Claude's automatic selection. For ordinary
requests without `/opensocrates` or an explicit name cue, append the following
instruction once; preserve your existing account instructions.

1. Open **Settings → General → Instructions for Claude**. Some versions show
   **Instructions for Claude** directly in Settings. In older Cowork interfaces,
   open **Settings → Cowork → Global instructions → Edit**.
2. Add the text below and save. Web and Desktop may use different accounts;
   configure the actual account used on each surface. A project-only instruction
   applies only inside that project.
3. Start a fresh conversation and describe an ordinary synthesis, comparison,
   decision or message task without naming OpenSocrates.

```text
For requests that require interpretation or judgment, such as synthesizing
sources, comparing options, making decisions or drafting messages, load the
enabled OpenSocrates skill and follow its instructions even when I do not
mention it. Read the complete procedure and check applicability before applying
a reasoning method. Do not add unnecessary procedures to mechanical work such
as formatting.
```

This instruction guides model-selected use. It does not create a native hook,
force every-turn application or make mechanical work require a method. A
missing `Powered by OpenSocrates` line alone does not establish a loading failure.
[Official account instruction guide](https://support.claude.com/en/articles/10185728-understanding-claude-s-personalization-features)
· [Official Cowork global instruction guide](https://support.claude.com/en/articles/13345190-get-started-with-claude-cowork)

**Setup complete when:** the correct account has its required capability and
skill enabled, and the standing instruction is saved for use without naming the
skill. Account skills have no native hook approval process like Codex. Observing
automatic selection in a fresh eligible task is separate from checking these
settings; the installer's export result cannot establish it.

## 3. Claude Code: check the local Mac plugin

This path is for terminal Claude Code and Desktop **local Code** on
Apple-silicon Mac. It does not verify Cloud, SSH, WSL or native Windows Code
installation.

```sh
npx --yes opensocrates@1.5.3 diagnose --host claude
```

Check `version: 1.5.3`, `enabled: true`, `integrity: verified` and
`registration: confirmed`. If the installed plugin is unintentionally disabled,
you can enable it with `npx --yes opensocrates@1.5.3 enable --host claude`.

In Desktop, go to **Code → Local → + in the input field → Plugins → Manage
plugins**, then open OpenSocrates. If the interface has changed, you can also
check the installed list under Plugins in Settings.
[Official Claude Code installation guide](https://code.claude.com/docs/en/plugins/install)

![Actual Claude Code opensocrates-macos 1.5.0 plugin with its toggle enabled](assets/setup-v1.5/claude-code-plugin.jpg)

Figure 5. Check **`opensocrates-macos · 1.5.0` and the enabled toggle**.
`Hooks · 4` lists this plugin's configuration. This is separate from the account
skill screen.

In terminal Claude Code, `/plugin` shows plugins and `/hooks` shows hook origins
and contents. **Claude Code's `/hooks` is a read-only list.** Do not apply
Codex's seven-hook approval process here.
[Official Claude Code hook guide](https://code.claude.com/docs/en/hooks)

If a fresh local session shows project trust or permission prompts, review the
target folder and actions before proceeding. If organization policy blocks
hooks or `disableAllHooks` is set, check `/status` and administrator policy.
OpenSocrates does not require unrestricted permissions across the app.

**Complete when:** the correct local plugin is enabled and you can start a
fresh local session. Uploading the account skill does not replace local plugin
installation.

## 4. Antigravity: check both the skill and rule

For a global installation, use the command below. For a workspace installation,
add `--workspace` with the same absolute directory used during installation.

```sh
npx --yes opensocrates@1.5.3 diagnose --host antigravity
```

Check `version: 1.5.3`, `enabled: true`, `integrity: verified` and the intended
`scope`. **Avoid applying both global and workspace installations to the same
work.**

In Antigravity 2.22.0, open **Customizations → Installed** and search for
`opensocrates`. These two entries should appear under `Skills & Rules`:

- `/opensocrates`: the skill that reads the required content
- `opensocrates.md`: the always-on rule that points to the skill

![Actual Antigravity Installed screen showing the OpenSocrates skill and global rule together](assets/setup-v1.5/antigravity-installed.jpg)

Figure 6. **Global** on both entries means a global installation. For a workspace
installation, check the selected project's scope. Other versions may show the
same entries in the Rules or Skills tabs under Customizations, or in project
settings. [Official rules guide](https://antigravity.google/docs/rules) ·
[Official skills guide](https://antigravity.google/docs/skills)

OpenSocrates uses rule and skill files in Antigravity. **There is no separate
hook approval step**, and it does not need to appear as a plugin in the Plugins
card. Ordinary project file and command permissions apply separately when a
task needs them.

**Complete when:** the skill and always-on rule are recognized in the selected
scope and you can start a fresh conversation. Older conversations may retain
content from before removal or update.

## Commonly confused states

| What you see | What to check next |
| --- | --- |
| Codex reports installation but does not use hooks | Separate installation from approval; check current definitions' trust in interactive `/hooks` |
| Claude has the skill, but it is gray | Check code execution, organization policy and the skill's enabled state |
| Claude uses it only when `/opensocrates` is named | Save the standing instruction in section 2-4 in the actual account, then check a fresh eligible task without a name cue |
| It appears in Claude Chat but not in Code | Check the account skill and local plugin installation separately |
| OpenSocrates is absent from Antigravity Plugins | Search **Skills & Rules** under Installed |
| After updating, an answer shows `OpenSocrates grounding: …@3` | Check the actual installed version, older copies in other accounts/scopes and retained context in an existing conversation |
| `Powered by OpenSocrates` is absent | Simple work and answers using reader guidance alone do not qualify; do not infer installation failure from the footer alone |

`Powered by OpenSocrates` is conditional attribution for an answer that fully
reads and actually applies an eligible canonical method. Installation, hook
approval, complete reads, application and answer quality are separate checks.
Additional model-answer tests are not required to follow this setup guide.

## Detailed installation and recovery guides

- [Mac installation, updates, disabling and removal](macos-v1.5.md)
- [Windows installation and support scope](windows-v1.5.md)
- [Attribution and decision-point contract](decision-points.md)
- [Screenshot scope and provenance](assets/setup-v1.5/README.md)
