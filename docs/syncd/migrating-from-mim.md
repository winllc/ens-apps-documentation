# Migrating from Microsoft Identity Manager

From 0.11.0 syncd reads the configuration exports of Microsoft Identity Manager (MIM) 2016 and helps
you plan a move away from it. It lists what the exports hold, drafts a syncd configuration from
what they prove, compares what the draft would write with what MIM keeps in the target today, and
checks that no attribute has two writers while you cut over. It does not migrate MIM for you: custom
code is listed for a person to rewrite, and an operator runs the cutover.

This page describes syncd 0.11.0 (tag `v0.11.0`, commit `feca3d6`, the latest release published) and
0.12.0 (commit `aab2c74`, not yet tagged or published at the time of writing, 26 December 2026), which
changes only the limits of the [comparison](#compare-the-two-systems). Everything here is in the Core
pack.

!!! warning "Tested on synthetic exports only"
    The import has been tested only on files written for syncd's own tests, in the documented shape of
    MIM 2016 exports. **It has not read a real export yet**, and the cutover was rehearsed against a mock,
    not against MIM. Treat every result as unverified, and plan for the first real run to need
    changes.

## The steps

| Step | What you run | What it writes |
|---|---|---|
| [Inventory](#inventory) | `syncd migrate mim inventory` | Nothing |
| [Draft](#draft-a-configuration) | `syncd migrate mim translate` | A draft configuration file, every publication in report mode |
| [Compare](#compare-the-two-systems) | `syncd migrate compare`, or the console's **Parity** page | Nothing in either system |
| [Cut over](#cut-over) | `syncd migrate cutover check`, and your own change procedure | The check writes nothing |

The commands contact nothing, and need no running engine. Run them on any machine that has the
`syncd` binary.

## Inventory

Export the configuration from MIM's Synchronization Service Manager:

- **Metaverse:** File > Export Metaverse Configuration, which gives `MV.xml`.
- **Each management agent:** Actions > Export Management Agent, one XML file per agent.

```sh
syncd migrate mim inventory MV.xml MA-*.xml
syncd migrate mim inventory --format json MV.xml MA-*.xml > inventory.json
```

The report lists each file with its SHA-256, export date and server; the metaverse's object types,
import flows with their precedence, and deletion rules; each agent's schema, joins, projections,
export flows, deprovisioning and run profiles; and every rules extension the configuration names.
Each issue gives its file, line and column.

The inventory must be complete before you go on. A duplicate agent, an agent the metaverse reads from
that no file holds, a flow naming an object type the schema does not have, or a refused file is an
error. The command exits `0` when the set is complete, `1` when it is not and `2` when a file cannot
be read.

- **What is refused:** a document type declaration, an entity other than XML's own, an XInclude, an
  encoding other than UTF-8 or UTF-16, an unknown namespace, and a format version other than `1`.
- **Limits:** 32 MiB a file (`--max-file-mb`), 256 MiB and 500 files together.
- **Secrets:** passwords, encrypted values and settings whose names mark them as secrets are left out,
  and the report counts them. They are recognised only by those markers and names, so read an
  inventory before you share it.

## Draft a configuration

```sh
syncd migrate mim translate MV.xml MA-*.xml
syncd migrate mim translate --hints hints.yaml --draft draft.yaml MV.xml MA-*.xml
```

Only what the export proves is translated. The draft is checked as `syncd validate` checks a
configuration, and is written only when it is valid, with `--draft`, to a file that does not exist
yet. **Every publication in it is in report mode**, and nothing is published. The command exits `0`
with a valid draft, `1` when the inventory is incomplete or the draft is not valid, and `2` when a
file cannot be read or a hint is malformed.

Each item of the inventory appears once in the report, in one of four classes:

| Class | Points | Meaning |
|---|---|---|
| exact | 1 | The draft does what the export says: check it once |
| review required | 3 | Translated, with a difference or an assumption a person must confirm |
| manual rewrite | 8 | Not translated: a person writes the replacement (code, a secret, a schedule) |
| unsupported | 13 | Not translated: syncd has no equivalent, or the export does not say what it does |

The sum of the points is the workload estimate. Points are a relative size, not hours. Each manual
rewrite and unsupported item opens a blocking task: keep the draft in report mode until all are done.

What to look at in the draft:

- **Code is never translated.** A scripted flow, join resolution, deletion rule or deprovisioning, and
  every rules extension, metaverse extension and extensible connector, is a manual rewrite.
- **Who gets an account is code in MIM.** Until you give a reviewed replacement, each publication's
  `filter` is `"false"`, so it exports nothing, and its DN names an `OU=REVIEW`.
- **Joins** compare exactly as written (`case_insensitive: false`). Loosen that only after checking how
  MIM compares the attribute.
- **Precedence** follows MIM's order. It is review required, because an empty text counts as a value in
  syncd. Attributes with manual or equal precedence have no flow in the draft.
- **Deprovisioning** becomes `delete` only for a declared `delete-object`. Anything else becomes
  `disown`, so that no account is deleted on an assumption.
- **Passwords and accounts** are left as `{ env: NAME_PASSWORD }` references and `REVIEW` placeholders.

### Hints

A hints file gives reviewed replacements for code, under the names the report uses:

```yaml
scripts:            # a scripted flow's script context: a CEL expression
  cd.person:mail->mv.person:mail:
    expression: lower(source.mail)
    reviewed_by: J. Smith, against HRExtension.cs MapMail
provision:          # a publication: its filter
  ad_user:
    expression: e.employeeStatus == "active"
    reviewed_by: J. Smith, against MVExtension.cs Provision
dn:                 # a publication: its DN template
  ad_user:
    expression: CN={sAMAccountName},OU=Staff,DC=example,DC=com
    reviewed_by: J. Smith
```

Every hint needs an `expression` and `reviewed_by`. A hinted item stays review required: the draft
records whose claim it is.

Import the draft into the console as a configuration version like any other (see the
[User guide](user-guide.md)), complete it, and run it in report mode (see
[Report mode](change-safety.md#report-mode)). The source repository has an example,
`examples/mim-migration.yaml`.

## Compare the two systems

The comparison takes two LDIF files and a specification, and reports where they differ:

- **The baseline** is an export of the target as MIM keeps it, for example
  `ldifde -f baseline.ldif -d "DC=example,DC=com" -r "(|(objectClass=user)(objectClass=group))"`.
- **The candidate** is what syncd would write for the same people: the `expected/*.ldif` of a
  [golden run](config-as-code.md#golden-file-tests) of the draft, or what an engine running the draft
  in report mode would export. Put several files into one.
- **The specification** says what to compare:

```yaml
version: 1
baseline:
  name: MIM's Active Directory export
  watermark: 2026-12-01T09:00:00Z     # when the export was taken
  entries: { user: 3, group: 2 }      # what the export reported: the evidence that it is whole
candidate:
  name: syncd draft, report mode
  watermark: 2026-12-01T09:00:00Z
clock_skew_seconds: 300               # the default; from 0.12.0 at most a year (366 days)
max_gap_seconds: 86400                # the default, one day
objects:
  user:
    object_class: user
    key: employeeID                   # the same on both sides
    target_key: sAMAccountName        # another value with the same key is a rename
    attributes: [displayName, givenName, sn, mail, department]
    case_insensitive: [mail]
    account_state: userAccountControl # bit 2 set means disabled
  group:
    object_class: group
    key: displayName
    members: member                   # resolved to keys on each side
    member_of: user
    privileged: ["Domain Admins"]     # a change of members here is high impact
sensitive: [user.mail]                # shown masked
exclude:
  - object: user
    attribute: userAccountControl
    reason: the draft does not set account state yet
explain:
  - object: group
    key: Domain Admins
    member: E1002
    reason: added on purpose, change CHG-1042
    approved_by: J. Smith
```

```sh
syncd migrate compare --spec parity.yaml --baseline baseline.ldif --candidate candidate.ldif
syncd migrate compare --spec parity.yaml --baseline baseline.ldif --candidate candidate.ldif \
  --source-changes changes.csv --remediation remediation.csv --format json > parity.json
```

It exits `0` when the two agree well enough to recommend going on (**ready**), `1` when they do not and
`2` when a file cannot be read.

**What it reports.** Entries are paired by key, not by DN. Each difference is one row, with a status:

| Status | Meaning |
|---|---|
| different | Both sides have it, with other values |
| absent | One side lacks the entry, the value or the membership |
| excluded | Left out on purpose, with the reason |
| unknown | It could not be compared: a duplicate or missing key, a member that is no entry of the export, a value given in part |

A row's impact is **high** for an entry missing on either side, a privileged membership gained or lost,
an account the candidate would enable, and every unknown; **medium** for a rename, another membership
or an account the candidate would disable; **low** for an attribute value.

**Differences you can account for.** `--source-changes` takes lines of `key,changed_at`: a change
between the two watermarks explains a difference as timing. An `explain` entry marks the rows it
matches as explained, with its reason and approver, and they stay in the report.

**What stops a ready recommendation:** a baseline whose `entries` are not declared or do not match, or
that gives values in part; a candidate whose declared `entries` do not match; watermarks further apart
than `max_gap_seconds`; any unknown; and any open high-impact difference. Open medium and low
differences do not stop it. They go on the remediation list, which holds no key, DN or value, so you
can hand it to somebody who may not see people's data.

### The Parity page

Designers of an engine can make the same comparison in the console, on the engine's **Parity** page,
from three files and a name. The console keeps the result, not the files. Rows are shown masked; only
somebody whose roles on the engine may reveal sensitive attributes sees keys, values and notes, and
each such read is audited. Downloading the remediation list is audited as an export.

- **Limits:** 32 MiB for the three files together, one comparison at a time (another is answered `503`),
  the first 100,000 rows with the most consequential first, and 20 comparisons for each engine. The
  command line takes files of up to 256 MiB each (`--max-file-mb`).
- **Memory** grows with the files: two of 5.7 MB each took about 200 MB.
- **How long results are kept:** 30 days, or until a designer deletes them. From 0.12.0 the console
  deletes old ones at its start and once a day; up to 0.11.0 only when somebody opened that engine's
  Parity page or made another comparison.
- **Behind nginx**, the file that ships with 0.11.0 refuses more than 2 MB with a `413` page. The one that
  ships with 0.12.0 admits 32 MiB, but an upgrade does not change your copy: take over the `location`
  for `/api/v1/engines/<id>/parity`.

The same comparison can check an [IdentityIQ import](migrating-from-iiq.md) independently of the
console's parallel run.

## Cut over

A cutover moves the attributes of one connector from MIM to syncd, a few at a time, and never has two
systems write the same attribute. syncd checks the plan. It does not stop or change MIM, and an
operator takes each step under an approved change.

### Who writes what

One file for each connector names the one writer of every attribute:

```yaml
version: 1
connector: ad                      # the target, as the configuration names it
publication: ad_user               # the publication that writes it
legacy:
  name: MIM                        # what reports call the system being replaced
  agent: AD                        # its management agent in the export
  object_type: user
keys: [employeeID, sAMAccountName] # matched on, never changed
lifecycle: legacy                  # who adds and removes the entries: legacy or syncd
attributes:
  displayName: legacy
  department: syncd
  mail: syncd
  userAccountControl: legacy
  unicodePwd: legacy
  extensionAttribute5: frozen      # nobody writes it until it is given to one
```

```sh
syncd migrate cutover check --matrix matrix.yaml --config syncd.yaml \
  --mim MA-AD.xml --mim MA-HR.xml --mim MV.xml
syncd migrate cutover check --matrix matrix.yaml --config syncd.yaml --for-apply
```

The check exits `0` when no attribute has two writers now, `1` when one has (with `--for-apply`, also
when switching the publication to apply mode would make one) and `2` when a file is refused. These are
conflicts:

- the publication writes an attribute the matrix gives to MIM, freezes or does not name;
- with `--mim`, the agent still exports an attribute the matrix gives to syncd, freezes or does not
  name;
- while MIM keeps the lifecycle, the publication would add entries (it has no `adopt`), deprovision them
  (anything but `deprovision: disown`) or keep group entries;
- the publication delivers passwords, and the password attribute is not syncd's.

The check sees only what the export holds: export MIM again after changing it, and give an owner by hand
to every attribute that MIM's code sets.

### The sequence

1. **Matrix.** Every attribute has one owner, and the check exits `0`. The publication is in report mode,
   adopts the existing entries and disowns those leaving scope.
2. **Dry run.** `syncd dry-run first-load` of a copy of the configuration in apply mode adopts every entry
   and adds none, and the comparison is ready with nothing open.
3. **Freeze.** Mark the attributes to move as `frozen`, remove MIM's export flows to them, and check again.
   Back up the target's entries and note the time.
4. **Hold the changes since.** List what MIM would have written to the frozen attributes after the freeze.
   syncd delivers those changes after the transfer, or MIM does if you abort.
5. **Transfer.** Give the attributes to syncd in the matrix. When `--for-apply` exits `0`, switch the
   publication to `mode: apply`.
6. **Canary.** Let the publication's filter name a few people without privileged accounts. After one pass,
   read their entries back with another account and compare. Stop on any difference you cannot explain.
7. **Widen** the filter step by step, reading back after each.

**To abort** after the transfer: put the publication back into `mode: report` and freeze the attributes in
the matrix, so that syncd writes nothing more. Keep the target's change log, the checks and syncd's
logs. Decide which of the values syncd wrote to keep and which to revert, before you give the
attributes and their flows back to MIM. Then read everything back.

Rehearse the whole sequence, abort included, on a disposable copy of the target first, and check in
[Tested servers](connectors.md#tested-servers) how your kind of directory was tested.

## Limits

- Tested on synthetic exports only, and the cutover rehearsed in OpenLDAP with a mock previous system. It
  shows that the sequence and the checks work, not how your MIM deployment behaves.
- Custom code is never migrated, and what it does is not visible to any of the checks.
- syncd reads the exported files only. It does not connect to MIM, its databases or its portal.
