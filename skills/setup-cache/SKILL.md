---
name: setup-cache
description: First-time setup of a new DANDI or EMBER cache repository generated from dandi-cache/cache-template. Use when asked to set up, initialize, or specialize this cache from the template — filling in cache.toml, implementing the per-item operation in update.py against dandi-cache-utils, and removing the template scaffolding.
---

# Setting up a new DANDI cache from the template

Work through all of these steps in a single setup PR.
`<cache-name>` is the hyphenated repository name (e.g., `my-cache`); `<cache_name>` is the underscored form used for file and variable names (e.g., `my_cache`).
The same template sets up a cache of the [EMBER archive](https://emberarchive.org) as well as of DANDI.
If the repository lives in the `ember-cache` organization, it is an EMBER cache, and [An EMBER cache](#an-ember-cache) below says what differs.

## What you are and are not writing

Every cache in the organization is the same pipeline around a different operation: read one or more upstream caches, work out what is not yet recorded, do something per item, and publish JSON Lines with full provenance.
All of that except the operation lives in [`dandi-cache-utils`](https://github.com/dandi-cache/dandi-cache-utils), reaching this repository through the base container image it is built `FROM`, and in [`dandi-cache-action`](https://github.com/dandi-cache/dandi-cache-action), which is the CI that runs it.

So this repository holds **four things**, and nothing else:

| File | What it is |
|---|---|
| `cache.toml` | What this cache is: its inputs, its outputs, its entry points, its batch size, its metadata. |
| `code/update.py` | What this cache *does*, per item. Usually a few dozen lines. |
| `envs/pyproject.toml` | This cache's own processing dependencies, if any. |
| `.github/workflows/update.yml` | When it runs. |

Do **not** write, copy in, or restore any of the following.
They are the shared pipeline, and a copy here is a copy that drifts:

- an orchestration script (`code/update_pipeline.sh`) — it ships inside the `dandi_cache_utils` package, is vendored into the image with it, and the shared action extracts and runs it (`dandi-cache pipeline --path` says where any installation keeps it);
- a compression step (`code/compress.py`) — `dandi-cache compress` does it;
- a hand-written `dataset_description.json` — the repository's copy is generated from `cache.toml`'s `[description]` (`dandi-cache dataset-description --declared --output dataset_description.json`) and the build workflow fails when the two disagree, so edit the declaration and regenerate, never the file;
- argument parsing, logging setup, the incremental frontier, batch limits, testing mode, output paths, or error-log handling in `code/update.py` — all of it is in the library.

If something the pipeline does is wrong or missing for this cache, fix it in `dandi-cache-utils` so every cache gets the fix.
That is the whole point of it being there.

## 1. Fill in `cache.toml` and replace the remaining placeholders

- `cache.name` — the repository name.
  The output file, the image and the file stem are all derived from it, so most caches set nothing else under `[cache]`.
- `cache.archive` — which archive this cache describes, `"dandi"` or `"ember"`.
  It defaults to `"dandi"`, so a DANDI cache leaves it out.
  An EMBER cache sets `archive = "ember"`, and that is the one key that makes it one (see below).
  `"ember-sandbox"`, EMBER's sandbox of test data, is accepted too, but only as the exception the EMBER section describes.
  Any other value fails when `cache.toml` is read.
- `[[inputs]]` — one entry per upstream cache this one reads (see step 2).
  Only `name` is required unless the upstream publishes on a branch other than `derivatives` or under a file name that is not the underscored form of its own name.
- `format` on each input — `lookup` if the file is one single-key object per line to be merged into one mapping (the usual shape), `records` if each line is an independent JSON value, `ids` if the lines are bare scalars.
- `[description]` — `title` and `authors`.
  This is what the published branches describe the repository with: the pipeline renders it to a BIDS study `dataset_description.json` (`DatasetType: "study"`) on every run.
  Every key has a default, so filling in the authors is usually the whole job; `dandi-cache dataset-description cache.toml` prints the result.
  Regenerate the repository's copy once this section is filled in, since the template's still names `<cache-name>`:
  `dandi-cache dataset-description --declared --output dataset_description.json`.
- Replace every remaining `<cache-name>` / `<cache_name>` occurrence (README, `code/`, `containers/`), and resolve every `TODO`, such as the notification recipients if they should differ from the default.
  The one exception is the schedule in `.github/workflows/update.yml`, which step 6 turns on last.
  Not `envs/pyproject.toml`: the project name there is cosmetic, exists only so pip has something to install, and is deliberately not a placeholder.
- Write a short description of what the cache contains and how it is derived at the top of the README.

### An EMBER cache

EMBER runs the DANDI archive software with its own bucket and API, and lays its bucket out the same way.
So an EMBER cache is this same template with one key changed, and the library does the rest.

- The repository lives in the `ember-cache` GitHub organization, not `dandi-cache`.
  Generate it from `dandi-cache/cache-template` with `ember-cache` as the owner.
- Set `archive = "ember"` under `[cache]` before anything else, with a comment saying this cache describes EMBER.
  Everything below follows from it.
- Describe production EMBER from the first run, and never choose `"ember-sandbox"` yourself or ask whether to.
  The sandbox is only for a cache whose output is unusually delicate or consequential, such as one another team's dashboard reads, and only when whoever asked for the cache asks for it.
  Such a cache sets `archive = "ember-sandbox"` with a comment saying why, and an issue in its repository for the later move to `"ember"`, which is that one key.
- The library derives the organization from `cache.archive`.
  The image becomes `ghcr.io/ember-cache/<cache-name>`, and each `[[inputs]]` entry is looked for as `https://github.com/ember-cache/<input-cache-name>.git`.
  An input that lives in another organization needs its `url` set explicitly.
- Regenerate `dataset_description.json` only after setting `archive`, so its links name `ember-cache` too.
- The template's hand-written links name `dandi-cache`.
  Change them to `ember-cache` wherever they point at this cache or its inputs: the README's raw-file, `git clone` and `datalad clone` URLs, and the `org.opencontainers.image.source` label in `containers/Dockerfile`.
  In that Dockerfile's description label, write `EMBER Cache` for `DANDI Cache`.
- The shared tooling stays in `dandi-cache`, and its links do not change.
  That is the `FROM ghcr.io/dandi-cache/dandi-cache-utils` base image, the `dandi-cache/dandi-cache-action` steps in the workflows, `dandi-cache-utils` in `envs/pyproject.toml`, and the `dandi_cache_utils` module and `dandi-cache` command.
  The base image asks the caches of both organizations to rebuild when it is published.
- `dandi_cache_utils.s3` and `dandi_cache_utils.api` read EMBER's bucket (`ember-open-data`) and API once the dataset is opened.
  Never write the DANDI bucket name, region or API URL into `code/update.py`.
  Use `dandi_cache_utils.s3.BUCKET`, `REGION` and `PUBLIC_BASE_URL` where a value is needed.

## 2. Choose the input mode

1. **Upstream caches.** The usual case: one or more `[[inputs]]` entries.
   Each is cloned into the `derivatives` dataset as a DataLad subdataset and pinned via `--input` in every run's provenance, so each result records the exact input commit it came from.
   Read them with `dataset.read_input()` (one input) or `dataset.read_input("<name>")` (several).
2. **Local `sourcedata` directory.** Inputs live under the dataset's own `sourcedata/` (e.g. committed fixtures).
   Declare no `[[inputs]]` and read from `dataset.sourcedata_directory`.
3. **First-in-chain / no input dataset.** The cache fetches its own inputs over the network at run time.
   Declare no `[[inputs]]`: there is no input dataset to pin, so no `--input` provenance is declared, and the container must be able to reach the upstream source at run time.
   If those inputs come from the archive's public S3 bucket, DANDI's or EMBER's, use `dandi_cache_utils.s3` and read the `dandi-s3-network-inputs` skill before writing anything of your own.

## 3. Implement the operation

`code/update.py` arrives with the shape already written.
Fill in the one-asset function, `process` and the candidate list.

- **Write the one-asset function first.** The template calls it `compute_value`, so rename it for what it computes.
  It takes one key, and the plain values it needs as keyword-only arguments, and returns exactly what the cache records for that key.
  Raise to fail the asset, and return `dandi_cache_utils.NOTHING` to record nothing for it without counting a failure.
  It uses neither `item` nor the dataset and writes nothing, so anyone can call it by hand to check one published entry.
  Put its name and arguments into the snippet under "Spot checking published entries" in `AGENTS.md`, which stays in the cache after this skill is deleted.
  Adapt the snippet's reads and comparison to this cache too, such as `read_input("<name>")` for each of several inputs, or `read_output_ids()` for an output of bare IDs.
- **`process(key, item)` adapts that function to the batch.** It sets `item.stage` before each phase so a failure is routed to the right error log, adds whatever else that log should name to `item.context`, and returns the one-asset function's result.
  Work that needs an error log of its own, such as resolving a path to a URL, may stay a separate call in `process` before that one.
  Write it as a module-level function too, without `item`, and pass its result to the one-asset function as a keyword argument.
  Add the same call to the snippet in `AGENTS.md`, and create there any client or resolver the batch shares.
- **Keep functions at module level** whenever possible, not inside `main` or another function.
  Bind the upstream data they need with `functools.partial`, as `main` does for `process`.
  A cache with no upstream data drops the `upstream` argument and passes `process=process`.
- **Choose the failure policy deliberately.** `on_failure=dandi_cache_utils.SKIP` leaves a failure unrecorded so a later run retries it — right when the work is known to be possible and failures are transient (a network read).
  `on_failure=dandi_cache_utils.RECORD` writes `failure_value` so the item is never retried — right when the failure *is* the answer (a file that does not validate).
  Choosing the wrong one is a real bug, which is why the runner makes you say which.
- **Use the library's DANDI operations rather than writing your own**: `dandi_cache_utils.s3` (unsigned client, content-addressed blob keys, Dandiset manifests, `concurrent_map`), `dandi_cache_utils.api` (tokenless asset resolution), and `dandi_cache_utils.nwb` (remote HDF5 and Zarr readers, the structural walk, the NWB Inspector).
  Tab-completion on those modules lists exactly what they offer.
  `s3` and `api` read the archive `cache.archive` names, so the same code serves an EMBER cache.
- **A cache that rebuilds from scratch** — a derivation of its inputs with no per-item work worth resuming — uses `dandi_cache_utils.run_full_rebuild` instead of `run_incremental_update`.
  Do not reimplement incrementality it does not need.
  `run_full_rebuild` takes no `limit`, deliberately: a limit bounds work, never output, and capping the records on the way out would delete the rest of the cache from every consumer.
  A rebuild cache that does bounded work — reading manifests, fetching metadata — applies `dataset.limit(arguments.limit)` to what it *fetches*, and still publishes everything it knows.
  It has no `process`, but it still computes each record in a one-asset function, which `build` calls for every key.
- **A second entry point** (e.g. a `refresh` that re-assesses what is already recorded) gets its own script and an `[operations.<name>]` entry in `cache.toml`, plus a job in `update.yml` whose step passes `operation: <name>`.
  It imports `update` and calls the one-asset function there, never a copy of its own.
- Add this cache's processing dependencies to `envs/pyproject.toml`.
  Leave `datalad` and `datalad-container` out: they run on the runner, from the pipeline's own pinned requirements, never inside the image.
- `--testing` and `--limit` come from the shared command line; do not add your own.
  Testing mode writes `testing_`-prefixed files and can never touch the real cache, because only the outputs declared in `cache.toml` are published.
- **Declare how much work one run does.** `[operations.update] limit` is how many items a scheduled run gets through, and `dataset.limit(arguments.limit)` resolves it — never read `arguments.limit` directly, and never apply it to the published records.
  `testing_limit` beside it is the smallest batch that still exercises the operation: pick it from what one item costs, two for a cache that streams an NWB file and ten for one that reads a small object.
  Leave `limit` out only when this cache genuinely has nothing to meter — a filter or a join over inputs already in hand — and say so in a comment, so the absence reads as a decision rather than an oversight.
- **Open each file in a child process, not in the run's own.** HDF5, pynwb and the NWB Inspector keep what they allocate, so one process that opens and inspects files grows with every file, about 5 MB each, and never shrinks.
  A batch of 2500 reached 10 GB and was killed on a 16 GB runner after stalling for most of an hour, and a killed run publishes nothing, so the 2200 results it had checkpointed were lost.
  Do the opening and the analysis in a module-level function of their own, which the one-asset function calls through `dandi_cache_utils.run_isolated(function, arguments=..., timeout_seconds=...)`.
  A call by hand then has the same timeout as the batch.
  Return only plain data from the child, and size the timeout from the slowest item you saw plus a wide margin: it is for a stream that hangs, not a slow file.
  `NOTHING` is not plain data, because the runner no longer recognizes it once it has crossed back from the child, so return it from the one-asset function after the call.
  `arguments` holds positional arguments only, so bind keyword ones with `functools.partial`.
  That also works with `start_method="spawn"`, where a nested function fails with "Can't get local object".
  Import `h5py` and `pynwb` in the parent first, so each forked child inherits them instead of importing them again for every file.
  A cache that only reads small objects or metadata does not need this.
  `run_incremental_update` stops a batch and writes it if memory still gets within a quarter of the machine's, which saves the work but does not fix the growth.
- **Know how an output is stored.** Every output is kept on `derivatives` as a Zarr store, `<name>.zarr`, that only grows by appending, in plain-text chunks of at most `chunk_bytes` (48 MiB by default), so no output can outgrow GitHub's 100 MiB limit for one file and there is nothing to declare or bump. `code/update.py` is not about it: `read_output_lookup`, `write_output_lookup`, `merge_output_lookup`, `read_output_ids` and `write_output_ids` read and write it.
  A record that is a single line longer than a chunk cannot be stored; raise `chunk_bytes` in `cache.toml`, within the limit, for an output whose one entry can be that large.
  A replaced entry is a new line and the last one wins, and the library compacts the store once enough of it is superseded. A cache that rewrites its whole output every run costs nothing extra: only what changed is appended.
  Read an output by its name and never by a path under `derivatives/`, which is a store and not a file.
  The pipeline reports any file past 80% of the limit on every run, and emails it.

## 4. Verify before merging

- Locally, against the library from git: `uv run --project envs --extra local python code/update.py --testing`.
  Run with `--testing` first — it is fast and never touches the real cache — before a full local run.
- Call the one-asset function by hand on two or three assets whose answer you can confirm independently, such as from the archive's own page for the asset.
  Use the Python session that "Spot checking published entries" in `AGENTS.md` describes, and open the dataset first, as it does.
  There is no published clone yet, so open the repository root (`..`) and pass any upstream values by hand.
  A batch that completes shows only that nothing raised, not that the values are right.
- Then through the real pipeline: manually dispatch the `Update` workflow with `testing: true` and confirm it completes, writes `derivatives/testing_<cache_name>.jsonl`, and leaves `derivatives/<cache_name>.jsonl` untouched.
- When triaging a failed `Update` run that died at a push, check `git ls-remote origin derivatives dist` first: if `derivatives` already holds the run's commit, nothing was lost and the next scheduled run republishes `dist`.
  The shared pipeline retries transient push and `docker pull` failures on its own; that is pipeline infrastructure, not this cache's concern.

## 5. Remove the template scaffolding

These pieces document the template itself, not the generated cache — delete them in this same setup PR:

- The README **How it works** section — the generated cache's README should describe only the cache itself and how to consume it.
- The README **Repository setup** section (including its **Installing the skills** and **With an AI coding agent** subsections).
- `skills/setup-cache/` and its entry in the root `apm.yml` — this skill has no purpose once setup is done.
- `skills/dandi-s3-network-inputs/` and its entry in the root `apm.yml` — only if this cache does **not** fetch inputs from the archive's S3 bucket; keep it when input mode 3 uses that bucket, DANDI's or EMBER's.
- `.claude-plugin/` — the plugin marketplace publishes the template's skills, and only the template publishes it.
- The opening paragraph of `AGENTS.md`, which sends every agent to read `skills/setup-cache/SKILL.md` first.
  Replace it with a line saying the cache has been set up, linking this skill in [`cache-template`](https://github.com/dandi-cache/cache-template).
  Left as it is, it points every later agent at a file this step deletes.
- The rest of the skill packaging, depending on what is left under `skills/`.
  If a skill remains, set `name` in the root `apm.yml` to `<cache-name>`, run `apm install`, and commit the refreshed `apm.lock.yaml`.
  If none remains, delete `skills/`, `apm.yml`, `apm.lock.yaml`, `.github/scripts/validate_skills.py`, `.github/workflows/skills.yml` and the **Skills** section of `AGENTS.md`.
- The `if:` line on the `Update` and `BuildAndPush` jobs, which reads `github.repository != 'dandi-cache/cache-template'`.
  It exists so the template does not run a cache's update or publish a cache's image, and this repository is not the template, so the condition is already true and every trigger runs.
  Deleting it is tidiness rather than a fix, and leaving it costs this cache nothing.

## 6. Turn on the schedule

Do this last, after every step above and the testing dispatch in step 4 have passed.
The template ships the `schedule:` in `.github/workflows/update.yml` commented out, because its `if:` guard holds back only the template itself.
A generated cache that shipped with the schedule on ran its update every night against the placeholder `cache.toml` and mailed the failure, until its setup pull request merged.

- Uncomment the `schedule:` block and replace `TODO` with this cache's cron, in UTC.
  Pick the interval from how often its inputs change and how long one run takes.
  Pick a minute off the top of the hour, where GitHub delays schedules most, for example `"23 */6 * * *"`.
- Replace the comment above it, which describes the template, with one line saying why this interval.
- GitHub runs a schedule only from the default branch, so it starts when this pull request merges.
- After the merge, once the first scheduled run has published, spot check random entries as `AGENTS.md` describes.
