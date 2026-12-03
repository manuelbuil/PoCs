# RKE2 Component Bump Skills Suite

A modular, composable suite of [Agent Skills](https://agentskills.io) for automating component version bumps, Helm packaging, master tracking issues, master PRs, and release branch backports across **RKE2** (`rancher/rke2`) and **RKE2-Charts** (`rancher/rke2-charts`).

---

## 1. Skill Suite Architecture

Built following Matt Pocock's Single Responsibility Principle (SRP) and progressive disclosure:

```
bumpSkills/
├── README.md
├── rke2-init-identity/          # Dynamic identity initialization (GitHub user & DCO author)
│   └── SKILL.md
├── rke2-constants/              # Central configuration: Milestones, branch matrix, remotes, index
│   ├── SKILL.md
│   └── components/              # In-depth component-specific recipes
│       ├── calico.md
│       ├── canal.md
│       ├── cilium.md
│       ├── coredns.md
│       ├── flannel.md
│       ├── gateway-api.md
│       ├── harvester.md
│       ├── ingress-nginx.md
│       ├── metrics-server.md
│       ├── multus.md
│       ├── security-responder.md
│       ├── snapshot-controller.md
│       ├── traefik.md
│       ├── vsphere-cpi.md
│       ├── vsphere-csi.md
│       └── whereabouts.md
├── verify-suse-registry/        # Atomic: Verifies image tag in registry.suse.com/rancher
│   └── SKILL.md
├── rke2-charts-package-bump/    # Atomic: Bumps packages in rke2-charts & awaits human merge
│   └── SKILL.md
├── rke2-backport-generator/     # Atomic: Generates release backports (1.37, 1.36, 1.35)
│   └── SKILL.md
├── rke2-component-bump/         # Orchestrator: Coordinates the end-to-end 3-step lifecycle
│   └── SKILL.md
└── rke2-vexscan-bump/           # Scanner Orchestrator: Ingests daily VEX scan reports and bumps stale images
    ├── SKILL.md
    └── scripts/
        └── parse_vexscan.py
```

---

## 2. How to Load the Skills in Gemini CLI

Gemini CLI automatically discovers skills from specific hierarchical directories. You can load these skills either **globally** (available in any project/workspace) or **locally** (scoped to a specific workspace).

### Method 1: Global / User Profile (Recommended)
Installing skills globally allows you to run component bumps from any working directory (e.g. while working inside `rke2` or `rke2-charts`):

1. Ensure the user skills directory exists:
   ```bash
   mkdir -p ~/.gemini/skills
   ```
2. Symlink each skill folder into `~/.gemini/skills/`:
   ```bash
   for skill in rke2-init-identity rke2-constants verify-suse-registry rke2-charts-package-bump rke2-backport-generator rke2-component-bump rke2-vexscan-bump; do
     ln -sfn "/home/manuel/go/src/github.com/manuelbuil/PoCs/2026/bumpSkills/$skill" ~/.gemini/skills/"$skill"
   done
   ```

### Method 2: Workspace / Project Scope
If you prefer the skills to only be active when your terminal is opened inside a specific repository (e.g. inside `rke2`):

1. In the target workspace root, create `.gemini/skills/`:
   ```bash
   mkdir -p .gemini/skills
   ```
2. Symlink the skill folders into `.gemini/skills/`:
   ```bash
   for skill in rke2-init-identity rke2-constants verify-suse-registry rke2-charts-package-bump rke2-backport-generator rke2-component-bump rke2-vexscan-bump; do
     ln -sfn "/home/manuel/go/src/github.com/manuelbuil/PoCs/2026/bumpSkills/$skill" .gemini/skills/"$skill"
   done
   ```
3. *Note*: In workspace scope, make sure the directory is trusted by running `/trust` inside the session if prompted.

### Method 3: Using Gemini CLI `link` Command
You can also use Gemini CLI's built-in linking command:

From your shell:
```bash
gemini skills link /home/manuel/go/src/github.com/manuelbuil/PoCs/2026/bumpSkills/rke2-component-bump
gemini skills link /home/manuel/go/src/github.com/manuelbuil/PoCs/2026/bumpSkills/rke2-constants
gemini skills link /home/manuel/go/src/github.com/manuelbuil/PoCs/2026/bumpSkills/verify-suse-registry
gemini skills link /home/manuel/go/src/github.com/manuelbuil/PoCs/2026/bumpSkills/rke2-charts-package-bump
gemini skills link /home/manuel/go/src/github.com/manuelbuil/PoCs/2026/bumpSkills/rke2-backport-generator
gemini skills link /home/manuel/go/src/github.com/manuelbuil/PoCs/2026/bumpSkills/rke2-init-identity
```

Or from inside an active Gemini CLI interactive session:
```text
/skills link /home/manuel/go/src/github.com/manuelbuil/PoCs/2026/bumpSkills/rke2-component-bump
```

---

## 3. Verifying Discovered Skills

To verify that Gemini CLI has discovered and loaded the skills:

1. Inside an active Gemini CLI session, run:
   ```text
   /skills list
   ```
   *(Or `/skills list all` to view all skills including built-ins.)*
2. If you added or modified skills while a session was already open, run:
   ```text
   /skills reload
   ```
   to re-scan all directories without restarting the CLI.

---

## 4. How Skill Activation Works (Progressive Disclosure)

The Agent Skills standard uses **progressive disclosure** so that skill instructions do not waste tokens when idle:

1. **Discovery**: At startup, the CLI only injects each skill's `name` and `description` from the YAML frontmatter into the agent's context.
2. **Intent Matching**: When you ask Gemini CLI a prompt like:
   > *"Can you bump the Cilium image to v1.20.6-build20261201?"*
   the agent recognizes that the task matches `rke2-component-bump` and triggers:
   ```json
   activate_skill(name="rke2-component-bump")
   ```
3. **User Consent**: The CLI displays a brief confirmation asking if you permit activating the skill and granting directory read permissions. Type `y` or hit Enter.
4. **Execution**: The full `SKILL.md` body and its bundled recipes are loaded into the conversation, and the agent executes the 3-step workflow autonomously.

---

## 5. First-Time Setup: Identity Personalization

Before performing your first component bump, the agent will invoke **`rke2-init-identity`** (or you can run it directly):
- It auto-detects your active GitHub username (via GitHub MCP/API) and local git user name/email.
- It prompts you with pre-filled inputs to confirm the username and DCO `Signed-off-by` trailer.
- It persists these values into `rke2-constants/SKILL.md`.

---

## 6. Adding a New Component

To add support for a new RKE2 component:
1. Create a recipe file: `rke2-constants/components/<component-name>.md` documenting:
   - `rke2-charts` package and patch files.
   - RKE2 manifest in `charts/chart_versions.yaml`.
   - Airgap block in `scripts/build-images`.
   - Component-specific gotchas.
2. Add an entry to Section 4 of `rke2-constants/SKILL.md`.
