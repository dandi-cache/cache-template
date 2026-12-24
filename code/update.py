"""Update the <cache-name> DANDI cache.

Everything shared with the other caches -- the argument parsing, the logging, the incremental
frontier, the batch cap, the failure handling, the output paths, and testing mode -- comes from
`dandi_cache_utils`, which the runtime image carries. What remains in this file is only what makes
this cache different from its siblings.
"""

import functools

import dandi_cache_utils


def compute_value(content_id: str, /, *, upstream: dict) -> object:
    """Compute exactly what this cache records for one content ID.

    Everything it needs arrives as an argument. It uses neither the batch's `item` nor the dataset
    and writes nothing, so it can be called by hand to check one published entry, as "Verifying a
    change" in `AGENTS.md` shows.
    Raise to record a failure; the `on_failure` policy below decides what that means. Return
    `dandi_cache_utils.NOTHING` to record nothing for this content ID without counting it as a
    failure.
    """
    raise NotImplementedError("TODO: implement this cache's per-item operation.")


def process(content_id: str, item, /, *, upstream: dict) -> object:
    """Run `compute_value` as one item of a batch.

    Set `item.stage` before each phase of the work so a failure is routed to the right error log.
    """
    item.stage = "doing the work"
    value = compute_value(content_id, upstream=upstream)
    return value


def main() -> None:
    dataset, arguments = dandi_cache_utils.open_dataset()

    # The universe of items this cache could record. Usually the keys of its upstream cache, often
    # filtered by something that upstream already determined.
    upstream = dataset.read_input()
    candidates = list(upstream)

    dandi_cache_utils.run_incremental_update(
        dataset,
        candidates=candidates,
        # The runner passes only the key and `item`, so `partial` is what gives a module-level
        # function the upstream data.
        process=functools.partial(process, upstream=upstream),
        # From `[operations.update]` in cache.toml: how many items this run works through.
        limit=dataset.limit(arguments.limit),
        # `SKIP` leaves a failure unrecorded so a later run retries it -- right when the work is
        # known to be possible and a failure is almost always transient. `RECORD` writes
        # `failure_value` so the item is never retried -- right when the failure is the answer.
        on_failure=dandi_cache_utils.SKIP,
        # Named error logs per phase of the work, so a week of failures stays triageable.
        stages={"doing the work": "processing_errors.txt"},
        # Write the partial result every N items, so a run killed mid-batch keeps what it did.
        checkpoint_every=50,
    )


if __name__ == "__main__":
    main()
