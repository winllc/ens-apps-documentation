# The assistant

New in 0.12.0 (commit `aab2c74`, not yet tagged or published at the time of writing, 26 December
2026). No earlier release has any of it.

The console can offer an assistant beside a saved configuration, on the governance pages and on a
person's own pages. It explains what is on record, tries a change out with the engine's and the
console's own simulations, and prepares **one** change for a person to look through.

- **It is off**, and an upgrade does not turn it on. Nothing about it is shown and nothing is sent
  until somebody sets it up ([Turning it on](#turning-it-on)).
- **syncd ships with no provider and recommends none.** The assistant needs a language model that
  you provide: it talks to one HTTPS address that you name.
- **It was tested against no real provider**, only against scripts that speak a provider's
  protocol. Whether your model is good enough is for you to find out, before anybody uses it
  ([Bringing it into use](#bringing-it-into-use)).
- Engines have no part in it, and every page of the console works without it.

## What it never does

On any setting, the assistant cannot approve, publish, grant, revoke or start anything. The model
writes no configuration text and has no tool that saves. It picks among names; the console writes
the lines, checks them and counts. What it prepares is saved or proposed only by a person, with a
comment and a press of a button, and the console works everything out again first.

What the model writes is shown as plain text under **In the model's words**, apart from what the
console found out itself, and it is withheld when it contradicts that: when it calls something
published, saved or assigned that is not, or vouches for an approval. No such check knows every
way to be wrong, so go by the console's part.

## What it can do

**Ask the assistant** opens it on these pages:

| Page | What it does | How it ends |
|---|---|---|
| A saved configuration version | Explains the version. Prepares one more attribute for a publication, or one new attribute of a view put together from two it has (such as `Doe, Jane`). Checks and simulates the change | **Save reviewed change** makes a new, unpublished version |
| **Access search** | Says why somebody has something: the assignments, requests, roles and inventories on record, each with its state and date | Nothing is changed |
| A role | Explains the role. Prepares another membership rule of one attribute and one value, or none, and counts who would get and lose the role | **Propose reviewed change** makes a proposed version, which somebody else approves |
| **Policies** | Drafts a separation-of-duties policy from two lists of entitlements and counts who holds one of each now | **Open it as a new policy** fills in the page's form; a person saves it there |
| **Access reviews** | Counts what a campaign of a saved definition would hold, and the items that nobody could review | The page's own forms |
| **My access** | Lists what the signed-in person was given, what is on its way and what they asked for | Nothing is changed |
| **Request access** | Finds an entry of the person's catalog and a number of days | **Fill in the form**; the person writes the reason and submits |

Everything else is done on the pages themselves, which have none of these limits.

### On a configuration

It does not remove or change an attribute, and does not touch views, sources, joins, connections,
schedules, thresholds or any other rule. It leaves out attributes with several values, references,
attributes that are sensitive or made from one that is, targets that are not directories,
configurations with package files, and publications in report mode. A new attribute of a view can
be named only `displayLabel`, `displayName`, `fullName`, `directoryName` or `listingName`, where
nothing goes by that name yet.

A prepared change cannot be saved from the assistant, and the page says why, when

- the configuration does not compile, a test fails or a golden file differs, or the license does
  not cover something in it;
- the engine cannot be asked, was restarted meanwhile, or has a source that is being read, failed,
  is new or needs recovery, or deletes that are held back;
- entries would be created, renamed or deleted, or more entries modified than
  `SYNCD_ASSISTANT_MAX_MODIFIES` allows;
- it builds on a version that is only saved, and a rule of that version uses a secret value of the
  environment: a simulation is not given the value, so its counts would not be those of a publish;
- it is a new attribute of a view and anything at all would change at a target.

The new version is one like any other: it goes to Git and to approvers as the editor's does, and
whoever saved it cannot approve it
([Four eyes](admin-guide.md#configuration-approval-four-eyes)).

### In governance

The answers follow the same roles and scopes as the pages. What is outside a governance
administrator's scope is left out without a hint that there is more. Counts are those of the
page's own simulation, as of the moment they say, and are marked **Out of date** once the engine
they were read from gets another configuration. With `CONSOLE_WEBHOOKS_ENABLED=false` the console
does not watch the engines, so a configuration applied on an engine's host marks nothing.

Nothing it says means that access is right: it says what is on record. How recent the inventories
are is part of the answer.

### Sync and governance evidence

With the assistant on, **Beside governance** at a publication on the engine's page, and **Beside
its engine** at a system in the Catalog, open **Sync and governance evidence**: after a
configuration was published, what each side knows of one engine and one system. It shows what the
engine runs, what it writes and holds back, whether the two are connected, and when people and
accounts were last read. **No model is asked and nothing leaves the console.** Each part is read
with the account's own rights; the numbers are of different moments and are not to be added up.

## Who is offered what

The assistant gives nobody a right. Each step asks for the role that the page itself asks for, when
it is offered and again when it is carried out.

| On | From mode | What | Who |
|---|---|---|---|
| A configuration | `advice` | Explain a version | Administrators and designers of that engine |
| | `simulate` | Prepare, check and simulate a change | The same |
| | `propose` | Save it as a version | The same |
| Access search, a role | `advice` | Explain | Administrators, auditors and governance administrators of everything; governance administrators on a scope, for what is in it |
| A role | `simulate` | Count whom a rule reaches | Administrators, auditors and governance administrators, each of everything |
| | `simulate` | Prepare the rule | Administrators and governance administrators, each of everything |
| | `propose` | Propose it as a version | The same |
| Policies, access reviews | `simulate` | Draft and count | Administrators, auditors and governance administrators, each of everything |
| My access | `advice` | What is on record | Everybody who is a person in governance and not terminated, about themselves only |
| Request access | `simulate` | Fill in the form | The same |

- Operators and viewers of engines are offered nothing.
- It takes a person who is signed in: an API token is refused, whatever its scope.
- There is no list of accounts that may use it. To begin with few people, begin on an engine that
  few people design, or on a console of its own.

### Licence

Governance and a person's own access need the [Governance pack](licensing.md). The assistant on
configurations needs no pack.

## What is sent, and what never is

The panel says what leaves the console, and to which host, before the first request.

**Sent to the provider:**

- what is wanted (explain, count or prepare), and choices from a short list, such as a policy's
  severity;
- the names of common attributes, such as `department` or `telephoneNumber`. Everything else gets
  a label that means something in that one run only: publications, views, people, accounts,
  systems, entitlements, roles, access reviews and the value of a rule;
- counts, and the console's own codes for what it found, such as "assigned";
- the person's own words, only with `SYNCD_ASSISTANT_FREE_TEXT=true`.

**Never sent:** the configuration's text, connections, environment values, records, entries,
names, logins, tickets, reasons, sample values, and what engines and tests report in words. What a
person types is the one exception, with the limits below.

### Personal data, and `SYNCD_ASSISTANT_FREE_TEXT`

`SYNCD_ASSISTANT_FREE_TEXT` decides whether what people type is sent at all. It is **off** by
default: people then pick from lists, and their words stay in the console.

When it is on, the console looks through the words first. Names that the configuration uses or
that governance has on record (people, accounts, systems, roles, entitlements, workflows and the
like) are replaced by labels. When the words seem to hold a secret, an address or somebody's
details, nothing is sent. This check has limits. These are sent as typed:

- a first or last name alone, unless the answer is about that person: names are recognised in full
  only;
- a name the console does not know, such as that of somebody in no identity source;
- the name of an engine, and of a console account that belongs to no person;
- other values of a person's record that are not numbers;
- **on an engine's configuration page, every person's name.**

Leave the setting off where that matters.

What the provider keeps of what it receives, for how long, where, and whether it may train on it
is between you and the provider. syncd can neither see nor limit it: agree on it first.

## Turning it on

These settings of the console are the least it takes. The whole table, with defaults and limits,
is in [Configuration](configuration.md#assistant-settings).

```sh
SYNCD_ASSISTANT_ENABLED=true
SYNCD_ASSISTANT_ENDPOINT=https://models.example.com/v1/chat/completions
SYNCD_ASSISTANT_MODEL=example-model
SYNCD_ASSISTANT_API_KEY_FILE=/etc/syncd/assistant-key
```

On a host they go into `/etc/syncd/console.env`; in the chart they are the `console.assistant`
values, with the key in a Secret of your own. Restart the console after a change. The key's file
is read for every run, so a new key needs no restart. With several consoles on one database, set
the same on each.

| Setting | Values |
|---|---|
| `SYNCD_ASSISTANT_MODE` | `advice` (the default) reads and explains; `simulate` also prepares and simulates; `propose` also lets a person save or propose |
| `SYNCD_ASSISTANT_DOMAINS` | `sync` for configurations, `governance` for the governance pages, `self` for My access and Request access. All three by default |

A missing or wrong setting does not stop the console. The assistant is then unavailable, and its
panel names the setting.

**What the provider has to speak:** OpenAI's *Chat Completions* with function calling, as `POST` to
exactly the address you give, with the key as `Authorization: Bearer`. A provider that wants
another protocol, another header, or `max_completion_tokens` in place of `max_tokens` needs a
gateway of yours in between. Redirects are not followed, and the console does not use
`HTTPS_PROXY`: the way out has to be open to that one host. A private certificate authority goes
into `SYNCD_ASSISTANT_CA_FILE`.

A proxy in front of the console must wait longer than a run may take (90 seconds by default);
ingress-nginx gives up after 60 unless told otherwise.

## Limits and cost

- One account has one run at a time. `SYNCD_ASSISTANT_MAX_PARALLEL` limits one console and
  `SYNCD_ASSISTANT_DEPLOYMENT_PARALLEL` all of them together. Past a limit the answer is 429 at
  once; nobody is queued.
- The day's tokens are limited for one account (500,000) and for all together (5,000,000), counted
  from midnight UTC over all consoles. A run puts aside the most it can use before it starts,
  61,440 tokens with the defaults, and the provider's own count takes its place at the end. Where
  the provider gives no count, or a request broke off, the most it can have been is charged.
- **What it costs is what your provider charges for those tokens.** Work out the day's limit at
  your provider's rates before you turn it on. The Users page shows what was used today; the
  console's database keeps runs, requests and tokens by day and account for 40 days
  (`assistant_usage`), and not what was asked.
- The console's metrics (`syncd_console_assistant_...`) are listed in the
  [API reference](api-reference.md). They count what one console did.
- Within the limits, other requests to the console did not get measurably slower in one test with
  10,000 and with 100,000 people. With 100,000 people and twice as many asking as may at once,
  they took 11 to 28 % longer. That test used a script for a model.

## Stopping it

An administrator of everything stops it for every console of the database at once, on the
**Users** page under **Assistant** (**The assistant may**: *Nothing: stopped everywhere*). On a
console's host the command does the same:

```sh
syncd-console admin assistant               # how it stands, and what was used today
syncd-console admin assistant --set off     # stop it
```

It needs the console's settings, to find its database. With the packages:

```sh
sudo systemd-run --wait --pipe --collect \
  -p User=syncd-console -p Group=syncd-console -p EnvironmentFile=/etc/syncd/console.env \
  -E CONSOLE_DATA_DIR=/var/lib/syncd/console \
  /opt/syncd/current/bin/syncd-console admin assistant --set off
```

On Kubernetes: `kubectl exec -n syncd deploy/syncd-console -- syncd-console admin assistant --set
off`.

No restart is needed. Runs under way end within seconds, no console sends another request, and
what waited to be saved or proposed has ended for good, also when the assistant is allowed again.
What was saved or proposed before stays, as a version like any other. The switch has the same
steps as the mode (`off`, `advice`, `simulate`, `propose`) and never allows more than a console's
own settings do.

A key that the provider refuses is not a stop: prepared changes can still be saved. The
[troubleshooting](troubleshooting.md) page covers an assistant that does not answer.

## What is kept, and audited

| What | Where | How long |
|---|---|---|
| Questions, answers and what the model was sent | Nowhere in syncd: the page has them until it is left | |
| A prepared change that waits | The console's database, encrypted with its master key | Until it is saved, discarded or over (`SYNCD_ASSISTANT_PROPOSAL_TTL_SECS`, 30 minutes) |
| That there was one: whose, of what, and how it ended | The console's database | `SYNCD_ASSISTANT_RECEIPT_DAYS` (7) after its end |
| Runs, requests and tokens by day and account | The console's database | 40 days |
| The audit records below | The audit log | As long as the rest of it |

| Audit action | When |
|---|---|
| `assistant.run` | Each run: its outcome, how much was used and how long it took. A run whose console was killed is recorded as failed, `console_lost`, with the note that requests may have been sent |
| `assistant.proposal.create`, `.confirm`, `.discard` | A change was prepared, saved or proposed, or discarded |
| `settings.assistant` | The switch was changed: by whom, and how many prepared changes it ended |
| `config.save`, `governance.role.proposed` | What came of it, with the prepared change it came from |

## Bringing it into use

Each stage is a setting, and going back is the same setting. You can stay at any of them.

| Stage | Setting | Before the next one |
|---|---|---|
| 0. Installed | None | No page mentions an assistant; publishing and requests work as always |
| 1. The model | Not on your console | Ask your model the evaluation set in syncd's source repository: made-up instructions, more than half of which it should decline or ask back about. It costs about 300 requests at the provider. Repeat it when the provider replaces the model |
| 2. Explaining and trying out, on a test system | `advice`, then `simulate` | The panel names the host you expect; look at what really leaves, at a gateway of yours; each role sees what the table above says; stop it in the middle of a request; replace the key; block the way to the provider |
| 3. Saving and proposing, for a few | `propose`, with configuration approval on | Two people compare the first versions saved with the ones before; whoever saved cannot approve; publish one and go back |
| 4. For everybody whose role allows it | The same | The cost of a day is agreed, alerts are in place, and those who get them know how to stop it |

Decide first which provider and what it may keep, whether free text may be sent, which domains are
on (`self` is for everybody who signs in), what a day may cost, and who stops it. The rollout guide
in syncd's source repository (`docs/ASSISTANT-ROLLOUT.md`) has the full checklists, the metric
queries and a page to write the decision down.

## Known limits

- A model can still be wrong in ways that no check notices. Two people should look at a change
  before it is published.
- Stopping the assistant is kept in the console's database: after a restore of an older backup the
  switch is as it was then. Set `SYNCD_ASSISTANT_ENABLED=false` as well where that matters.
- To be rid of it, turn it off and stay on 0.12.0. An earlier console does not start on the
  database of this release (see
  [Rolling back](install.md#rolling-back-0120-to-0110)).
