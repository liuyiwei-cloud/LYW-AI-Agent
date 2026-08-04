# Playwright Python Automation Skill Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Create a globally available Codex skill that generates robust asynchronous Python Playwright automation while consulting the local Playwright source tree before using uncertain APIs.

**Architecture:** Keep mandatory workflow and output rules in `SKILL.md`, place local source-search instructions in `references/source-lookup.md`, and keep the reusable asynchronous implementation pattern in `references/async-patterns.md`. Generate `agents/openai.yaml` through the official `skill-creator` initializer, then validate metadata, local paths, PowerShell commands, and embedded Python syntax.

**Tech Stack:** Markdown, YAML, Python 3, PyYAML, PowerShell, ripgrep, Playwright Python async API.

---

## File Map

- Create `C:\Users\Administrator\.codex\skills\playwright-python-automation\SKILL.md`: Trigger conditions, mandatory workflow, robustness rules, and references.
- Create `C:\Users\Administrator\.codex\skills\playwright-python-automation\agents\openai.yaml`: Codex UI metadata and default invocation prompt.
- Create `C:\Users\Administrator\.codex\skills\playwright-python-automation\references\source-lookup.md`: Local Playwright source priority and PowerShell search recipes.
- Create `C:\Users\Administrator\.codex\skills\playwright-python-automation\references\async-patterns.md`: Complete asynchronous Playwright template and error-handling patterns.
- Use `C:\Users\Administrator\.codex\skills\.system\skill-creator\scripts\quick_validate.py`: Official structural validation; do not modify this file.

### Task 1: Prepare Skill Skeleton

**Files:**
- Create: `C:\Users\Administrator\.codex\skills\playwright-python-automation\SKILL.md`
- Create: `C:\Users\Administrator\.codex\skills\playwright-python-automation\agents\openai.yaml`
- Create directory: `C:\Users\Administrator\.codex\skills\playwright-python-automation\references`

- [ ] **Step 1: Confirm the target state**

Run:

```powershell
Test-Path 'C:\Users\Administrator\.codex\skills\playwright-python-automation'
```

Expected before creation: `False`. If the path exists, inspect its contents and update it in place without deleting unrelated user files.

- [ ] **Step 2: Ensure the validator dependency is available**

Run:

```powershell
try {
    python -c "import yaml; print(yaml.__version__)"
} catch {
    python -m pip install --user PyYAML
}
```

Expected: a PyYAML version is printed, or PyYAML installs successfully for the current user.

- [ ] **Step 3: Initialize the skill with official tooling**

Run:

```powershell
python 'C:\Users\Administrator\.codex\skills\.system\skill-creator\scripts\init_skill.py' `
  playwright-python-automation `
  --path 'C:\Users\Administrator\.codex\skills' `
  --resources references `
  --interface 'display_name=Playwright Python 自动化' `
  --interface 'short_description=生成健壮的异步 Playwright Python 自动化代码' `
  --interface 'default_prompt=Use $playwright-python-automation to create robust asynchronous Python Playwright automation and verify uncertain APIs against D:\GitHub\playwright-main.'
```

Expected: the skill directory, `SKILL.md`, `agents/openai.yaml`, and `references` directory are created.

### Task 2: Write Core Skill Instructions

**Files:**
- Modify: `C:\Users\Administrator\.codex\skills\playwright-python-automation\SKILL.md`

- [ ] **Step 1: Replace the generated skill template**

Write YAML frontmatter containing only:

```yaml
---
name: playwright-python-automation
description: Use when writing, reviewing, debugging, or converting Python Playwright browser automation, especially asynchronous scripts involving navigation, locators, clicks, forms, downloads, screenshots, authentication, BrowserContext configuration, safe cleanup, resilient error handling, or uncertain Playwright APIs that should be verified against D:\GitHub\playwright-main.
---
```

Add concise imperative sections with these exact responsibilities:

