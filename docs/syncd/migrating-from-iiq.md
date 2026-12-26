# Migrating from IdentityIQ

This page describes syncd 0.8.0 (tag `v0.8.0`, commit `5fc0d9f`); 0.8.1, 0.9.0, 0.9.1, 0.9.2,
0.9.3, 0.9.4, 0.10.0, 0.10.2 and 0.11.0 (tag `v0.11.0`, commit `feca3d6`, the latest release
published) change nothing in the import, except that 0.8.1 answers `503` "busy" to a
request that cannot get what it needs in time. 0.12.0 (commit `aab2c74`, not yet tagged or published at
the time of writing, 26 December 2026) no longer stops at an object the console refuses
([Objects the console refuses](#objects-the-console-refuses)). The import is new in 0.7.0,
with the rest of [Governance](governance.md). The review before 0.7.0 changed nothing in the
import itself; it held the parallel run to a scoped governance administrator's people (see
[Delegated administration](governance.md#delegated-administration)). 0.8.0 fixes two things
in the import: a role assignment imported for a role already approved now gives its access,
and objects without an id or a name no longer stop it (below).

!!! warning "Tested on hand-written exports only"
    The import has been tested on hand-written exports, written to IdentityIQ 8.x's
    documented shape; no real export has been imported. Plan for the first real run to need
    changes.

syncd's governance layer takes over what an IdentityIQ (IIQ) deployment decides: who holds
what, why, who approved it and when it was reviewed. The move is made with one command,
which converts what it can from an IIQ export and reports the rest, and a comparison that
shows whether syncd would provision what IIQ did before anything is switched over.

## The import

Export the objects from IIQ's console (`export -clean <file> <Class>`, or all classes
into one `<sailpoint>` file), write a mapping file, and run:

```sh
syncd-console governance import-iiq --file iiq-export.xml --map mapping.yaml --dry-run
```

```yaml
# mapping.yaml
applications:                 # IIQ application -> syncd governance system
  Active Directory: Directory
  Workday: HR
login_attribute: name         # the IIQ identity attribute that is the person's login
unmapped_applications: manual # unmapped applications become manual systems (default: skip)
```

| Option | |
|---|---|
| `--dry-run` | Everything in one transaction, rolled back: the report without a change |
| `--strict` | Exit non-zero when anything needs a person's work (for a pipeline). From 0.12.0 a script needs it to notice an object the console refused |
| `--archive-dir DIR` | Past certifications, access requests and audit events as CSV and NDJSON files, kept for retention (not loaded) |
| `--apply-links` | Where IIQ links an account to another person than the catalog does, link it as IIQ does |
| `--report-dir DIR` | Where `import-report.md` and `import-report.json` go (the current directory) |

The import reads the file as a stream (an export may be several gigabytes) and never
resolves its `DOCTYPE`: a declaration with entities is refused. Run it again as often as
needed: each record keeps the IIQ object's id, so a second run updates what the first made
and makes nothing twice.

### What it converts

| IIQ | syncd | Left for a person |
|---|---|---|
| Applications | The mapped governance systems (owner), or manual systems | Connector settings and aggregation rules: configure the engine's sources and publications |
| Managed attributes | Entitlements matched by system and value: description, owner, requestable. From 0.8.0 one without an id is known by its application, attribute and value | Values the catalog does not hold yet: run the system's inventory, then import again |
| IT roles | Roles with a **proposed** version of the values their profiles list | Profiles with compound filters |
| Business roles | Roles with their required roles included, and a membership rule from a selector of attribute values | Selectors written as rules, scripts or filters |
| Role assignments | Role assignments, held once the role's version is approved; from 0.8.0 at once when the role is approved already, as giving the role by hand does | People or roles not found; assignments that end before they start, or whose role gives access in a system of another engine than the person's (not stored) |
| Links | Compared with the catalog's account links (`--apply-links` to follow IIQ) | Accounts not in the catalog |
| SOD policies | Separation-of-duties policies (warn at request) | Advanced and rule-based policies |
| Certification definitions | Campaign definitions: manager, application owner, entitlement owner | Other types |
| Workgroups | Workgroups and their members | |
| Workflows, rules, forms, e-mail templates, quick links, task definitions | Nothing | Listed by name, type and size: rewrite by hand (rules as CEL) |

Every imported role version waits for a person to approve it on the **Roles** page (its
proposer is recorded as `iiq-import`); a business role is approved after the IT roles it
includes. An application, role, policy or certification definition without a name is reported
as skipped (from 0.8.0; before, it stopped the import). The import is recorded in the audit trail as `governance.iiq.imported`, with the
counts per class.

### Objects the console refuses

Up to 0.11.0 the import stopped at the first object the console refused, such as a role whose name was
already taken, and nothing was imported. From 0.12.0 that object is reported as `needs_work` with the
reason, together with what depends on it, and the rest is imported. The command then ends without an
error: **a script that relied on the failure has to give `--strict`**.

Two things to read in the report:

- **Groups a rule of the engine decides** are left out of an imported role and reported. A
  separation-of-duties policy that names the role still covers them.
- **An entitlement a role lacks for another reason**, for example because the catalog does not have it, is
  missing from the policy too. Read the report's lines for every role a policy names.

## The parallel run

**Parallel run** (`/governance/parallel-run`, `GET /api/v1/governance/reports/parallel-run`)
shows, per system:

- **Explained by nothing imported**: access in the target that no assignment or rule
  explains. This is what IIQ grants by means the import did not capture (a rule, a
  workflow, a manual change). Each one becomes an assignment (adopt it on the person's
  page), a rule, or a removal.
- **Imported, absent from the target**: imported assignments whose access the target does
  not hold. This is what syncd would add at cutover.
- **Totals**: holdings, unexplained, imported assignments, missing.

Each list shows up to 500 rows; the totals count them all. A governance administrator scoped
to some people sees only theirs, and from 0.8.0 only in the systems of the same scope (see
[Delegated administration](governance.md#delegated-administration)).

From 0.12.0 the CSV files of these lists are guarded against spreadsheet formulas: a value that could
be one begins with an apostrophe, and the files have a byte-order mark and CRLF line ends. A script that
reads them has to expect that.

To check the import independently of the console, compare two LDIF files with
[`syncd migrate compare`](migrating-from-mim.md#compare-the-two-systems): what the target holds, and what
the import grants, one entry for each entitlement with its holders as members.

## Cutover

1. **Report mode.** Configure syncd's publications for the systems IIQ provisions, in
   report mode: they compute everything and write nothing (see
   [Change safety](change-safety.md)). Run each system's inventory.
2. **Import.** Run the import with `--dry-run`, fix the mapping, then run it for real and
   approve the imported role versions.
3. **Compare.** Work the parallel run's two lists down to an agreed number: adopt or
   explain access, fix roles and rules, or accept the difference in writing.
4. **Freeze IIQ.** Stop provisioning from IIQ (disable its provisioning workflows and
   scheduled tasks); people keep requesting nothing there.
5. **Final import.** Take a final export and import it again (it updates; it does not
   duplicate), and check the parallel run once more.
6. **Go live.** Switch the publications from report mode to live, one system at a time,
   watching held changes and dead letters.
7. **Keep IIQ read-only** for an agreed period, for auditors and for comparison, then
   retire it. The archive files from `--archive-dir` keep its history.

## Tested, and not yet

Tested on hand-written fixtures covering each conversion, the dry run, a second import that
makes nothing new, both hostile `DOCTYPE`s (an external entity and nested expansion), and
the parallel run. Not run on a real IdentityIQ export, and not on an export of several
gigabytes.
