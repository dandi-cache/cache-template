# Agent instructions

Instructions for AI coding agents working in this repository, whatever the tool (Claude Code, Codex, or others).

Setting up a new cache is the `setup-cache` skill's job (`skills/setup-cache/SKILL.md`), and it is more specific than this file.
Read it first.

## What belongs in a cache repository

A cache holds four things: `cache.toml` (what it is), `code/update.py` (what it does, per item), `envs/pyproject.toml` (its own dependencies) and a schedule.
Everything else arrives from [`dandi-cache-utils`](https://github.com/dandi-cache/dandi-cache-utils) through the base image and from [`dandi-cache-action`](https://github.com/dandi-cache/dandi-cache-action) through the workflows.

Never write an orchestration script, a compression step, a hand-written `dataset_description.json`, argument parsing, logging setup, an incremental frontier, a batch cap or testing-mode file switching in a cache.
All of it exists already.
The committed `dataset_description.json` is generated from `cache.toml`'s `[description]` with `dandi-cache dataset-description --declared --output dataset_description.json`.
The image build fails when the two disagree, so edit `cache.toml` and regenerate the file, never edit it by hand.
If the shared pipeline is wrong or missing something, fix it in `dandi-cache-utils` so every cache gets the fix.

## DANDI and EMBER caches

The same template and the same shared tooling serve caches of two archives.
`cache.archive` in `cache.toml` names which one a cache describes: `"dandi"`, the default, or `"ember"` for the [EMBER archive](https://emberarchive.org).
`dandi-cache-utils` defines both, in `src/dandi_cache_utils/_config.py`, and any other value fails when `cache.toml` is read.
It also defines `"ember-sandbox"`, EMBER's sandbox of test data, as an exception.
A cache describes production from its first run, and only one whose output is unusually delicate or consequential starts on the sandbox, when whoever asked for it asks.

A DANDI cache lives in the `dandi-cache` organization and leaves the key out.
An EMBER cache lives in the `ember-cache` organization and sets `archive = "ember"`.
That one key points `dandi_cache_utils.s3` and `dandi_cache_utils.api` at EMBER's bucket and API, and derives this cache's image, its repository URL and its inputs' URLs from `ember-cache`.
So never write a bucket, an API URL or an organization into `code/update.py`.
The shared tooling (`dandi-cache-utils`, its base image and `dandi-cache-action`) stays in `dandi-cache` for both.

## When a cache fails, fix it where it came from

A cache that breaks at run time is usually not a bug in that cache.
Triage before patching, because a fix in the wrong place leaves every other cache to hit the same problem again.

- A defect in the shared pipeline goes to `dandi-cache-utils`, as above.
- A defect in the CI that runs it goes to `dandi-cache-action`.
- A defect in the *guidance* goes to `dandi-cache/cache-template`.
  This file and the skills under `skills/` are guidance, and every cache holds a generated copy of them, so an edit here reaches this cache alone.
  Open a pull request against the template so the next cache is generated with the correction already in place.
- Only what is genuinely specific to this cache's operation belongs in `code/update.py` or `cache.toml`.

Guidance is at fault when a step was followed as written and still produced a broken cache.
The same goes for a failure mode the instructions never mention, an instruction that reads as optional but is not, and an ordering that only works one way without saying so.
A one-off mistake by whoever ran the setup is not a guidance defect, and neither is an upstream outage.

Write the correction as the instruction the next reader follows, not as a story about this incident.
Name the rule, and give just enough of the failure to show why the rule exists.
The template's [`dandi-s3-network-inputs` skill](https://github.com/dandi-cache/cache-template/blob/main/skills/dandi-s3-network-inputs/SKILL.md) is what that looks like after the fact, a short set of rules distilled from two pull requests of debugging.
When a cache keeps a skill that survives setup, amend it here as well as upstream, so this repository stops repeating the mistake before the template pull request lands.

## Skills

- This repository's skills live under `skills/`, one directory per skill, in the open [Agent Skills](https://agentskills.io) format.
  Each is a `SKILL.md` with `name` and `description` frontmatter, with an `apm.yml` manifest beside it.
- Agents read installed copies from `.agents/skills/` (Codex and others) and `.claude/skills/` (Claude Code).
  Both are generated and ignored by git.
  A fresh clone has neither until you run `apm install --frozen` (get the tool with `pip install apm-cli`), which restores them from `apm.lock.yaml`.
  If the install fails, report it rather than claiming the skills were loaded.
- Without the install, any tool can still read the `SKILL.md` under `skills/` whose description matches the task and follow it.
- When a task matches a skill's description, read its `SKILL.md` and follow it, even if automatic skill discovery did not surface it.
- All of `.claude/` is ignored.
  A file that must be shared from there, such as project settings, needs the ignore rule narrowed first.
- Edit skills only under `skills/`, never the installed copies.
  The lockfile records a hash of every installed file, so after any edit under `skills/` run `apm install` and commit the refreshed `apm.lock.yaml` with it.
  CI fails when the two disagree.
- In the template, `.claude-plugin/marketplace.json` also publishes the skills as the `dandi-cache` plugin of the `cache-template` marketplace, straight from `skills/`.
  Other checkouts get them with `/plugin marketplace add dandi-cache/cache-template` and then `/plugin install dandi-cache@cache-template`.
  The plugin carries no version of its own, so it follows the commits of the template.

### Skill versions

- Every skill is its own [APM](https://microsoft.github.io/apm/) package.
  `skills/<name>/apm.yml` declares its `name` (the directory name) and `version: "MAJOR.MINOR.PATCH"`.
  This is the only place a skill's version lives, and APM records it in `apm.lock.yaml`.
- Whoever changes a skill's procedure bumps its `apm.yml` version in the same commit.
  Use MINOR for a changed or added step or section, PATCH for a clarification that changes nothing a run does, and MAJOR when a cache already set up must change how it uses the skill.
  Typo and pure wording fixes do not bump.
- Counting starts at the first merge.
  A new skill stays at `0.1.0` while its introducing pull request is open.
- Each `apm.yml` also carries a one-line `description` of at most 100 characters written for people (not a copy of the `SKILL.md` description), `author`, `license`, `type: skill`, and `dependencies` only for skills its procedure requires.
  A sibling is `{path: ../<skill>}`.
  An external skill is `{git: <owner>/<repo>, path: <dir>, ref: <full commit SHA>}`.
  Both go under `apm:`.
  Keep `version`, `author` and `license` out of the `SKILL.md` frontmatter.
  Changing this metadata alone does not bump the version, and adding or removing a dependency is a PATCH bump.
- A new skill also needs an entry in the root `apm.yml`.
- The skills are MIT licensed, as `skills/LICENSE` and each `apm.yml` say.
- `.github/scripts/validate_skills.py` checks these rules, and `.github/workflows/skills.yml` runs it with `apm install --frozen` and `apm audit --ci`.

## Commits and PRs

- Always run `pre-commit` before committing and pushing changes.
- Always link PRs to issues when possible.
- PR titles should be human-readable and in the past tense.
  They should NOT use conventional commit style.
- Every commit must include a `Co-Authored-By` trailer identifying the tool and the model that wrote it.

## Code style

- Require keyword-only arguments `(*, ...)` for multi-input functions.
  For any function with exactly one caller-supplied parameter (excluding `self` and `cls`), require positional-only usage with the `/` designator.
- Always add new imports at the top of the file.
  The only exception is a local import that avoids a circular dependency.
- For external dependencies, use the full module import style (`import xyz; xyz.abc`) rather than `from xyz import abc`.
  Do not rename the module with `as` either.
  Write `import dandi_cache_utils`, not `import dandi_cache_utils as dandi_cache`.
- Define functions at module level, not inside another function, whenever possible.
  Pass what they need as arguments, and bind those with `functools.partial` for a caller that passes fewer, such as `run_incremental_update`.
- Prefer assigning return values to named locals before `return` when it improves readability and debugger breakpoint placement.
- Avoid excessive em-dashes, colons, and semicolons in written text such as documentation.
  Prefer breaking into separate, shorter sentences instead.
- In Markdown, give each sentence its own line rather than wrapping prose to a fixed width.
  A reworded sentence is then a one-line diff instead of a reflowed paragraph, which is what makes a prose suggestion on a pull request reviewable.
- Keep inline comments sparse.
  Explain non-obvious "why", never "what".

## Tests

Most caches have no test suite of their own: the shared library is tested in `dandi-cache-utils`, and what remains here is one operation, exercised end to end by a `--testing` run.
If a cache does grow tests:

- Ensure they pass before pushing.
- Assertion style: actual on the left, expected on the right.
- Always mark AI-generated tests with the `ai_generated` pytest marker.
- Use `pytest.mark.parametrize` wherever it reduces duplication.
- Never import private API (a leading underscore).
  Import what `dandi_cache_utils` exposes publicly.

## Verifying a change

- Locally: `uv run --project envs --extra local python code/update.py --testing`.
- Then through the real pipeline: dispatch `Update` with `testing: true` and confirm it writes `derivatives/testing_<cache_name>.jsonl` and leaves the real cache untouched.
- Once the cache has published, spot check random entries of it, as below.

### Spot checking published entries

One function in `code/update.py` answers for a single asset, so any published entry can be computed again and compared.
Clone the `derivatives` branch as the README's "Repeated use" section shows, start `uv run --project ../envs --extra local python` from `code/`, and run this:

```python
import json
import random

import dandi_cache_utils
import update

dataset = dandi_cache_utils.CacheDataset.open("<path to the clone>")
recorded = dataset.read_output_lookup()
upstream = dataset.read_input()
for content_id in random.sample(sorted(recorded), k=min(5, len(recorded))):
    try:
        computed = json.loads(json.dumps(update.compute_value(content_id, upstream=upstream)))
    except Exception as error:
        computed = repr(error)
    matches = computed == recorded[content_id]
    print(content_id, "matches" if matches else f"recorded {recorded[content_id]!r}, computed {computed!r}")
```

- It writes nothing.
- Open the dataset before calling the function.
  That is what points `dandi_cache_utils.s3` and `dandi_cache_utils.api` at the archive `cache.toml` names.
- `read_input` reads the upstream cache from the clone's `sourcedata/`, so check it out first with `git submodule update --init sourcedata/<input-cache-name>`.
  A cache whose function takes no upstream values leaves out both that line and the argument.
- Compare the JSON form, as the snippet does, because a tuple is recorded as a list.
- A failure that the `on_failure` policy wrote into the cache raises here, so it shows as the error beside the recorded value.
- A mismatch is not always a wrong entry.
  The upstream value may have changed or disappeared since the entry was recorded, and a function that now returns `NOTHING` shows as a `TypeError` about JSON.