1. `# Playwright Python Automation`
2. `## Core Principle`: verify uncertain APIs locally, prefer async execution, and make failure diagnosable.
3. `## Workflow`: clarify missing prerequisites, inspect local sources, design context settings, implement lifecycle, wrap fragile operations, and verify output.
4. `## Mandatory Output Rules`: enforce `asyncio`, `async_playwright`, explicit `BrowserContext`, Chinese comments, targeted `try-except`, logs, timeouts, and safe closure.
5. `## Local Source Priority`: reference `references/source-lookup.md` and prohibit guessing uncertain APIs.
6. `## Robustness Rules`: distinguish Playwright timeout errors, Playwright errors, and unexpected exceptions; prohibit empty exception handlers.
7. `## Security Boundaries`: do not add stealth, fingerprint evasion, certificate bypass, or unsafe launch flags unless explicitly required and justified.
8. `## Reusable Pattern`: reference `references/async-patterns.md` rather than duplicating the full template.
9. `## Final Checklist`: async correctness, context completeness, operation-level error handling, Chinese comments, resource cleanup, and API verification.

- [ ] **Step 2: Check trigger wording**

Run:

```powershell
rg -n "Python Playwright|async|navigation|locators|BrowserContext|error handling|playwright-main" `
  'C:\Users\Administrator\.codex\skills\playwright-python-automation\SKILL.md'
```

Expected: every trigger family appears in the frontmatter description or core instructions.

### Task 3: Add Local Source Lookup Guide

**Files:**
- Create: `C:\Users\Administrator\.codex\skills\playwright-python-automation\references\source-lookup.md`

- [ ] **Step 1: Document source priority**

Create sections for:

- Root path validation with `Test-Path 'D:\GitHub\playwright-main'`.
- API references under `docs\src\api`.
- Python guides matching `docs\src\*-python.md`.
- General Python library guidance in `docs\src\library-python.md`.
- Code generation behavior in `packages\isomorphic\codegen\python.ts`.
- Related tests for edge behavior.

- [ ] **Step 2: Add executable PowerShell recipes**

Include these concrete patterns:

```powershell
rg -n "async_playwright|browser\.new_context|page\.goto" `
  'D:\GitHub\playwright-main\docs\src' `
  'D:\GitHub\playwright-main\packages\isomorphic\codegen\python.ts'
```

```powershell
rg -n "method: goto|class: Page|TimeoutError" `
  'D:\GitHub\playwright-main\docs\src\api'
```

```powershell
rg --files 'D:\GitHub\playwright-main\docs\src' | `
  rg "python|api|auth|download|network|emulation"
```

Specify that no result means evidence is insufficient: report the missing local evidence, search the broader repository, and ask before relying on unrelated external examples.

- [ ] **Step 3: Verify every documented path**

Run a `Test-Path` loop for the root, API directory, `library-python.md`, `codegen.md`, and `python.ts` code generator.

Expected: every value is `True`.

### Task 4: Add Asynchronous Robustness Pattern

**Files:**
- Create: `C:\Users\Administrator\.codex\skills\playwright-python-automation\references\async-patterns.md`

- [ ] **Step 1: Add the complete asynchronous template**

The template must import:

```python
import asyncio
import logging
from typing import Any

from playwright.async_api import (
    Browser,
    BrowserContext,
    Error as PlaywrightError,
    Page,
    TimeoutError as PlaywrightTimeoutError,
    async_playwright,
)
```

The template must define:

- `configure_logging() -> None`
- `open_page(page: Page, url: str) -> bool`
- `click_if_available(page: Page, selector: str) -> bool`
- `run_automation(target_url: str) -> dict[str, Any]`
- `main() -> None`

Use `async with async_playwright() as playwright`, launch Chromium, explicitly create a context, create a page, and close context/browser in `finally`. Add detailed Chinese comments at initialization, navigation, interaction, result collection, exception handling, and cleanup nodes.

- [ ] **Step 2: Enforce layered exception handling**

For navigation and click helpers, catch in this order:

```python
except PlaywrightTimeoutError:
except PlaywrightError:
except Exception:
```

Log the URL or selector in every branch. Return `False` only for recoverable helper failures. In `run_automation`, preserve a structured `result` with `success`, `title`, and `error` fields, then always perform cleanup.

- [ ] **Step 3: Document adaptation rules**

State that generated scripts should:

- Keep only context options required by the task.
- Never blindly copy credentials or proxy values into source code.
- Prefer locators with semantic meaning.
- Use operation-specific timeouts rather than arbitrary sleeps.
- Split recoverable page-step failures from fatal initialization failures.
- Avoid adding stealth or unsafe browser flags by default.

- [ ] **Step 4: Parse the embedded Python example**

Run:

```powershell
@'
from pathlib import Path
import ast
import re

