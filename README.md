# agent-ops-gates

## Models should judge. Machines should enforce.

**模型负责判断，机器负责纪律。**

Multi-agent systems do not fail only because a model reasons badly. They fail
in embarrassingly mechanical ways: a Markdown bullet survives into a plain-text
post, an internal reviewer role leaks into reader-facing copy, a draft number
escapes the workflow, or an engagement call-to-action slips past three layers
of AI review.

Those defects do not need another model call. They need a gate.

`agent-ops-gates` is a small, original, zero-dependency publication gate for
multi-agent editorial workflows. It runs deterministic rules before human
review, reports the exact line and column of every violation, and returns CI
exit codes that scripts can enforce. No model. No network. No ambiguity about
whether the rule fired.

The principle is simple:

> Spend tokens on facts, reasoning, and stance. Spend deterministic code on
> everything that can be checked exactly.

Human attention is the scarcest resource in an agent operation. This project
protects it. Mechanical defects are stopped by machines; people and models are
left to decide what is true, what matters, and what deserves to be published.

Built from a real Chinese-language multi-agent content operation, the default
rules understand both Chinese and English workflow leaks. The term list is
configurable, so another team can encode its own internal language without
forking the checker.

## What it catches

- Lines beginning with Markdown list markers (`- ` or `* `) in copy that is
  meant to be published as plain text.
- Internal workflow language leaking into reader-facing copy, such as
  `本地库`, `批件`, `SRC`, `口径不同`, reviewer role names, and `待核对`.
- Internal draft numbering such as `01稿`.
- Explicit engagement solicitation in Chinese or English, such as `点赞`,
  `转发`, `关注我`, `please share`, or `follow me`.
- Emoji, when a workflow explicitly enables that rule.

The default term list reflects a Chinese-language multi-agent editorial
workflow. Replace it with your own list through a JSON config file.

## Quick start

Run it directly from a checkout:

```bash
python -m agent_ops_gates draft.txt
```

Or install it in editable mode:

```bash
python -m pip install -e .
agent-ops-gates draft.txt
```

Read from standard input:

```bash
printf '%s\n' '- 待核对' | agent-ops-gates
```

Example output:

```text
<stdin>:1:1: markdown-list-marker: Line starts with a Markdown list marker. [-]
<stdin>:1:3: internal-term: Internal workflow language appears in reader-facing copy. [待核对]
```

Exit codes are designed for scripts and CI:

- `0`: no findings
- `1`: at least one finding
- `2`: input or configuration error

## JSON output

```bash
agent-ops-gates --format json draft.txt
```

Each input produces an object with `source`, `ok`, and `findings`. Every
finding includes the rule, line, column, matched text, and explanation.

## Configuration

```json
{
  "internal_terms": ["本地库", "批件", "SRC", "internal-only"],
  "disabled_rules": ["engagement-cta"],
  "check_emoji": true
}
```

Run with:

```bash
agent-ops-gates --config gates.json draft.txt
```

Available rule names are `markdown-list-marker`, `internal-term`,
`draft-number`, `engagement-cta`, and `emoji`.

## Python API

```python
from agent_ops_gates import check_text

findings = check_text("01稿已进本地库。")
for finding in findings:
    print(finding.rule, finding.line, finding.column, finding.match)
```

## Why deterministic gates?

Multi-agent systems often spend tokens asking models to review one another.
That is useful for facts, reasoning, and tone. It is wasteful for defects that
can be expressed as exact rules. Put deterministic checks first, keep receipts
from those checks, and reserve human and model review for questions that
actually require judgment.

## Development

```bash
python -m unittest discover -s tests -v
```

## License

MIT. See [LICENSE](LICENSE).
