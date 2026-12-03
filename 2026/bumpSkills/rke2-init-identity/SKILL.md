---
name: rke2-init-identity
description: Detects or prompts the user for their GitHub username and Git author name/email for issue assignment and DCO commit sign-offs, configuring rke2-constants dynamically.
---

# RKE2 Init Identity Skill

This atomic skill initializes and personalizes the user's identity for RKE2 component bump operations. It auto-detects the active GitHub user and local git configuration, prompts the user for confirmation, and updates **`rke2-constants`** dynamically so that any team member can use the skills out of the box.

---

## 1. When to Run

- At the beginning of a new workspace session when identity has not been confirmed.
- When an engineer runs the skills on a new machine or under a different GitHub account.
- Before executing `rke2-component-bump` or `rke2-backport-generator`.

---

## 2. Detection Phase

Run detection commands in parallel to identify default values:

1. **GitHub Username (for issue assignment)**:
   - Via GitHub MCP tool: `mcp_github_get_me` (reads `.login`).
   - Or via shell: `gh api user --jq .login 2>/dev/null`
2. **Git Author Name & Email (for DCO sign-off)**:
   ```bash
   GIT_NAME=$(git config user.name)
   GIT_EMAIL=$(git config user.email)
   echo "$GIT_NAME <$GIT_EMAIL>"
   ```

---

## 3. Interactive Prompting (`ask_user`)

If the detected values are available, present them to the user for quick confirmation via `ask_user`. If unconfigured, prompt for them:

```json
{
  "questions": [
    {
      "header": "GH User",
      "question": "Which GitHub username should be assigned to created RKE2 issues?",
      "type": "text",
      "placeholder": "<detected_login or e.g. manuelbuil>"
    },
    {
      "header": "Git Author",
      "question": "What Git Author and email should be used for DCO Signed-off-by trailers?",
      "type": "text",
      "placeholder": "<detected_name <detected_email> or e.g. Manuel Buil <mbuil@suse.com>>"
    }
  ]
}
```

---

## 4. Persisting to `rke2-constants`

Once the user confirms or inputs their values:

1. Extract:
   - `$CONFIRMED_USER` (e.g., `manuelbuil`)
   - `$CONFIRMED_AUTHOR` (e.g., `Manuel Buil <mbuil@suse.com>`)
2. Update Section 1 of `/home/manuel/go/src/github.com/manuelbuil/PoCs/2026/bumpSkills/rke2-constants/SKILL.md`:
   ```markdown
   - **Default Issue Assignee**: `$CONFIRMED_USER`
   - **Default Git Author**: `$CONFIRMED_AUTHOR`
   - **DCO Sign-off Trailer**: `Signed-off-by: $CONFIRMED_AUTHOR`
   ```

---

## 5. Output

Confirm to the user that their identity is configured:
```
RKE2 identity configured:
- Issue Assignee: @<CONFIRMED_USER>
- Commit Sign-off: Signed-off-by: <CONFIRMED_AUTHOR>
```