path = Path(r"C:\Users\Administrator\.codex\skills\playwright-python-automation\references\async-patterns.md")
text = path.read_text(encoding="utf-8")
match = re.search(r"```python\s+(.*?)```", text, re.DOTALL)
if match is None:
    raise RuntimeError("未找到 Python 代码块")
ast.parse(match.group(1))
print("嵌入式 Python 示例语法有效")
'@ | python -
```

Expected: `嵌入式 Python 示例语法有效`.

### Task 5: Validate Metadata and Skill Structure

**Files:**
- Verify: `C:\Users\Administrator\.codex\skills\playwright-python-automation\agents\openai.yaml`
- Verify: `C:\Users\Administrator\.codex\skills\playwright-python-automation\SKILL.md`
- Verify: `C:\Users\Administrator\.codex\skills\playwright-python-automation\references\source-lookup.md`
- Verify: `C:\Users\Administrator\.codex\skills\playwright-python-automation\references\async-patterns.md`

- [ ] **Step 1: Inspect generated UI metadata**

Confirm `agents/openai.yaml` contains quoted values for:

```yaml
interface:
  display_name: "Playwright Python 自动化"
  short_description: "生成健壮的异步 Playwright Python 自动化代码"
  default_prompt: "Use $playwright-python-automation to create robust asynchronous Python Playwright automation and verify uncertain APIs against D:\GitHub\playwright-main."
```

- [ ] **Step 2: Run official validation**

Run:

```powershell
python 'C:\Users\Administrator\.codex\skills\.system\skill-creator\scripts\quick_validate.py' `
  'C:\Users\Administrator\.codex\skills\playwright-python-automation'
```

Expected: the validator reports that the skill is valid.

- [ ] **Step 3: Run focused content checks**

Run:

```powershell
rg -n "async_playwright|BrowserContext|try-except|中文注释|finally|PlaywrightTimeoutError" `
  'C:\Users\Administrator\.codex\skills\playwright-python-automation'
```

Expected: mandatory async, context, exception, comment, and cleanup concepts appear across the skill files.

- [ ] **Step 4: Confirm final file set**

Run:

```powershell
Get-ChildItem -Recurse -File `
  'C:\Users\Administrator\.codex\skills\playwright-python-automation' | `
  ForEach-Object FullName
```

Expected: exactly `SKILL.md`, `agents\openai.yaml`, `references\source-lookup.md`, and `references\async-patterns.md`.

### Task 6: Final Review

**Files:**
- Review all files under `C:\Users\Administrator\.codex\skills\playwright-python-automation`

- [ ] **Step 1: Check the design requirements**

Confirm each approved requirement has a corresponding instruction or reference section: local-source priority, forced async style, explicit context configuration, robust lifecycle management, operation-level exception handling, and Chinese comments.

- [ ] **Step 2: Check for placeholders and unsafe defaults**

Run:

```powershell
rg -n "T[B]D|T[O]DO|pass$|except:$|--disable-web-security|ignore_https_errors=True|stealth" `
  'C:\Users\Administrator\.codex\skills\playwright-python-automation'
```

Expected: no placeholders, empty handlers, or unconditional unsafe defaults. A documented warning about stealth may appear and is acceptable.

- [ ] **Step 3: Record verification evidence**

Report the official validator result, embedded Python syntax result, confirmed local paths, and final file list. Do not commit or push because the user did not request version-control operations.
