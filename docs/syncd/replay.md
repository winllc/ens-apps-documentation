# Replaying and explaining the past

This page describes replays and explanations as they are in 0.11.0 (tag `v0.11.0`, commit
`feca3d6`, the latest release published), which brought them, and in 0.12.0 (commit `aab2c74`, not
yet tagged or published at the time of writing, 26 December 2026). Both are part of Core
([Licensing](licensing.md)).

Two questions come up after the fact: *what would another configuration have done with what
happened last week?*, and *why does this person have, or no longer have, this account?*

| | Answers | Needs |
|---|---|---|
| [Replay](#replaying-an-interval) | What the engine's rules made of an interval, and what a candidate configuration would have made of the same input | Recording (`engine.replay`) on since before the interval |
| [Explain](#explaining-a-person) | What happened to one person over an interval, in order, and what the engine did not keep | Nothing; more is known with recording on |

Neither writes anything to a target or to the engine's own data about people, and neither asks a
source or a registry again.

## Recording

Recording is off until the configuration has the section:

```yaml
engine:
  replay:
    keep_days: 30          # how long what is recorded is kept
    base_every_hours: 168  # how often a base copy of the store is taken
    record: true
    jobs: true
```

| Key | Default | What |
|---|---|---|
| `keep_days` | 30 | Days of recording kept, 1 to 3,650 |
| `base_every_hours` | 168 (a week), or `keep_days` when that is shorter | Hours between base copies. `keep_days` × 24 divided by this may be 1,000 at most |
| `record` | `true` | `false` records nothing new. What was recorded expires |
| `jobs` | `true` | `false` refuses new replays. Recording goes on |

The engine then keeps:

- **A journal, in its store**: the records each source sent and the answers the registry gave, in
  the order they were applied, and each configuration applied.
- **Base copies**, under `<data_dir>/replay/bases/`: a copy of the store with a `manifest.json`
  each. A replay starts from one.

### What is not kept

- **Passwords** are never recorded, and nor are the secrets of a configuration: the values of keys
  that name secrets, and any text that holds a value the environment file marks secret.
- **Sensitive fields and hash keys** are recorded as keyed digests, never as their values. A
  replay can tell that such a value changed, not what it was.
- **Base copies are not in backups.** A base copy is a copy of the store, so it is as sensitive as
  the store: protect the data directory accordingly.

### Disk use

- **The journal** takes about 280 bytes per change before compression: 268 MiB per million changes,
  measured with people of ten attributes.
- **A base copy** shares the store's files when it is taken, and costs little then. As the engine
  rewrites its files the copy keeps the old ones, so in time each can take as much room as the
  store. With the defaults about six are kept: allow for up to six times the store.
- Applying a change takes about 3 µs more in the engine.

`keep_days` is applied every minute. The newest base copy that is at least `keep_days` old stays,
since the days still kept are replayed from it. Older copies go, with the journal before that copy.
[`SyncdDiskSpaceLow`](operator-guide.md#alert-rules) covers the data directory.

### When the record has a gap

A replay needs an unbroken record. The engine notes a gap, and takes a new base copy, when
recording begins, when the store was restored from a backup or taken over by the other engine of a
pair, when something wrote to the store while the engine was stopped, and when an identity is
erased. An interval with a gap in it cannot be replayed, nor one with a
[view rebuild](master-user-record.md#rebuilding-a-views-correlation) or a hash key's rekey in it:
choose one that begins later or ends earlier.

**Erasing an identity** (`syncd identity erase`, or the ledger's `retain_for`) also erases it from
the record. The journal's entries about its records are replaced, and the base copies taken before
it, which hold the person's data, are deleted within a minute. The time before the erasure can no
longer be replayed.

### Turning it off

Set `record: false`, or remove the section. Nothing the engine published changes. What was
recorded expires under `keep_days`, or after 30 days when the section is gone. In 0.11.0 the last
base copy and its journal stayed on disk for good; 0.12.0 deletes them once the last recorded
change is that old, within minutes of the upgrade if recording has been off for longer.

## Replaying an interval

```bash
syncd replay coverage --from 2027-03-01T00:00:00Z --to 2027-03-02T00:00:00Z
syncd replay start --from 2027-03-01T00:00:00Z --to 2027-03-02T00:00:00Z --wait
syncd replay start --from 2027-03-01T00:00:00Z --to 2027-03-02T00:00:00Z --candidate new.yaml --wait
```

| Command | What it does |
|---|---|
| `syncd replay coverage --from T --to T [--json]` | What the record holds for the interval. Exits 0 when it can be replayed, 1 when not |
| `syncd replay start --from T --to T [--candidate FILE] [--reveal] [--requested-by WHO] [--wait] [--json]` | Replays it. With `--wait`, follows it to its end and shows it, and exits 0 when it completed with its baseline verified, 1 otherwise |
| `syncd replay show ID [--json]` | A replay and its result, with the same exit codes |
| `syncd replay list [--json]` | The replays kept, newest first |
| `syncd replay cancel ID` | Stops one at its next step. It is `canceling` until then, and `canceled`, with no result, after |
| `syncd replay expire ID` | Deletes a result now. The record of who asked for it stays |
| `syncd replay explain VIEW ENTITY --from T [--to T] [--reveal] [--json]` | See [Explaining a person](#explaining-a-person) |

Times are RFC 3339. The commands need the running engine.

### Look at the coverage first

`coverage` lists each input the interval needs (the base copy, source changes, configurations,
lookups, the registry's answers, approvals, sensitive fields, group membership, erasures, history)
as complete, partial, missing or not used. It names what cannot be trusted, and says whether the
interval can be replayed and its result checked. A replay it says no to is refused with the same
reasons.

### The baseline, and whether it is verified

A replay takes the newest base copy from before the interval, applies the recorded changes and
configurations to a scratch copy of it, and compares each person at the end with what the
engine's history says they were. The result is **verified** only when every one matches. A person
whose history does not reach back counts as unknown, not as a match.

An unverified baseline means the record cannot reproduce what happened, and then nothing can be
said about another configuration either. The usual cause is a gap in what was kept: an entity's
history pruned by `keep_per_entity`, or, from 0.12.0, a time before a view was rebuilt, which 0.11.0
reported as people who differ.

### Comparing a candidate

With `--candidate`, a second copy gets the same changes under the configuration in the file. Over
a verified baseline the result lists each person who would differ: which attributes, which
publications they would be in, and from when. The engine renders the file with its own environment
file, and connects to nothing the candidate names.

What the candidate hides cannot be shown by leaving an attribute out of its sensitive list: the
running and the recorded configurations' sensitive attributes stay hidden, and so do DNs built
from one.

### Limits

- **One at a time**, beside simulations, dry runs, key profiles and comparisons of join rules. A
  busy engine refuses, naming what runs.
- **Change safety is not applied.** A change that waited for an approval is replayed as released,
  and the coverage says so.
- **Group membership is computed, not checked**, and is marked partial.
- **Links are not checked.** A replay that joined a record to another person with the same values
  still verifies.
- An interval ends with the commit it ends in: a batch is never replayed in part.
- An interval with more than 10,000 gaps, configurations, notes or erasures since its base copy is
  refused. So is one whose base copy was taken during a full sync whose beginning is no longer in
  the journal.
- **Attributes no longer sensitive** were recorded as digests. From 0.12.0 `coverage` lists them as
  untrusted; 0.11.0 compared digests with values and showed differences that were none. Base
  copies that 0.11.0 took do not carry what 0.12.0 needs for this, so a replay that starts from one
  can still miss it.
- It needs `SYNCD_DRY_RUN_MIN_FREE_MB` (1,024 MiB) free in the data directory.

A result is kept seven days. The record of the replay (who asked, when, the interval, the
candidate's SHA-256 and the counts) stays until fifty newer ones push it out. A result is marked
**stale** when the record of its interval has changed since. A reload or a stop of the engine ends
a running replay as `interrupted`: start it again. An erasure ends one too, and deletes results
made before it.

## Explaining a person

In the console, open the person in the [explorer](user-guide.md) and choose **Explain**. On the
command line:

```bash
syncd replay explain people 0123456789abcdef0123456789abcdef --from 2027-03-01T00:00:00Z
```

The answer lists in order what happened to the person, and to the relationships their access rests
on. Each item has a label that says how it is known:

| Label | Means |
|---|---|
| **observed** | A source sent it, a target answered it (an export, a failed one, drift found), an operator did it, or a configuration was applied, with its changed lines |
| **inferred** | The engine computed it: a change of the person's attributes, a join or an unjoin |
| **simulated** | In the console, a difference a replay found for this person under a saved configuration version |
| **missing** | The engine did not keep it. It is listed, never filled in |

It also gives the person's publications, groups and relationships at both ends of the interval.
Those are **inferred from today**: the records the engine holds now, under today's rules, as they
would be judged at that instant. A record or a rule that changed since reads as it is now. For
what was there then, read the history and the exports, which are observed.

`syncd replay explain` exits 1 when something is missing. These are the usual reasons:

- the person's history was pruned, or begins later than the interval
  ([Entity history](operator-guide.md#entity-history));
- recording was off, so what the sources sent and the configuration in force are not known;
- the person has more than 64 source records: the first 64 are given.

One answer reads at most 5,000 history entries and gives at most 1,000 events: 500 per source
record, 50 configurations, 200 changed lines of each. Past that it says that more happened: narrow
the interval.

### In the console

The **Explain** page also says whether the interval can be replayed. From it an operator starts a
replay with the recorded rules, and one who is also a designer, with a saved configuration version.

**Download evidence** saves the explanation, with the replay's differences for this person, as one
JSON file that says what each label means. It is refused once the replay's result has expired: start
the replay again.

The console asks the engine for this. An engine older than 0.11.0 cannot answer, and the page says
to upgrade it.

## Who may do what

| Action | Control API tier | In the console |
|---|---|---|
| Coverage, and an explanation | `read` | Whoever may see that engine's views |
| Starting, reading, listing, cancelling and expiring a replay | `operate` | Operators of the engine. To start one with a saved version, a designer too |
| Sensitive values (`--reveal`) | `operate`, and `api.reveal_sensitive` on the engine | Whoever may reveal them in the explorer |

- **With an API token**, starting a replay with a saved version needs `configs:write`. A token that
  reads a replay gets its counts, not who differs.
- A revealed result stays hidden from a reader who may not reveal, whoever started it. Digests stay
  digests.
- **The audit trail** has `explore.explain`, `explore.reveal`, `engine.replay.start`,
  `engine.replay.read`, `engine.replay.cancel`, `engine.replay.expire`, and `data.exported` for the
  evidence file.

See [Control API access](operator-guide.md#control-api-access) for the tiers.
