# Connector SDK

*New in syncd 0.7.0. Extensibility pack. This page describes syncd 0.8.1 (tag `v0.8.1`,
commit `f102341`) and 0.9.0 (tag `v0.9.0`, commit `4a9a6ab`); 0.7.1, 0.8.0, 0.9.0, 0.9.1 (tag
`v0.9.1`, commit `7919791`), 0.9.2 (tag `v0.9.2`, commit `fb61cab`), 0.9.3 (tag `v0.9.3`, commit
`5379f8b`), 0.9.4 (tag `v0.9.4`, commit `d124a62`), 0.10.0 (tag `v0.10.0`, commit `987581d`),
0.10.2 (tag `v0.10.2`, commit `021e3bd`) and 0.11.0 (tag `v0.11.0`, commit `feca3d6`, the latest
release published) change nothing in the protocol. 0.12.0 (commit `aab2c74`, not yet tagged or
published at the time of writing, 26 December 2026) changes what the engine does with an entry
that has neither a key nor the anchor (see [Configuration](#configuration)), and 0.8.1 closes the stream of a listing the engine abandoned after 5 minutes. 0.9.2's `syncd
push` writes to an SDK target too, each entry as an add of its whole entry, which a connector
already takes over when the key exists (see `Apply` below).*

When syncd has no connector for a system, one can be written by anyone, in any language
with gRPC: a service implementing syncd's connector protocol
(`proto/syncd/connector/v1/connector.proto` in the syncd repository). The engine calls it
as a **source** (reading its entries in full) and as a **target** (writing entries and
group memberships). A connector is configured with the connector type `external`.

The syncd repository ships a reference connector, `sdk/connector-example`, which keeps
its entries in a JSON file and implements every call: start from it.

## The protocol

| Call | What the engine asks |
|---|---|
| `Info` | Name, version, vendor, protocol version 1, and whether it reads, writes and has groups |
| `DiscoverSchema` | Its object types, each with its key attribute and attributes |
| `List` (streaming) | Every entry of an object type: its key, its own id, its attributes, whether it is enabled |
| `Read` | Entries by key, for drift checks |
| `Apply` | Planned changes, one export per entry: add, modify, rename, delete, enable or disable, with the whole entry as wanted |
| `Members`, `ChangeMembers` | A group's members, and members added or removed |

- Entries are named by an object type and a key, sent with every operation together with
  the connector's own id of the entry once it has returned one; a connector never parses
  names.
- An add of a key that exists takes the entry over; a delete of an entry already gone,
  and a member already added or already removed, are fine.
- An entry's error goes in its result; a gRPC status fails the whole call, and
  `UNAVAILABLE` or `DEADLINE_EXCEEDED` makes the engine treat the connector as down
  (exports wait in the dead-letter queue and are tried again); `UNAUTHENTICATED` names the
  token. Answer every export of a batch: from 0.11.0 one without a result is a dead letter that
  begins `outcome unknown:`, for an operator to look at.
- Values are bytes: UTF-8 text unless the schema says `binary`.
- The engine sends `authorization: Bearer <token>` when the connection has a token.
  Beyond the engine's own host, serve TLS and require a token or a client certificate.

## Configuration

```yaml
connectors:
  - name: billing
    type: external
    connection:
      endpoint: https://billing-connector.corp.example.com:50081
      token: { env: BILLING_CONNECTOR_TOKEN }
      ca_file: /etc/syncd/connector-ca.pem
      # client_cert: /etc/syncd/connector-client.pem    # mutual TLS
      # client_key: { file: /etc/syncd/connector-client.key }
      timeout_secs: 120           # one call
    objects:                      # as a source: object types, read in full
      - { type: User, anchor: userName }

publications:                     # as a target
  - name: people_to_billing
    view: people
    target: billing
    resource: User                # the object type (User by default)
    external_id: e.login          # the key
    attributes: { displayName: e.display_name, email: e.mail }
    deprovision: disable
    grants: { memberships: {}, inventory: {} }   # governance: granted memberships, the inventory
```

- As a source, an object is read in full (`mode: scrape`, on its schedule). `anchor` names
  an attribute; an entry without it is anchored on its key. **From 0.12.0** an entry with neither is
  skipped and counted in `syncd status`, and that read deletes nothing it did not list, since the
  entry may be one listed under a key before; up to 0.11.0 the read counted as complete and the
  person could be deleted. As long as the connector sends such an entry, no delete from that
  source is applied, so fix it in the connector.
- From 0.11.0 a full read that finds more than half of the source's records gone is held for
  approval, as from every source (see
  [Change safety](change-safety.md#every-full-read-has-a-guard)).
- As a target, entries are named `name=<external_id>,objectType=<resource>` wherever syncd
  shows them. `grants.memberships` takes no settings: the connector's `ChangeMembers` does
  the work.

Validation refuses an endpoint beyond loopback without `https://` and a token or a client
certificate, and on a publication what the protocol cannot carry (`dn`, `object_classes`,
containers, moves, `writeback`, `adopt`, `passwords`, computed groups, references,
`strip_unmanaged_groups`). Every key is in
[Configuration](configuration.md#external-connectors-external).

## Checking a connector

`syncd connector-test --endpoint <url> [--token-file F] [--ca-file F] [--client-cert F
--client-key F] [--object-type T] [--group G] [--timeout-secs N]` runs a fixed sequence
against a connector and reports each step: Info, DiscoverSchema, add, read, modify, list,
disable, enable, membership add and remove (with `--group`), rename and delete. It needs
no configuration file, writes one test entry (`syncd-test-<time>`, of `--object-type`,
`User` by default) and deletes it; a connector that does not write gets the read steps
only. **Run it, and send its
output, before asking for support with a connector.**

## Tested, and not yet

Tested end to end against the reference connector (`tests/e2e/external-connector.sh`):
the conformance run, the engine writing to it (adds, a take-over, modifies, memberships,
a leaver, a rename, the inventory) and reading a second instance as a source. No
third-party connector has been run against it yet.

Not built: delta reads and streaming from a connector, passwords, and a WebAssembly
connector (custom WebAssembly functions have no network access).
