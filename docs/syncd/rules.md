# Computed attributes and rules

Every transformation in syncd is an expression in **CEL** (Common Expression Language):
attribute flows from sources, join keys, computed attributes, publication filters and
mappings, DN values and group membership. The engine compiles each expression once, when
a configuration is loaded, into native code that reads attributes directly, so rules run
at pipeline speed.

This page describes the rule language, the function library, computed attributes and
their test cases, and rule packages: functions and lookup tables shared between
configurations. The YAML keys are listed in
[Configuration](configuration.md#views-views); where the values come from is in
[Connectors](connectors.md).

It describes syncd 0.8.1 (tag `v0.8.1`, commit `f102341`) and 0.9.0 (tag `v0.9.0`, commit
`4a9a6ab`); 0.7.1, 0.8.0 and 0.8.1 change nothing in the rule language, nor do 0.9.1 (tag
`v0.9.1`, commit `7919791`), 0.9.2 (tag `v0.9.2`, commit `fb61cab`), 0.9.3 (tag `v0.9.3`, commit
`5379f8b`), 0.9.4 (tag `v0.9.4`, commit `d124a62`), 0.10.0 (tag `v0.10.0`, commit `987581d`),
0.10.2 (tag `v0.10.2`, commit `021e3bd`), 0.11.0 (tag `v0.11.0`, commit `feca3d6`, the latest
release published) and 0.12.0 (commit `aab2c74`, not yet tagged or published at the time of writing,
26 December 2026). 0.12.0 does change what surrounds the rules: the console stops a preview after 5
seconds and a version's own tests after 30 ([Test cases](#test-cases)), a change at the top of a deep
tree reaches every level, and more values count as sensitive ([Reading other
entities](#reading-other-entities)). 0.10.0 changes how failing rules are logged (a few times a minute per rule;
see [Error policies](#error-policies)), reads each `unique()` claim once per compute rather than
twice, and has the Studio's preview read the version's packages itself
([User guide](user-guide.md#the-computed-attribute-studio)). Two fixes change how
rules behave: from 0.9.2 an `only_if_empty` attribute whose source value is gone gets its
rule's value at once, not at the next full sync ([Value modes](#value-modes)), and from 0.9.4 a
store error while `unique()` looks for a free value fails the rule instead of counting the
value as taken ([Unique values](#unique-values)). 0.9.4 also evaluates faster: string literals,
`in` and `size()` over local variables and multi-valued attributes, and literal `formatTime`
formats are no longer copied or parsed per record. **0.9.0 adds
five functions** in a new catalog category, `identifier`: `digits()`, `luhn()`, `mod11()`,
`valid_national_id()` and `hmac_sha256()` (see [Identifiers](#identifiers)), for the
[master user record](master-user-record.md); and a view's `require` checks and `resolve`
arguments are expressions over `source` too (see [Where expressions are used](#where-expressions-are-used)).
The console's **Functions** page lists the built-in functions by category, `identifier` first.
0.7.0 adds two functions,
`granted()` and `grants()`, which read the access the console's governance layer granted (see
[Governance](#governance)), and moves the custom-function runtime to `wasmi` 2.0.3; the
example module's bytes, and so its pin, are 0.6.1's. Nothing else in the rule language
changes. 0.5.5 fixes rules: timestamps read
ASCII digits only, the comprehensions take time in proportion to the list, `lookup()` gives its
default for a key that is not set, and a publication's filter, mapping or group filter that
fails keeps what is in the target. (Its cron fix concerns objects' schedules; see
[Schedules](configuration.md#schedules).) 0.6.0 changes only the custom-function runtime's
version, and 0.6.1 the example module's bytes; neither changes the rule language.

## Where expressions are used

Each expression reads one root variable: `source`, the staged record of one source; `e`,
the merged entity; or, for a group's owner, `group`.

| Where | Reads | Lookup tables | `unique()`, `unique_within()` | Other entities (`ref()` ...) |
|---|---|---|---|---|
| View source `flows` | `source` | Yes | No | No |
| Join rule `source` and `when` | `source` | Yes | No | No |
| Correlation hint `source` (`correlation.suggest`) | `source` | Yes | No | No |
| From 0.9.0: view source `require` checks, `correlation.person` sources | `source` | Yes | No | No |
| From 0.9.0: an object's `resolve` arguments | `source` | Yes: those of the views that read the object (a table they have with different entries is refused; one none of them has is a warning, and `lookup()` gives its default) | No | No |
| Computed attribute `steps` and `output` | `e`, step variables | Yes | Yes | Yes |
| Data-quality `check` and `unique` | `e` | Yes | No | Yes |
| Publication `filter`, `attributes`, `dn_attributes`, `external_id` | `e` | Yes | No | No |
| Publication `passwords.initial.from`, `licenses.assign`, and the Active Directory conveniences' expressions | `e` | Yes | No | No |
| Computed group `filter` | `e` | Yes | No | No |
| Computed group `owner_from` | `group` (`group.name`, `group.dn`, `group.members`) | No | No | No |

[Package functions](#rule-packages) can be called in any of them. Since 0.5.1 validation refuses
`unique()` and `unique_within()` everywhere the table says No: in publications (filters,
attributes, DN attributes, the Active Directory conveniences, `passwords.initial.from`), in
group filters and `owner_from`, and in correlation hints. 0.5.0 refused them only in flows, join
rules and data-quality checks, and elsewhere they claimed nothing, so the first candidate always
won.

```yaml
flows:
  uid: lower(trim(source.USERID))            # source scope
computed:
  - name: displayName
    output: e.givenName + " " + e.sn         # entity scope
publications:
  - filter: e.status == "active"             # entity scope
```

Using the wrong root is a compile error that says which one is available.

## The rule language

syncd implements a subset of standard CEL; the syntax and macros are CEL's, parsed by a
CEL parser.

### Values

| Type | Written as | Notes |
|---|---|---|
| string | `"text"`, `'text'`, `r"raw"` | |
| int | `42`, `-1` | 64-bit, overflow is an error. Unsigned literals are read as ints. |
| bool | `true`, `false` | |
| null | `null` | An absent value. |
| bytes | `b"\xff\xd8"` | Binary data: an `objectGUID`, a photo, a certificate. |
| list | `["a", "b"]` | A multi-valued attribute reads as a list. |
| timestamp | `now()`, `timestamp("2024-01-02")` | An instant, in UTC microseconds. |
| duration | `duration("90d")` | A signed span of time. |
| entity | `ref(e.manager)` | Another entity, in computed attributes only. Read its attributes; it has no value of its own. |

Not supported: floating-point numbers (`1.5` is a compile error), map and message
literals, two-variable comprehensions, optional elements, and nested field access other
than on an entity (`e.a.b`).

### Attributes

- `e.mail` or `source.mail` reads an attribute. A name with characters CEL does not allow
  in an identifier, such as an LDAP attribute with a dash, is read **quoted** (new in
  0.5.0): `e["mail-alias"]`, `source["employee-id"]`, `ref(e.manager)["mail-alias"]`. The
  name must be a literal string: `e[...]` or `source[...]` with anything else is an error. MongoDB
  embedded fields still arrive as `outer_inner` (`source.name_given`).
- **An absent attribute.** Reading one is an "attribute not set" error, not an empty
  string. `has(e.nickname)` tests for it without failing, and
  `coalesce(e.preferredName, e.givenName)` takes the first that has a value. For a quoted
  name, `"mail-alias" in e` is the test (`has()` takes `x.name` only, and its syntax error
  says so).
- **Missing input is not a failure.** When a flow or a computed attribute fails only
  because an attribute it reads is absent (or a referenced entity does not exist), the
  attribute gets no value from it. The error policy is for real errors.
- **One or many values.** An attribute holding one value reads as that value; one holding
  several reads as a list. Attributes listed in `attributes.multi_valued` always read as a
  list: a single value is a one-element list and an absent one an empty list. So list in
  `multi_valued` any attribute a rule iterates over.

### Operators

| Operator | Works on |
|---|---|
| `==`, `!=` | Any values. Values of different types are simply unequal (`4 == "4"` is `false`). |
| `<`, `<=`, `>`, `>=` | Ints, strings, bytes, timestamps, durations. Text compared with a timestamp is read as one (`e.contractEnd > now()`). |
| `+` | Ints; strings (concatenation); bytes; lists; timestamp + duration; duration + duration. Adding a string and an int is an error: use `string()`. |
| `-` | Ints; timestamp − duration; timestamp − timestamp (a duration); duration − duration. |
| `*`, `/`, `%` | Ints; duration × int. Division by zero is an error. |
| `&&`, `||`, `!` | Bools. As in CEL, the deciding side wins even if the other errors: `false && error` is `false`. |
| `c ? a : b` | A bool condition. |
| `x in list` | Membership. A one-valued attribute counts as a one-element list. |
| `"name" in e` | Whether the record or entity (`e`, `source`, `ref(...)`) has the attribute, as `has()` does. |
| `list[i]` | Indexing from 0. Index `0` of a single value is that value. |
| `e["name"]` | The attribute `name`, as `e.name` reads it: for names that are not identifiers. |
| `has(e.x)` | Whether the attribute has a value. |

### Macros

The CEL macros iterate over lists, and over multi-valued attributes:

| Macro | Gives |
|---|---|
| `list.all(x, p)` | Whether `p` holds for every element. |
| `list.exists(x, p)` | Whether `p` holds for at least one. |
| `list.exists_one(x, p)` | Whether `p` holds for exactly one. |
| `list.map(x, f)` | Each element transformed. |
| `list.filter(x, p)` | The elements for which `p` holds. |

```text
e.memberOf.filter(g, g.contains("vpn")).map(g, upper(g))
e.memberOf.exists(g, g.startsWith("cn=admins,"))
```

As in CEL, `exists` is true if any element is true even when others error, and `all` is
false if any is false; an error nothing decides, or one inside `map()`, fails the
expression.

Since 0.5.5 the macros take time in proportion to the list: a `map()` or `filter()` over 50,000
values runs in a fraction of a second. 0.5.4 copied the list at every step and took minutes.

### Methods and calls

Every function can be called either way: `e.sn.lower()` is `lower(e.sn)`, and
`list.join(",")` is `join(list, ",")`. Text functions given a list apply to every value,
so `lower(e.mail)` works whether `mail` holds one address or several.

### Results

- `null` means no value: the attribute is left without one.
- A list becomes several values; nested lists are flattened.
- A timestamp is stored typed and exported to LDAP as GeneralizedTime
  (`20240102030405Z`); a duration is exported as whole seconds (for `pwdMaxAge`, say).
- Bytes are exported as they are.

### Size limits

Since 0.5.1 an expression is refused when it compiles to something too large to run safely,
with an error that says which limit it passed:

- it nests deeper than 200 levels, the bodies of the [package functions](#calling-package-functions)
  it calls included;
- its text has a chain of more than 400 operators (`a + b + ... + z`, `x.a.b.c`, `x[0][0]`),
  counted before it is parsed;
- it compiles to more than 100,000 parts once every package function call is expanded (a
  function that calls another twice, which calls another twice, doubles at each level).

Rules people write stay far below these. Split a rule that reaches one into `let` steps or
computed attributes. 0.5.0 had no such limits: a long or deeply nested expression could overflow
the stack and stop the engine.

## Function library

The console's expression editor offers these as completions with the same descriptions.
Arguments ending in `?` are optional. Time zone arguments are IANA names
(`Europe/Paris`), `UTC`, or offsets (`+02:00`), UTC when left out.

### Text

| Function | What it does | Example |
|---|---|---|
| `lower(s)` | Lowercase. On a list, every value. | `lower(e.mail)` |
| `upper(s)` | Uppercase. On a list, every value. | `upper(e.sn)` |
| `lowerAscii(s)` | Lowercases ASCII letters only; other characters stay. | `lowerAscii(e.uid)` |
| `upperAscii(s)` | Uppercases ASCII letters only. | `upperAscii(e.uid)` |
| `trim(s)` | Removes leading and trailing whitespace. | `trim(e.title)` |
| `ascii(s)` | Transliterates to ASCII: `Zoë Ærø` becomes `Zoe AEro`. For logins and mail addresses. | `lower(ascii(e.givenName))` |
| `escapeRdn(s)` | Escapes a value for a DN (RFC 4514): commas, plus signs, quotes and the like get a backslash. For DNs built in an expression, such as `dn_attributes`. | `"ou=" + escapeRdn(e.department) + ",dc=example,dc=com"` |
| `substring(s, start, end?)` | The characters from `start` (from 0) up to `end`, or to the end. | `e.givenName.substring(0, 1)` |
| `replace(s, from, to)` | Replaces every occurrence. | `replace(e.sn, " ", "")` |
| `split(s, separator)` | Splits into a list; an empty separator splits into characters. | `split(e.mail, "@")` |
| `contains(s, part)` | Whether `s` contains `part`. | `e.title.contains("Manager")` |
| `startsWith(s, prefix)` | Whether `s` starts with `prefix`. | `e.uid.startsWith("adm-")` |
| `endsWith(s, suffix)` | Whether `s` ends with `suffix`. | `e.mail.endsWith("@example.com")` |
| `matches(s, regex)` | Whether a regular expression matches somewhere in `s`. | `matches(e.employeeId, "^E[0-9]+$")` |
| `regexReplace(s, regex, replacement)` | Replaces every match. `$1` in a literal replacement is the first group; a replacement read from data is used as it is. | `regexReplace(e.phone, "[^0-9+]", "")` |
| `regexExtract(s, regex)` | The first group of the first match (or the whole match); null (no value) when nothing matches. (The 0.5.0 catalog said empty; the function has always given null.) | `regexExtract(e.mail, "@(.+)$")` |
| `truncate(s, n)` | The first `n` characters of `s`, or all of it when shorter. On a list, each value. A negative `n` is an error. | `truncate(lower(e.sn), 20)` |

A regular expression written as a literal is checked when the rule compiles. One read from
data is compiled at run time, limited to 1 000 characters.

### Lists

| Function | What it does | Example |
|---|---|---|
| `join(list, separator)` | Joins values into one text; absent (null) values are left out. | `join([e.givenName, e.sn], " ")` |
| `size(x)` | Values in a list, characters in a text, or bytes in binary data. An attribute with one value reads as that value unless it is in `attributes.multi_valued`: `size(e.member)` of a group with one member then counts that member's characters. | `size(e.mail)` |
| `first(x)` | The first value of a list; a single value as it is. An attribute's values are kept sorted, not in the order the source sent them, so `first(e.mail)` is the smallest address: to pick one, `filter()` it or flow it from its own source field. | `first(e.mail)` |

### Conversion and choice

| Function | What it does | Example |
|---|---|---|
| `string(x)` | A number, boolean, timestamp (RFC 3339) or duration (`3600s`) as text, or bytes holding UTF-8 text as that text. `string(null)` is an error: use `coalesce()`. | `string(e.level)` |
| `int(x)` | Text as a whole number; a timestamp as seconds since 1970; a duration as seconds. | `int(e.employeeId.substring(1))` |
| `coalesce(a, b, ...)` | The first argument that has a value; missing attributes and empty lists are skipped. | `coalesce(e.preferredName, e.givenName)` |

### Lookup and generation

| Function | What it does | Example |
|---|---|---|
| `lookup(table, key, default)` | The value for `key` in one of the view's lookup tables, or `default`. | `lookup("dept_codes", e.department, "GEN")` |
| `unique(scope, candidates)` | The first candidate not yet taken in the scope; `{n}` in a candidate counts up. Use with `mode: assign_once`. | `unique("uid", [lower(e.sn), lower(e.sn) + "{n}"])` |
| `unique_within(scope, value, max_length)` | The value cut to `max_length` if nobody holds it in the scope, else with a counter from 2 in place of its last characters. New in 0.5.0. | `unique_within("sAMAccountName", e.uid, 20)` |
| `uuid()` | A new random UUID (version 4), in lower case with hyphens: `0f8fad5b-d9cb-469f-a165-70867728950e`. Different on every call: use with `mode: assign_once`, and `permanent` to keep it for good. | `uuid()` |
| `ulid()` | A new ULID, 26 characters that sort by when they were made: `01ARZ3NDEKTSV4RRFFQ69G5FAV`. Different on every call, like `uuid()`. | `ulid()` |

See [Lookup tables](#lookup-tables), [Unique values](#unique-values) and
[Permanent values](#permanent-values).

### Relations

Computed attributes only. See [Reading other entities](#reading-other-entities).

| Function | What it does | Example |
|---|---|---|
| `ref(e.reference)` | The entity a reference attribute points at, such as the manager. | `ref(e.manager).displayName` |
| `refs(e.reference)` | Every entity a multi-valued reference points at. | `refs(e.manager).map(m, m.mail)` |
| `reports(e)` | The entities whose `manager` reference points at this one. | `size(reports(e))` |
| `referrers(e, "reference")` | The entities whose given reference points at this one: a person's groups, when the groups' view declares `member` as a reference to the people's. See [Computing memberOf from groups](#computing-memberof-from-groups). | `referrers(e, "member").map(g, g.dn)` |

### Governance

New in 0.7.0. A publication's `filter` and `attributes` only, on a publication with
[`grants`](configuration.md#grants-grants). They read the grants the console's
[governance](governance.md) layer sent the engine for the entity in that publication, as of
the moment the entity is planned; the engine plans the entity again when a grant starts or
ends.

| Function | What it does | Example |
|---|---|---|
| `granted(key)` | Whether the entity holds a scope grant with this key now. | `e.status == "active" \|\| granted("account")` |
| `grants(name)` | The values granted to the entity under this name now: a list, sorted and without duplicates, empty when there are none. | `grants("eduPersonEntitlement")` |

- The key or name must be a string literal, not empty; anything else does not compile.
- Anywhere else (a flow, a computed attribute, a group filter, a data-quality check) and in
  previews and rule tests, `granted()` is false and `grants()` empty: they compile, and read
  nothing.
- A scope grant usually brings a person into a publication's scope who the filter would
  otherwise leave out: when it ends, the entity leaves scope and is deprovisioned as any other.

### Identifiers

New in 0.9.0. Checking and hashing identifiers such as national IDs, before they are
joined on. The console's Functions page lists them under `identifier`.

| Function | What it does | Example |
|---|---|---|
| `digits(s)` | The digits of `s`, in order, everything else dropped: `123-45-6789` becomes `123456789`. On a list, each value. Normalizes an identifier before it is compared or hashed. | `digits(e.nationalId)` |
| `luhn(s)` | Whether `s` passes the Luhn (mod 10) check: at least two digits; card numbers, IMEIs, Canadian SINs. | `luhn(e.employeeCard)` |
| `mod11(s, weights)` | Whether the digits of `s` times `weights`, one each, sum to a multiple of 11; false when the counts differ. Each weight is between -1,000,000 and 1,000,000: a literal list outside that does not compile, a computed one fails the check. | `mod11(e.nationalId, [9, 8, 7, 6, 5, 4, 3, 2, -1])` |
| `valid_national_id(s, scheme)` | Whether `s` is a well-formed national identifier of the scheme, a literal: `us_ssn`, `uk_nino` or `nl_bsn` (below). | `valid_national_id(e.nationalId, "us_ssn")` |
| `hmac_sha256(value, key)` | The HMAC-SHA256 of `value` as 64 lowercase hex digits, keyed by the secret that [`hash_keys`](configuration.md#hash-keys-hash_keys) names (`key` is that name, a literal). Null stays null; on a list, each value. | `hmac_sha256(digits(e.nationalId), "national_id")` |

- `luhn`, `mod11` and every scheme of `valid_national_id` ignore whitespace, hyphens and dots
  anywhere in the value (`123-45-6789`, `123.45.6789` and `123 45 6789` are one SSN); any other
  character fails. Null is not valid.
- The schemes: **`us_ssn`**, 9 digits, the area not 000, 666 or 900 to 999, the group not 00,
  the serial not 0000; **`uk_nino`**, two letters, six digits and a suffix A to D, or no suffix
  (`AB123456` is valid), the first letter not D, F, I, Q, U or V, the second not D, F, I, O, Q, U
  or V, and the prefix not BG, GB, KN, NK, NT, TN or ZZ; **`nl_bsn`**, 8 or 9 digits (8 read
  with a leading 0) passing the eleven test (weights 9 to 2, then -1), not all zeros.
- They check the format and check digits only: they catch typing errors and placeholders
  (`000-00-0000`), not numbers never issued. `syncd validate` refuses a scheme it does not
  know. Other schemes: `luhn()`, `mod11()` or a [custom function](#custom-functions-in-webassembly).
- `hmac_sha256()` with a name `hash_keys` does not have does not compile, and `syncd validate`
  says which call names it. Normalize before hashing: the hash of `123-45-6789` is not the hash
  of `123456789`. A new key changes every value made with it: see
  [Changing a hash key](master-user-record.md#changing-a-hash-key-rekeying). The console's
  configuration check reads no key: it compiles `hmac_sha256` by name only, so the console's
  previews and rule tests cannot give the engine's hashes.

Use them as a source's `require` check (a record with an invalid ID waits instead of joining)
or as a view's data-quality check (entities with an invalid ID are counted and listed):

```yaml
require:
  - name: valid-ssn
    check: '!has(source.national_id) || valid_national_id(source.national_id, "us_ssn")'
quality:
  - name: valid-national-id
    check: '!has(e.nationalId) || valid_national_id(e.nationalId, "us_ssn")'
    severity: warning
```

### Binary

| Function | What it does | Example |
|---|---|---|
| `bytes(s)` | Text as its UTF-8 bytes. | `bytes(e.uid)` |
| `base64(b)` | Bytes as base64 text (text is encoded as its UTF-8 bytes). On a list, each value. | `base64(e.jpegPhoto)` |
| `fromBase64(s)` | The bytes base64 text stands for (padding optional). | `fromBase64(e.photoBase64)` |
| `hex(b)` | Bytes as lowercase hex, two digits per byte. | `hex(e.objectGUID)` |
| `fromHex(s)` | The bytes hex text stands for; a `0x` or `\x` prefix is allowed. | `fromHex(e.badgeId)` |
| `guid(b)` | A 16-byte GUID (`objectGUID`, `mS-DS-ConsistencyGuid`) as text, in Microsoft's byte order: what Active Directory tools show. | `guid(e.objectGUID)` |
| `fromGuid(s)` | The 16 bytes of a GUID written as text: the inverse of `guid()`. | `fromGuid(e.immutableId)` |
| `sid(b)` | A security identifier (`objectSid`) as text, `S-1-5-21-...`. | `sid(e.objectSid)` |
| `fromSid(s)` | The bytes of a security identifier written as text: the inverse of `sid()`. | `fromSid(e.sidText)` |

### Active Directory values

| Function | What it does | Example |
|---|---|---|
| `uac(flag, ...)` | A `userAccountControl` value from flag names, ignoring case. A list of names, or an int, is taken too. | `uac("NORMAL_ACCOUNT", "DONT_EXPIRE_PASSWORD")` (66048) |
| `uac_has(value, flag)` | Whether a `userAccountControl` value has the flag. The value may be an int or the text Active Directory sends. | `uac_has(e.userAccountControl, "ACCOUNTDISABLE")` |
| `uac_set(value, flag, on)` | The value with the flag set (`true`) or cleared (`false`); the other flags stay. | `uac_set(e.userAccountControl, "SMARTCARD_REQUIRED", e.smartcard)` |
| `uac_flags(value)` | The names of the flags a value has, as a list. | `uac_flags(e.userAccountControl)` |
| `proxyAddresses(primary, aliases)` | Exchange's `proxyAddresses`: `SMTP:<primary>` first, then `smtp:<alias>` for each alias, sorted ignoring case, with duplicates and the primary itself left out. A list as the primary gives its first value; an empty primary is an error. | `proxyAddresses(e.mail, [e.login + "@example.com"])` |
| `licenses(skus, disabled_plans)` | Entra ID licences for `assignedLicenses`: each SKU part number with the service plans to turn off, as `ENTERPRISEPACK[-YAMMER_ENTERPRISE]`. A publication's `licenses` block writes this for you. | `licenses(["ENTERPRISEPACK"], ["YAMMER_ENTERPRISE"])` |

The flag names are `SCRIPT`, `ACCOUNTDISABLE`, `HOMEDIR_REQUIRED`, `LOCKOUT`,
`PASSWD_NOTREQD`, `PASSWD_CANT_CHANGE`, `ENCRYPTED_TEXT_PWD_ALLOWED`,
`TEMP_DUPLICATE_ACCOUNT`, `NORMAL_ACCOUNT`, `INTERDOMAIN_TRUST_ACCOUNT`,
`WORKSTATION_TRUST_ACCOUNT`, `SERVER_TRUST_ACCOUNT`, `DONT_EXPIRE_PASSWORD`,
`MNS_LOGON_ACCOUNT`, `SMARTCARD_REQUIRED`, `TRUSTED_FOR_DELEGATION`, `NOT_DELEGATED`,
`USE_DES_KEY_ONLY`, `DONT_REQ_PREAUTH`, `PASSWORD_EXPIRED`,
`TRUSTED_TO_AUTH_FOR_DELEGATION` and `PARTIAL_SECRETS_ACCOUNT`. An unknown name is an
error that lists them. A publication's Active Directory conveniences
(`account_control`, `exchange.proxy_addresses`, `sam_account_name`) are written with
these functions; see [Connectors](connectors.md#active-directory-conveniences).

### Time

| Function | What it does | Example |
|---|---|---|
| `now()` | The time of the pass, as a timestamp. Every rule of one pass sees the same `now()`. | `e.contractEnd > now()` |
| `effective(from, value, before)` | `value` once `now()` has reached the timestamp `from`, `before` until then. The engine evaluates the rule again at `from`. | `effective(timestamp(e.startDate) - duration("3d"), "active", "pending")` |
| `effective_until(until, value, after)` | `value` while `now()` is before the timestamp `until`, `after` from then on. The engine evaluates the rule again at `until`. | `effective_until(e.contractEnd, e.mail, null)` |
| `timestamp(x)` | A timestamp from text in any form sources send, or from seconds since 1970. | `timestamp(e.hireDate)` |
| `duration(text)` | A span of time: `"90d"`, `"1h30m"`, `"3600s"`; an int is seconds. | `now() - duration("90d")` |
| `parseTime(s, format, zone?)` | A timestamp from text in a strftime format (`%d/%m/%Y`). Without an offset in the text, a local time in the zone. | `parseTime(e.startDate, "%d/%m/%Y", "Europe/Paris")` |
| `formatTime(t, format, zone?)` | A timestamp as text in a strftime format, in the zone. `%Y%m%d%H%M%SZ` is LDAP GeneralizedTime. | `formatTime(now(), "%Y-%m-%d", "America/New_York")` |
| `getFullYear(t, zone?)` | The year. | `getFullYear(now())` |
| `getMonth(t, zone?)` | The month, from 0 (January) to 11, as in CEL. | `getMonth(now()) + 1` |
| `getDate(t, zone?)` | The day of the month, from 1. | `getDate(now())` |
| `getDayOfMonth(t, zone?)` | The day of the month, from 0, as in CEL. | `getDayOfMonth(now())` |
| `getDayOfWeek(t, zone?)` | The day of the week, from 0 (Sunday) to 6. | `getDayOfWeek(now()) == 1` |
| `getDayOfYear(t, zone?)` | The day of the year, from 0. | `getDayOfYear(now())` |
| `getHours(t, zone?)` | The hour. On a duration, its total in hours. | `getHours(now(), "Europe/Paris")` |
| `getMinutes(t, zone?)` | The minutes. On a duration, its total in minutes. | `getMinutes(now())` |
| `getSeconds(t, zone?)` | The seconds. On a duration, its total in seconds. | `getSeconds(now() - timestamp(e.pwdChangedTime))` |
| `getMilliseconds(t, zone?)` | The milliseconds. On a duration, its total in milliseconds. | `getMilliseconds(now())` |
| `addMonths(t, n, zone?)` | `n` calendar months later (earlier when negative); a day past the end of the month becomes its last day. | `addMonths(timestamp(e.hireDate), 6)` |
| `startOfDay(t, zone?)` | Midnight at the start of the day, in the zone. | `startOfDay(now(), "Europe/Paris")` |
| `daysBetween(a, b, zone?)` | Calendar days from the day of `a` to the day of `b` (negative when `b` is earlier). | `daysBetween(now(), e.contractEnd)` |
| `fromFiletime(x)` | A timestamp from an AD FILETIME (`accountExpires`, `pwdLastSet`, `lastLogonTimestamp`), as an int or text; null for `0` and "never". | `fromFiletime(e.accountExpires)` |
| `filetime(t)` | A timestamp as an AD FILETIME. | `filetime(addMonths(now(), 12))` |

Functions that take a timestamp also take text, read as `timestamp()` reads it. A literal
zone, format or duration is checked when the rule compiles.

A local time that a clock change skips (the hour lost in spring) is read as the end of the gap,
the first instant that exists after it: in New York, `2024-03-10 02:30` is 03:00. So a date
whose midnight is skipped (Santiago, Beirut, Havana) starts when the clock jumps, for
`parseTime()`, `startOfDay()` and `addMonths()` alike. Since 0.5.1; 0.5.0 failed on such a time,
or for a skipped midnight started the day an hour later. A time that happens twice is the first.

!!! note "Not in the library"
    The product plan also lists padding, hashing, DN parsing and reading a named source's
    value (`src.hr_db.title`). None of these is built: the tables above are the whole
    built-in library. Functions of your own go in [rule packages](#rule-packages), written
    in CEL or, since 0.5.0, compiled to WebAssembly
    ([custom functions](#custom-functions-in-webassembly)).

## Computed attributes

A computed attribute is a value the view derives from the merged entity:

```yaml
computed:
  - name: displayName
    output: coalesce(e.preferredName, e.givenName) + " " + e.sn
    tests:
      - input: { givenName: Jane, sn: Doe }
        expect: Jane Doe
```

| Key | Default | What |
|---|---|---|
| `name` | required | The attribute it sets. |
| `mode` | `recompute` | `recompute`, `assign_once` or `only_if_empty`. |
| `steps` | none | `let` and `when` steps. |
| `output` | required | The final value. |
| `on_error` | `skip` | `skip`, `default` or `quarantine`. |
| `default` | | The fallback text for `on_error: default`. |
| `permanent` | | `{ key: <attribute> }`: keep the values for good, by that key; see [Permanent values](#permanent-values). Needs `mode: assign_once`. |
| `tests` | none | Test cases. |

### Evaluation order

- Computed attributes may read each other. They are evaluated in dependency order, and a
  cycle is refused with the path it takes.
- On a change, the engine evaluates again only the attributes whose inputs changed.
  Attributes that call `now()`, `effective()`, `effective_until()`, `unique()`,
  `unique_within()`, `uuid()` or `ulid()`, read other entities, or quarantine on error are always evaluated when their
  entity is recomputed.
- A computed attribute with the same name as a flowed attribute replaces the flowed value,
  unless its mode is `only_if_empty`.
- `now()` is the pass's logical time, not the wall clock, so previews and replays are
  deterministic. All rules of one pass share it: a batch of changes, a reconciliation
  page, a command or a timer firing each take one time for everything they evaluate, so
  two rules of one pass never disagree on whether a date has been reached.
- A rule that uses `now()` alone changes value only when its entity is recomputed (a
  change to the entity, or a full sync). One that uses `effective()` or
  `effective_until()` is also evaluated again at the instant its result changes; see
  [Effective dates](#effective-dates).

### Multi-step transforms

`steps` run before `output`, in order:

- `let: <name>` with `expr: <CEL>` sets a variable that later steps and the output read by
  its bare name. A later `let` of the same name replaces the value, and its expression can
  read the previous one (`base + ".ext"`).
- `when: <CEL>` with `then: [steps]` and optional `else: [steps]` runs one branch.

```yaml
computed:
  - name: mail
    mode: assign_once
    steps:
      - let: base
        expr: regexReplace(lower(ascii(e.givenName + "." + e.sn)), "[^a-z0-9.]", "")
      - let: domain
        expr: lookup("mail_domains", e.company, "example.com")
      - when: e.employeeType == "contractor"
        then:
          - let: base
            expr: base + ".ext"
    output: unique("people.mail", [base + "@" + domain, base + "{n}@" + domain])
    on_error: quarantine
    tests:
      - input: { givenName: "Ann-Marie", sn: "O'Neil", company: ACME, employeeType: staff }
        lookups: { mail_domains: { ACME: acme.com } }
        expect: annmarie.oneil@acme.com
      - input: { givenName: Bo, sn: Ek, company: Other, employeeType: contractor }
        expect: bo.ek.ext@example.com
```

`then` and `else` are always lists. Reading a variable that no step set on the path taken
is an error. The console's preview shows each step's value, numbered as `2` or `3.then.1`.

### Value modes

| `mode` | Behaviour |
|---|---|
| `recompute` | Evaluated again whenever its inputs change. |
| `assign_once` | Keeps the first value ever assigned; never evaluated again once set. For generated logins, mail addresses and ids, so they and their `unique()` claim stay stable when names change. With `permanent`, the values also outlive the entity; see [Permanent values](#permanent-values). |
| `only_if_empty` | Only set when no source gives the attribute a value; a source value wins. Before 0.9.2 the source's value stayed after the record that gave it was deleted or cleared it, until a full sync; from 0.9.2 the rule is evaluated at once. |

### Error policies

An error is a real failure: a type error, an unparsable date, `int("abc")`, no `unique()`
value left. An absent input is not an error (the attribute simply gets no value).

| `on_error` | On an error |
|---|---|
| `skip` | The attribute keeps the value it had. |
| `default` | The attribute gets `default`, a literal text. |
| `quarantine` | The attribute keeps the value it had, and the entity's exports are held until the rule succeeds again. |

A quarantine is kept in the store, with the attribute that failed, its error and since
when, so a restart keeps it. It ends by itself once the rule evaluates again for the
entity: fix the source data and the next change releases it, or fix the rule and publish
it, and the full sync that follows releases the entities. Quarantined entities show in:

- `syncd quarantine`, which lists them with the view, the attribute and the error, and
  `syncd status` (`view people: 3 quarantined`);
- the console's engine page, under *Held back by a failing rule*;
- the metric `syncd_view_quarantined` (per view) and the alert `SyncdQuarantined`, which
  fires after 30 minutes with any.

Every rule error counts in the `syncd_rule_errors_total` metric (alert `SyncdRuleErrors`)
and is logged at debug level with the view, attribute and error. A failing flow is
logged as a warning; flows have no error policy. From 0.10.0 the warnings of a failing rule
(a flow, a publication expression, a DN value, an initial password) are logged for its first 10
failures a minute; the next warning after those carries `not_logged`, how many were not, and
the rest go to debug level (`RUST_LOG=info,syncd_engine=debug` shows every one). The count holds
every failure. Up to 0.9.4 a rule failing on every entity logged a warning for each.

**Publication expressions** have no error policy either. Since 0.5.5 an error in one keeps what
is in the target: a publication `filter` that fails on an entity leaves its entry as it is
(logged as `publication filter failed; the entry is left as it is`), a mapping that fails keeps
the value exported before, and a computed group's `filter` that fails keeps the membership.
0.5.4 deprovisioned the entry, cleared the value and moved the member, so one bad value could
delete or disable an account. An absent attribute is still not an error: a filter that reads
one leaves the entity out of scope.

```yaml
- name: hireYear
  output: string(getFullYear(timestamp(e.hireDate)))
  on_error: default
  default: "unknown"
```

## Lookup tables

A view's `lookups` are inline tables of text keys to text values:

```yaml
views:
  - name: people
    lookups:
      dept_codes:
        Engineering: ENG
        Sales: SLS
      mail_domains:
        ACME: acme.com
    computed:
      - name: departmentNumber
        output: lookup("dept_codes", e.department, "GEN")
```

- `lookup(table, key, default)` takes exactly three arguments. The table name must be a
  literal string. An int key is looked up as its text.
- Keys match exactly, including case: normalise in the key expression
  (`lookup("dept_codes", upper(trim(e.department)), "GEN")`) if the data varies.
- A table the view does not have is a validation warning, and `lookup()` returns its
  default.
- A key that is not set (an absent attribute, or `null`) is a key the table does not have:
  since 0.5.5 `lookup()` returns its default. 0.5.4 read the absent key as missing input and
  left the attribute without a value.
- Tables are versioned with the configuration. The console's lookup table manager edits
  them, with search, CSV import (replacing or merging rows) and CSV export. Binding a table
  to a database table is not built.
- A rule package's tables are read as `<namespace>.<table>`
  (`lookup("gov_naming.titles", e.title, "")`); inside the package, by their own names.

## Unique values

`unique(scope, candidates)` returns the first candidate no other entity holds in the
scope, and claims it for this entity.

```yaml
- name: uid
  mode: assign_once
  output: >-
    unique("uid", [
      lower(e.givenName.substring(0, 1) + e.sn),
      lower(e.givenName.substring(0, 2) + e.sn),
      lower(e.givenName.substring(0, 1) + e.sn) + "{n}"
    ])
```

- The scope is a literal name; computed attributes of any view that use the same scope
  share it. One computed attribute may use one scope.
- `{n}` in a candidate is replaced by a counter from 2 up to 9 999: `jdoe2`, `jdoe3`, ...
  A value the entity already holds is kept while it is still a candidate.
- Claims are case-insensitive, as LDAP naming attributes are, and stored by the engine.
  They are released when the entity is deleted, except those of a
  [permanent](#permanent-values) attribute, which are never released. Claims are checked against the engine's
  own index, not against the live target.
- **What is claimed.** Since 0.5.1 an entity claims the value `unique()` returned as well as
  the attribute's own value, so an expression that builds on it
  (`unique("uid", [...]) + "@example.com"`) still claims the `uid`; 0.5.0 claimed only the
  attribute's final value, and two entities could get the same `unique()` result. Where the two
  differ, the engine keeps what `unique()` gave in its store (`unique_values/<view>`).
- **Values entities already hold.** Since 0.5.1, when an attribute comes to call `unique()`,
  or its scope is renamed, the values entities already have are claimed before the full sync
  that follows the publish, entity by entity in id order: of two entities that share a value,
  the one with the lower entity id keeps it, and the full sync gives the other a new candidate.
  Claims of scopes no attribute uses any more are released then. The first full sync after an
  upgrade to 0.5.1 does this for every attribute that has a `unique()` scope; values duplicated
  before the upgrade in an attribute that uses `let` with `assign_once` are not split up.
- From 0.12.0 a data-quality check with `unique` on another entity's value keeps its failures over a
  restart, and one on a value that many entities share is faster.
- When no candidate is free, the rule fails with "no unique value left", and the error
  policy applies. From 0.9.4 a store error while a candidate is looked up fails the rule too,
  and the search stops there; before, the error counted the candidate as taken, so one error
  cost thousands of failing reads and could give the entity a later candidate.
- From 0.9.3 `syncd correlation rebuild` lets go of the claims of the rebuilt view's
  entities along with the entities.
- Use `mode: assign_once`. In `recompute` mode a value moves back to an earlier candidate
  once that one is released.
- Claims are recorded only for computed attributes, so `unique()` is refused anywhere else
  (since 0.5.1 in publications, group filters and correlation hints too; see
  [Where expressions are used](#where-expressions-are-used)). Generate values in a computed
  attribute and map that attribute in publications.
- Previews and test cases treat every candidate as free, so the first candidate wins.
- **Known limitation:** a claim is released when its entity is deleted, even if the entity's
  entry stays in the target (`deprovision: disable`), so a later entity can be given the value a
  disabled account still holds. Use [`permanent`](#permanent-values) for values that must outlive
  the entity.

### `unique_within()`: a value cut to a length

`unique_within(scope, value, max_length)` (new in 0.5.0) makes one value unique within a
length limit, as an Active Directory `sAMAccountName` (20 characters) needs:

```yaml
- name: samAccountName
  mode: assign_once
  output: unique_within("sAMAccountName", lower(e.givenName.substring(0, 1) + e.sn), 20)
```

- When nobody holds the value cut to `max_length`, that is the result: `jsmith`, or
  `christopher.columb` for `christopher.columbus` at 18.
- When it is taken, a counter from 2 is appended while it fits, else it takes the place of
  the last characters: `jsmith2`, `christopher.colum2`, and `abcdef10` once `abcdefg2` to
  `abcdefg9` are taken at 8. Claims are compared without case, as for `unique()`.
- A value the entity holds is kept while it is the value or the value with a counter, so
  the plain value coming free (its holder left) renames nobody. When the value itself
  changes, the result follows it.
- No value gives no result; a `max_length` under 1 is an error, and so is a scope with no
  counter left ("no unique value left in scope ..."). The scope is a literal, and the
  rules for `unique()` above apply: computed attributes only, one scope per attribute.
- It is what a publication's `sam_account_name: { on_conflict: unique }` uses, in place of
  a dead letter on a duplicate; see [Connectors](connectors.md#active-directory-conveniences).

## Permanent values

A computed attribute can belong to a key, such as an employee number, for good. Its
values are never given to another entity, even once their entity is deleted, and an entity
that comes back with the same key gets them again. That makes a stable person id, or a
login, that survives a leaver being rehired under a new HR record.

```yaml
computed:
  - name: personId
    mode: assign_once
    output: uuid()                  # or ulid(), or unique("people.id", ["P{n}"])
    permanent: { key: employeeNumber }
  - name: uid
    mode: assign_once
    output: unique("uid", [lower(e.givenName.substring(0, 1) + e.sn), lower(e.givenName.substring(0, 1) + e.sn) + "{n}"])
    permanent: { key: employeeNumber }
```

- `permanent` needs `mode: assign_once`. The key is another attribute of the view, from a
  flow or computed; it is read like an input, so a computed key is settled first.
- The engine keeps a record per view and attribute: the key, matched ignoring case, and
  which entity has it with which values. It is written when the entity gets its values,
  kept when the entity is deleted, and is part of the store, so backups and restores carry
  it.

An entity without values gets them by its key:

| The entity's key | What it gets |
|---|---|
| None | No values, since they could not be given back. They come once the key does. |
| Recorded for an entity since deleted | That entity's values: a rehire. |
| Held by another live entity | None, and a rule error under the attribute's `on_error` (`its permanent key "e100" belongs to another entity`). Once that entity is deleted, or its key changes, the waiting one gets the values at once. |
| Several values | None, and a rule error. |
| Not recorded | New values from the rule. |

- **Never reused.** `unique()` claims of a permanent attribute are not released when its
  entity is deleted, so no candidate list hands them out again. `uuid()` and `ulid()` are
  random.
- **A changed key** (a corrected employee number) keeps the entity's values, which move to
  the new key. The old key is forgotten, so someone else who has it gets values of their
  own.
- **Parallel computes** (full syncs, batches of updates) check that no other entity took
  the key meanwhile before a result is applied, as they do for `unique()` claims.
- Two live entities with the same key are reported as a rule error, not merged: joining
  them on the key is the view's join rules' job.

!!! note "Limits"
    Values given before `permanent` was set are recorded when their entity is next
    recomputed after a source change, or when it is deleted, so a leaver's values are still
    given back on rehire. A full sync that changes nothing does not record them, and until
    they are recorded another entity with the same key is not seen as sharing it. Records
    are never removed: turning `permanent` off, or removing the attribute, leaves them in
    the store, and its `unique()` claims stay taken. No console page lists the records or
    releases one by hand.

## Reading other entities

A view's `references` declare attributes whose values identify other entities. Computed
attributes can then follow them:

```yaml
views:
  - name: people
    references:
      manager: { match: employeeId }        # manager holds the manager's employeeId
    computed:
      - name: managerName
        output: ref(e.manager).displayName
      - name: managerMail
        output: ref(e.manager).mail
      - name: isManager
        output: size(reports(e)) > 0
      - name: skipLevelMail
        output: ref(ref(e.manager).manager).mail
  - name: teams
    references:
      member: { view: people, match: employeeId }
    computed:
      - name: activeMembers
        output: refs(e.member).filter(m, m.status == "active").map(m, m.mail)
```

- `ref(x.attr)` gives the one entity `attr` points at; `refs(x.attr)` every entity a
  multi-valued reference points at, as a list to iterate with `map`, `filter` or `exists`.
- `reports(x)` gives the entities whose `manager` reference points at `x`.
  `referrers(x, "attr")` does the same for any reference, named as a literal string.
- Read an entity's attributes with `.attr`. `has(ref(e.manager).mail)` is `false` when
  there is no manager either.
- Paths can go up to 4 references deep (`ref(ref(e.manager).manager)`).
- A reference whose entity does not exist gives no value, not an error. Since 0.5.1 an entity
  the store cannot read fails the batch instead of reading as absent.
- When a referenced entity changes an attribute a rule read, the entities whose rules read
  it are evaluated again. The engine tracks which attributes each rule reads at the end of
  each path. Since 0.5.4, when only the key a path finds entities by changes (a group's
  `member`, a manager's `employeeId`), only the entities of the values gained or lost are
  evaluated again, not all of them.
- `ref()`, `refs()`, `reports()` and `referrers()` give related entities in the order of
  their ids, so a value made of several (`.join(", ")`) is the same after a restart. (Before
  0.5.4 the order could change after a restart; such a value may change once at the
  upgrade.)
- **Deep trees.** A rule may build on the same attribute of the entity above (a path, an inherited
  owner), level after level. From 0.12.0 a change at the top reaches every level at once. Up to 0.11.0
  it stopped after about 15 levels, and the values below stayed as they were, at a first load too: run
  `syncd full-sync` once after the upgrade if you have such a rule, since the upgrade computes nothing
  again by itself. A chain of more than about 130 levels loaded at one go may still stop early (a
  calculated figure); the log then says `cross-entity rules are still changing`, and `syncd full-sync`
  goes on from there.
- **Sensitive values.** What a rule makes from an attribute in `attributes.sensitive` is sensitive too.
  From 0.11.0 this follows the source fields as well: an attribute made from the field a sensitive one
  is made from is hidden, and so is a DN built from one. From 0.12.0 it also follows references: a
  reference matched on a sensitive attribute, a target attribute that holds DNs built from one, and a
  value computed from another entity's sensitive attribute are masked. `ref(e.manager).uid` stays
  visible unless `uid` is sensitive itself. See [Security](security.md#sensitive-attributes-and-reveal).
- Cross-entity functions work in computed attributes only, not in flows or publication
  mappings, and cannot be previewed on their own or run in test cases: `syncd test`
  reports such tests as skipped, not failed.

Publications export a reference attribute as the DN its entity has in the same target,
through the publication's own `references` map; see
[Configuration](configuration.md#publications-publications).

## Computing memberOf from groups

A person's groups (`memberOf`) can be computed from the groups that name them. The groups
are a view of their own, its `member` attribute is declared a reference to the people's
view, and a computed attribute of the people's view lists the groups whose `member` points
at the person. This keeps `memberOf` right when either side changes: a person added to or
taken out of a group, a group renamed or deleted, a person renamed. Since 0.5.4 it is
tested end to end (OpenLDAP read with syncrepl), and a change to a large group costs only
the people it gained or lost.

Use it when the groups come from a source other than the people (a database, another
directory), when the people's directory keeps no `memberOf` of its own, or when you need
the membership in rules and filters before it reaches a target. If the people's own
directory keeps `memberOf` (Active Directory; OpenLDAP with the `memberof` overlay) and you
need only that directory's groups, flowing it from the person's record
(`memberOf: source.memberOf`) may be enough.

### The configuration

```yaml
attributes:
  # memberOf and member are lists: read as lists in rules, diffed as sets on export.
  multi_valued: [memberOf, member]

views:
  - name: people
    sources:
      - connector: hr_db
        object: employee
        project: true
        flows:
          employeeId: source.emp_id
          # ...
      - connector: corp_ldap
        object: person
        join:
          - { entity: employeeId, source: source.employeeNumber }
        flows:
          # The person's DN in the directory the groups come from: what the groups'
          # member values equal.
          corpDn: source.dn
    computed:
      # The groups naming the person as a member, by their DNs.
      - name: memberOf
        output: referrers(e, "member").map(g, g.corpDn)

  - name: groups
    sources:
      - connector: corp_ldap
        object: group
        project: true
        flows:
          cn: source.cn
          corpDn: source.dn
          member: source.member
    references:
      # Each member value is a person's DN in corp_ldap: find the person whose corpDn
      # equals it. DNs differ in case often, so compare ignoring case.
      member: { view: people, match: corpDn, case_insensitive: true }
```

What each part does:

1. **The people hold the value the groups' members carry.** An LDAP group's `member`
   values are DNs, so the people's view flows the person's DN in that same directory
   (`corpDn: source.dn`). Groups whose members are employee ids, logins or mail addresses
   (a database table) match on that attribute instead: `match: employeeId`. Whatever the
   name, it must be set by a flow or computed attribute of the people's view.
2. **The groups' view declares `member` as a reference** to the people's view, with `match`
   naming that attribute. `case_insensitive: true` is what you want for DNs. It compares the
   text without case and does not unescape it, as the engine's own DN comparisons do since
   0.5.5 (`\,` and `\2C` alike): a `member` value spelt with `\2C` matches only a `corpDn`
   spelt the same way.
3. **The rule** `referrers(e, "member")` gives the groups whose `member` points at the
   person, in the order of their ids; `.map(g, g.corpDn)` takes each group's DN. Any
   attribute of the groups' view works: `g.cn` for names, or a computed one.
4. **`multi_valued`** makes `memberOf` (and `member`) a list everywhere: one group is a
   one-element list, none an empty list, and a target attribute built from it is diffed as
   a set. The list is sorted, so it doesn't change order from one evaluation to the next.

The two views may be read in either order, and a group may name a person before the person
exists: the reference resolves when the person appears.

### Using it

In rules and filters, like any list:

```yaml
computed:
  - name: vpnAccess
    output: e.memberOf.exists(g, g.startsWith("cn=vpn-users,"))
publications:
  - name: people_to_target
    filter: size(e.memberOf) > 0
```

To a target, mind what the target computes itself:

- **The target maintains `memberOf` itself** (Active Directory, where it is a back-link;
  OpenLDAP with the `memberof` overlay, where it is operational): it can't be written. Publish
  the groups instead, with their `member` exported through the publication's `references`
  map, and the target's own `memberOf` follows:

    ```yaml
    publications:
      - name: groups_to_target
        view: groups
        target: target
        dn: cn={cn},ou=Groups,dc=example,dc=com
        object_classes: [groupOfNames]
        attributes:
          cn: e.cn
        references:
          member: member       # each member as the DN the person has in this target
    ```

- **To put syncd's list on the person's entry** anyway (for an application that reads it
  there), export it as an attribute the target lets you write. syncd's own end-to-end test
  exports it as `seeAlso` (`seeAlso: e.memberOf` in the people's publication). The
  values are the DNs the groups have in the *source* (`corpDn`): export `g.cn` or build the
  target DN in the rule if the application needs the target's.

### What to check

- **The configuration's warnings.** Since 0.5.4 `syncd validate` and the console's check
  warn about the two mistakes that leave such a rule silently empty (see
  [Validation rules](configuration.md#validation-rules)):
  `view groups: reference member: e.member is not set by any flow or computed attribute of
  view groups; it points at no entity` (no flow sets `member`), and `view people: computed
  memberOf: reads corpDn of view groups's entities, which no flow or computed attribute of
  that view sets; it reads as absent` (the groups' view doesn't set the attribute the rule
  maps). A `match` attribute the people's view never sets is warned about as well (`the
  reference finds no entity`).
- **One entity in the explorer.** Open a person in the console's object explorer: `memberOf`
  lists their groups. An empty list where you expect groups means the warnings above, or
  `member` values that equal no person's `corpDn`: check that the people's view reads the
  same directory the groups do, and set `case_insensitive: true`.
- **Membership is direct.** A group whose `member` names another group matches no person, so
  nested groups are not followed: a person's `memberOf` lists the groups that name them
  themselves.
- **Tests and preview.** Rule test cases and the console's preview can't run a rule that
  reads other entities (it needs the rest of the configuration): `syncd test` reports such
  tests as skipped, and since 0.5.4 the visual editor and the Studio say so instead of
  "Does not compile" (see [Rules that read other entities](user-guide.md#rules-that-read-other-entities)). The configuration's check compiles the rule. Test it end to end, or
  with a [simulation](user-guide.md#simulate-designers).
- **Large groups.** Before 0.5.4, one person added to a group of 10,000 evaluated 10,000
  people's rules; now it evaluates that person's. The groups are read for such a rule
  without their member lists. A full sync still evaluates every person's rule, so very
  large groups make it slower (see [Joins and first reads](availability-and-sizing.md#joins-and-first-reads)
  and [Troubleshooting](troubleshooting.md#the-engine-at-work)).

## Dates and times

Sources send dates as text by default. Rules read that text as a timestamp in three ways:

- `timestamp(e.hireDate)`;
- implicitly, when text is compared with or subtracted from a timestamp
  (`e.contractEnd > now()`);
- as an argument of a time function (`formatTime(e.hired, "%Y")`).

Listing the attribute under the object's `timestamps` makes it arrive typed instead; see
[Connectors](connectors.md#binary-values-and-dates-from-sources).

`timestamp()` reads these forms; a form without an offset is UTC:

| Form | Example |
|---|---|
| RFC 3339, ISO 8601 | `2024-01-02T03:04:05Z`, `2024-01-02T03:04:05.123+01:00` |
| PostgreSQL | `2024-01-02 03:04:05.123456+00` |
| MySQL, SQL Server | `2024-01-02 03:04:05`, `2024-01-02 03:04:05.1234567 +01:00` |
| A date | `2024-01-02` (midnight) |
| LDAP GeneralizedTime | `20240102030405Z`, `20240102030405.5+0100` |

The digits must be ASCII: since 0.5.5 text with digits of another script (`２０２４-01-02`,
`٢٠٢٤-01-02`) is an error under the rule's error policy, where 0.5.4 panicked on some of it.

Any other form needs `parseTime(text, format, zone?)`. Durations take the units `d`,
`h`, `m`, `s`, `ms`, `us` and `ns`, combined (`1h30m`) and optionally negative.

### Effective dates

`effective()` and `effective_until()` make a value apply from, or until, an instant:

```yaml
computed:
  # Accounts appear three days before the start date.
  - name: provisioned
    output: effective(timestamp(e.startDate) - duration("3d"), true, false)
publications:
  - name: contractors
    filter: e.provisioned == true
    attributes:
      # The mail address is removed at the end of the contract.
      mail: effective_until(e.contractEnd, e.mail, null)
```

- `from` and `until` take a timestamp, or text that reads as one (`e.startDate`).
- Only the branch that applies is evaluated, so the other may read an absent attribute or
  be `null`.
- The engine notes the instant a rule's result changes next and keeps a timer for it in
  its store. At that instant the entity is computed again, and every publication of its
  view plans it again, so the value appears in the target on time, whether the engine
  ran all along or was restarted in between. A full recompute at that instant gives the
  same values: the result depends on the engine's time, not on when it ran.
- Pending timers show in `syncd status` (`timers: N pending, next due in ...`), on the
  console's engine page and in the metric `syncd_timers_pending`.
- They work in flows, computed attributes and publication mappings, and since 0.5.1 in
  computed group filters and join rules too: an entity joins or leaves a group at the instant,
  and a record whose join keys change then is correlated again (0.5.0 evaluated those only when
  something else changed). In a test case `now()` is 0 (1970), so `before` or `value` is what a
  test sees.

See [Change safety and lifecycle](change-safety.md#effective-dates) for joiners and
leavers built on them.

```yaml
computed:
  # Contract ends within 30 days.
  - name: expiringSoon
    output: daysBetween(now(), e.contractEnd) <= 30
  # A local date in the HR system's format, exported as GeneralizedTime.
  - name: startDate
    output: parseTime(e.start, "%d/%m/%Y", "Europe/Paris")
  # Active Directory account expiry, a year after hire.
  - name: accountExpires
    output: string(filetime(addMonths(timestamp(e.hireDate), 12)))

publications:
  - name: active_contractors
    filter: e.contractEnd > now()
```

## Binary values

Binary data passes through rules unchanged, so `jpegPhoto: source.jpegPhoto` and
`jpegPhoto: e.jpegPhoto` export the same bytes. `has()`, `coalesce()`, `==`, ordering, `+`
and `size()` work on bytes. Using bytes where text is expected (`lower(e.jpegPhoto)`,
`e.jpegPhoto + "x"`) is an error that suggests `base64()` or `hex()`.

```yaml
flows:
  objectGuidText: guid(source.objectGUID)        # 12345678-1234-5678-9abc-def012345678
  sidText: sid(source.objectSid)                 # S-1-5-21-...
  photo: source.thumbnailPhoto                   # bytes, as they are
publications:
  - attributes:
      employeeNumber: e.objectGuidText
      jpegPhoto: e.photo
      carLicense: hex(e.photo)
```

A binary value cannot go into a DN: a DN is text, so use `guid()` or `hex()` in a
`dn_attributes` entry.

## Test cases

Test cases are kept with the computed attribute and run without any source:

```yaml
computed:
  - name: vpnGroups
    output: e.memberOf.filter(g, g.contains("vpn")).map(g, upper(g))
    tests:
      - input: { memberOf: [cn=staff, cn=vpn-users, cn=vpn-admins] }
        expect: [CN=VPN-ADMINS, CN=VPN-USERS]
  - name: guidText
    output: guid(e.objectGUID)
    tests:
      - input: { objectGUID: { base64: "eFY0EjQSeFaavN7wEjRWeA==" } }
        expect: "12345678-1234-5678-9abc-def012345678"
  - name: departmentNumber
    output: lookup("dept_codes", e.department, "GEN")
    tests:
      - input: { department: Legal }
        lookups: { dept_codes: { Legal: LEG } }
        expect: LEG
```

| Key | What |
|---|---|
| `input` | Entity attributes: name to a string, int, bool, list of strings, or `{ base64: "..." }` bytes. |
| `lookups` | Lookup tables for this test, merged over the view's own tables (the test's entries win). |
| `expect` | The expected value, in the same forms. |

- Values are compared as sorted text, so list order does not matter and `4` equals `"4"`
  (both export as the text `4`). A value repeated in the output counts twice, so it fails
  against a single expected value.
- Timestamps are expected as RFC 3339 text; bytes are shown as `base64:...`.
- Tests compile the rule as the engine does, so attributes in `attributes.multi_valued`
  read as lists.
- `now()` is the start of 1970 (0) in a test, and `unique()` treats every candidate as
  free.
- Rules that read other entities (`ref()`, `referrers()`) cannot be tested this way; their
  tests are reported as skipped.

`syncd test -c config.yaml` runs every test, the [rule packages'](#package-tests) tests
too, and reports failures as `view <v>: computed <c>: test <n>: expected ..., got ...`.
Publishing requires every test to pass: the console will save a version whose tests fail
but not publish it, and the engine refuses to apply it. `syncd test --golden DIR` also
runs golden-file tests of whole publications (the `*.yaml` files in `DIR` and one
directory level down). With Git sync the console runs the golden tests beside the
configuration for every publish, through the editor, the API, Git auto-publish or
promotion, and refuses one that fails; since 0.5.0 it reads them at the version's own Git
commit. See [Golden-file tests](config-as-code.md#golden-file-tests).

**Time limits in the console, from 0.12.0.** A rule that goes through long lists (`all`, `exists`, `filter`,
`map`, one inside another) could keep the console busy for as long as it took. Now:

- A **preview** in the Studio is stopped after 5 seconds and says so. One runs at a time; another waits
  up to 30 seconds, then answers `503`.
- A configuration's **own test cases**, golden tests in Git included, are stopped after 30 seconds and
  count as failed. Such a version can be saved, but not published from the console, and there is no
  setting for it. Before you upgrade, time large golden tests with `syncd test`.
- Validating, saving and publishing wait up to 45 seconds for their turn, then answer `503`: have
  scripts try again.

`syncd test` and the engine have no such limit.

**Golden files that need an update.** More values count as sensitive from 0.12.0 (see
[Reading other entities](#reading-other-entities)), and a golden file that holds one in plain text no longer
matches. With Git sync the console refuses to publish while a golden test fails. Run `syncd test`
with the new release before you publish; `syncd test --update` writes the files again. Check in
the difference that values only turned into `<masked>`.

## Rule packages

A rule package holds functions and lookup tables written once, versioned and tested, and
shared between configurations: how a display name is formed, how a mail address or a
login is made. A configuration lists the packages it uses under `packages` (keys in
[Configuration](configuration.md#packages-packages)) and its rules call their functions.

### Listing a package

```yaml
packages:
  - name: gov-naming
    version: 1.2.0
    from: packages/gov-naming.yaml   # next to the configuration file
    pin: "sha256:3f2a..."            # optional: the file's SHA-256
views:
  - name: people
    computed:
      - name: displayName
        output: gov_naming.display_name(e)
      - name: mail
        mode: assign_once
        output: gov_naming.mail(e, "example.gov")
```

- `from` is a file relative to the configuration file's directory. Instead of `from`, a
  package can be written inline under the same entry, with `functions`, `lookups`,
  `tests` and `requires` as in a file.
- Reading the file checks the pin (`sha256:` and the file's SHA-256, its hex digits in
  either case since 0.5.1), that the file is the package named and that it has the version
  the configuration expects. Any difference is refused. (0.5.0's validation took an
  upper-case pin but its file check then refused it.)
- A configuration holds **one version of each package**: the same package at two
  versions is refused, so there is nothing to resolve.
- A configuration read from its file carries the package's content and the file's
  `sha256` once loaded, so a loaded configuration travels without the file.
- Since 0.5.5 a simulation asked for by a caller below the `configure` tier of
  [`api.access`](configuration.md#who-may-do-what-apiaccess) reads package files only inside the
  configuration's directory, and says of a file it cannot use only that, not its path, hash or
  text. The engine's own configuration, and a simulation by a `configure` caller, may name a
  file anywhere.

### The package file

```yaml
name: gov-naming
version: 1.2.0
description: Display names, mail addresses and sAMAccountNames by the naming standard.
lookups:
  titles: { dr: Dr., prof: Prof. }
functions:
  translit:
    params: [s: string]
    description: Plain ASCII for a name (Zoë -> Zoe, Ærø -> AEro).
    expr: s.ascii().trim()
  display_name:
    params: [p: entity]
    description: '"Surname, Given name" with an honorific, as the address book shows it.'
    expr: >-
      p.sn.trim() + ", " + (has(p.preferredName) ? p.preferredName : p.givenName).trim()
      + (has(p.honorific) ? " " + lookup("titles", p.honorific.lower(), p.honorific) : "")
  sam:
    params: [p: entity]
    description: An sAMAccountName, first initial and surname, at most 20 characters.
    expr: truncate((translit(p.givenName).substring(0, 1) + translit(p.sn)).lower(), 20)
tests:
  - expr: display_name(e)
    input: { givenName: Zoë, sn: Ærø }
    expect: Ærø, Zoë
  - expr: translit("Ærø Łódź")
    expect: AEro Lodz
```

| Key | What |
|---|---|
| `name` | Letters, digits and `-` (or `_`), starting with a letter. |
| `version` | Semantic versioning: `1.2.0`, `2.0.0-rc.1` (a pre-release sorts before its release). |
| `description` | Shown in the console. |
| `functions` | Name to `{ params, expr, description }`. `params` is a list of one-entry maps, `name: type`, in order. |
| `lookups` | Lookup tables, as a view's. |
| `tests` | Test cases; [below](#package-tests). |
| `requires` | Other packages this one calls, name to a version range: `requires: { gov-common: "^1.0" }`. |
| `wasm` | A module of [custom functions in WebAssembly](#custom-functions-in-webassembly): `{ from: <file>, sha256: <hex> }`. New in 0.5.0. |

Parameter types are `entity`, `string`, `int`, `bool`, `list`, `timestamp` and `any`.

A starter package is `examples/packages/gov-naming.yaml` in the source repository.

### Versions and requirements

A range in `requires` is one or more comparators joined by `,`, all of which must hold:

| Range | Allows |
|---|---|
| `^1.2` (also `1.2`, with no operator) | 1.2.0 up to, not including, 2.0.0 |
| `~1.2.3` | 1.2.3 up to, not including, 1.3.0 |
| `>=1.0, <2` | What the comparators say; `=`, `>`, `>=`, `<` and `<=` are taken |
| `*` | Any version |

Missing minor and patch numbers are zero. A required package must be listed in the
configuration too, at a version the range allows.

### Calling package functions

- A rule calls `<namespace>.<function>(...)`, the namespace being the package name with
  `-` as `_` (`gov-naming` is `gov_naming`).
- The compiler expands the call where it stands: the arguments are evaluated in the
  caller's scope, and the body runs with only its parameters visible. So a package
  function is as fast as the same expression written inline, and **the attributes its
  body reads count as the calling rule's own dependencies**: a computed attribute that
  calls `gov_naming.display_name(e)` is recomputed when `sn` or `preferredName` changes.
- An `entity` parameter takes the rule's root variable (`e`, or `source` in a flow), and
  the body reads attributes through it (`p.sn`); `has()`, `ref()` and the other entity
  functions work on it. Passing anything else is a compile error.
- Inside a package, its own functions are called without the namespace, and its own
  lookup tables by their own names. Everyone else reads them as `<namespace>.<table>`.
- A wrong number of arguments, a function calling itself (directly or through others),
  or an unknown function is a compile error. A value of the wrong type is an evaluation
  error. Absent values pass, a `list` parameter takes a single value as a one-element
  list, and a `timestamp` parameter reads text as `timestamp()` does.

### Package tests

A package's `tests` are expressions evaluated inside the package over `input` as `e`,
with every package's lookup tables and the test's own `lookups`. `now()` is 0 and
`unique()` treats every candidate as free, as in other test cases. They run with the
computed attributes' tests: in `syncd test`, the console's check and the publish gate,
and when the engine applies a configuration (`syncd validate` compiles but runs no
tests). A failure is reported as `package gov-naming 1.2.0: test 3: expected ...,
got ...`, and blocks publishing like any failing test.

### Where packages show

- `syncd status` lists the running configuration's packages:
  `package gov-naming 1.2.0 (packages/gov-naming.yaml sha256:3f2a...): 6 functions, 6 tests`,
  and names a package's module (`module sha256:66671f4139a1 with 3 functions`).
- `syncd config diff` has a `packages` section: a version bump reads
  `~ gov-naming 1.1.0 -> 1.2.0`, with the functions that changed, and for a module its new
  pin, size and every signature that changed (never its bytes). See
  [Configuration as code](config-as-code.md#rule-packages).
- The console's Studio lists package functions in its catalog and its previews call them.
  The configuration editor's **Packages** panel lists a version's packages with their
  version, pin, source and counts, and **Check for update** compares the file at the Git
  branch's head with the version's. Since 0.5.0 the console's **Compare** tab shows the
  functions that changed too, reading each side's packages at its own Git commit.

!!! note "Limits"
    The console stores no package files of its own. A configuration it publishes uses
    inline packages, packages from its Git repository, or files next to the engine's own
    configuration file; its module store holds only the WebAssembly modules of custom
    functions. A version saved before 0.5.0 has no Git commit: its file packages are read
    at the branch head, and the version compare falls back to their name, version, file
    and pin when the file has moved on, with a note saying so.

## Custom functions in WebAssembly

New in 0.5.0. When the function library lacks something (a proprietary identifier
checksum, a transliteration table for a script it does not cover, a legacy hashing
scheme), a rule package can carry a **custom function**: a pure function compiled to a
WebAssembly core module, called from any rule like the package's other functions. The
source repository's guide is `docs/CUSTOM-FUNCTIONS.md`, with a complete example in
`examples/wasm-functions` (a small Rust SDK and a module of check-digit functions).

```yaml
# packages/checksum.yaml
name: checksum
version: 1.0.0
wasm:
  from: ../wasm-functions/checksum.wasm      # relative to this package file
  sha256: 66671f4139a1260cefc07746952e2497b74233539c002b4972d49d257c1258a8
functions:                                    # CEL functions may call the module's
  employee_id: { params: [n: string], expr: n + luhn_digit(n) }
tests:
  - { expr: 'luhn_digit("7992739871")', expect: "3" }
```

```yaml
views:
  - name: people
    computed:
      - name: employeeId
        output: checksum.luhn_digit(e.employeeNumber)
        on_error: quarantine
```

- **What a function is.** A function of syncd's values (strings, integers, booleans,
  bytes, timestamps and durations, lists of those, and null) that answers with one such
  value or with a message saying why it failed. The module declares its functions, their
  parameter and result types and their documentation in a manifest (a `syncd.manifest`
  custom section), and every call is checked against it: the number of arguments and the
  types of literal ones when the rule compiles, the others as they are evaluated. A module
  function takes values, not the entity: pass its attributes (`e.employeeNumber`), not `e`.
- **What a module can never do.** It imports nothing: a module that imports anything is
  refused when it is loaded. So it has no I/O, clock, random numbers, network, files,
  environment or host functions (cryptographic ones included), and gives the same answer
  for the same arguments on every engine, in every preview, test and replay. Pass `now()`
  in from the rule if it needs the time. A start function, threads, SIMD, several memories
  and 64-bit memory are refused, and no state is kept between calls.
- **Pinned.** `wasm` needs `sha256`; a module whose bytes differ is refused when the
  configuration is read (`syncd validate`, `syncd run`, the console's check and publish). The
  example module's bytes follow syncd's version, so its pin changes with releases: the one above
  is that of 0.6.1, 0.7.0, 0.8.0, 0.8.1, 0.9.2, 0.9.3, 0.9.4, 0.10.2 and 0.12.0. The other one,
  `732b86516c19902d70c274dfbeb9bb15b57eb6766dd25beafca37cb1a5afc858`, is that of 0.5.5, 0.6.0, 0.7.1,
  0.9.0, 0.9.1, 0.10.0 and **0.11.0**. A package file of your own that pins the example module needs the
  value of the release whose module it uses; an upgrade changes neither your file nor your module.
  `from` is relative to the package file (to the configuration for an inline package).
  Without `from`, the console fills the module in from its module store by its hash (see
  below). A module is at most **1 MiB**: it travels inside the configuration, base64, so a
  loaded configuration carries it.
- **Calls.** Rules call `checksum.luhn_digit(...)`; the package's own CEL functions and
  tests call it without the namespace. A CEL function and a module function may not share
  a name. A changed module is a new package version.
- **Failures.** A function that returns an error, traps, runs out of fuel or memory,
  recurses past the call depth, or answers with a result that is too large or of another
  type than declared fails **that one call**, with an error naming the function, the
  module's hash and the cause. The rule's `on_error` decides; the engine carries on.

| Limit | Default | What it bounds |
|---|---|---|
| `engine.wasm_functions.fuel` | 10,000,000 (1,000 to 10^9) | Instructions per call: an endless loop stops there |
| `engine.wasm_functions.memory_mb` | 16 (1 to 1024) | The memory of one instance |
| Call depth | 1,024 | Recursion |
| Result size | 1 MiB | A larger answer is refused |
| Module size | 1 MiB | Larger modules are refused |

The runtime is **wasmi**, an interpreter (the product plan named Wasmtime, whose JIT cannot
run under the units' `MemoryDenyWriteExecute=yes`): 2.0.2 since 0.6.0, after 2.0.1 was yanked
upstream, and 2.0.3 since 0.7.0, after 2.0.2 was, each with the same interface. A call costs about 5 µs for the
example's check digit on a release build, against about 0.1 µs for a built-in such as
`upper()`: keep the library's functions for what they do.

**FIPS mode.** Modules are refused by default in FIPS mode, since a module's own code runs
outside the validated cryptographic module. `SYNCD_FIPS_ALLOW_WASM_FUNCTIONS=true` (or
`--fips-allow-wasm-functions`), on the engine and on the console, allows them, for modules
that do no security-relevant cryptography. See [FIPS 140-3 and DISA STIG](fips-and-stig.md).

**Testing.** Package tests and rule tests call module functions like any other and run the
module as the engine does, under the same limits: `syncd -c syncd.yaml test`. The console's
Studio preview and test runner use the same code, so a test passes in the Studio exactly
when it passes in `syncd test`.

**Through the console.** A designer of the engine uploads the module on the engine's
**Custom functions** page; someone else who edits that engine's configuration reviews it
(size, hash, functions and signatures, the difference from the previous upload of the same
name, the module itself) and approves it, both recorded in the audit trail with the
module's hash. A package then names the module by its hash alone:

```yaml
packages:
  - name: checksum
    version: 1.0.0
    wasm: { sha256: "66671f4139a1260cefc07746952e2497b74233539c002b4972d49d257c1258a8" }
```

The console fills the approved module in for its check, the Studio and publishing, and
publishes each package whole, module bytes included, inside the configuration it signs. A
module not uploaded, or not approved yet, makes the configuration fail its check. With Git
sync, a module may instead sit in the repository beside its package file (`from`) and be
reviewed with the change that adds it. Since 0.5.1 the console refuses a module written into
the YAML itself (`wasm.module`, in the configuration or in a package file) when a configuration
is checked, saved, imported or published: its bytes would skip the upload, its audit record and
its approval. Importing what an engine runs keeps each module's pin and drops its bytes, which
are filled in again from the module store. See the
[user guide](user-guide.md#custom-functions-enginesidfunctions).

**License.** Custom functions belong to the Extensibility pack: when the license does not
include it, the Studio marks them as locked, and a configuration that uses them cannot be
saved or published (see [Licensing](licensing.md#packs)).

!!! note "Limits"
    The release notes list these: an interpreter, not Wasmtime; no component model (the
    contract is a core ABI, described in WIT); FIPS mode was not run end to end; a module
    next to a hand-written configuration on the engine's host is not in HA snapshots or
    backups; the limits are the engine's, not per package; and the Studio's preview uses
    the default limits whatever the engine's `engine.wasm_functions` says.

## Authoring in the console

The console's Computed Attribute Studio edits a view's computed attributes in a
configuration version:

- the expression as CEL text, with completion and hover help from the function library,
  or as visual blocks (values, attributes, function calls, `+`, comparisons, conditions,
  lists) for those who would rather not write CEL. Up to 0.11.0 the blocks rounded whole numbers
  above 9,007,199,254,740,991 and could lose escapes in a text: look at such rules saved from the
  blocks view earlier;
- steps, with each step's value shown in a live preview on a real entity or on
  hand-written input, which can be kept as a test case;
- the test cases, run as you edit;
- what the attribute reads and what reads it;
- for `assign_once` attributes, the `permanent` setting ("Keep for good, by key"), also in
  the visual editor;
- the function catalog, which lists the built-in functions and the functions of the
  configuration's rule packages, grouped by package with their descriptions, and offers
  them as completions; custom functions in WebAssembly are listed with their signatures
  and marked as WebAssembly (or as locked, when the license leaves them out);
- completions of the view's attributes, a name that is not an identifier offered as
  `e["mail-alias"]`;
- a **Quality check** block, which tries a data-quality check on a sample of the view's
  entities from the engine: how many fail, and which.

Compiler errors and warnings (an attribute nothing sets, an unknown lookup table) appear as
you type. See the [user guide](user-guide.md) for the workflow, and simulate a version
before publishing to see how many entities change and what each target would receive.

## Worked examples

These come from the example configurations in the source repository (`examples/*.yaml`).

### Building names and codes

```yaml
views:
  - name: people
    lookups:
      dept_codes: { Engineering: ENG, Sales: SLS }
    computed:
      - name: displayName
        output: e.givenName + " " + e.sn
        tests:
          - input: { givenName: Jane, sn: Doe }
            expect: Jane Doe
      - name: departmentNumber
        output: lookup("dept_codes", e.department, "GEN")
        tests:
          - input: { department: Engineering }
            expect: ENG
          - input: { department: Legal }
            expect: GEN
```

### Cleaning database values in flows

Db2 pads fixed-width columns and reports names in upper case
(`examples/db2-via-jdbc.yaml`):

```yaml
flows:
  uid: lower(trim(source.USERID))
  givenName: trim(source.FIRSTNME)
  sn: trim(source.LASTNAME)
  title: trim(source.JOB)
  department: source.WORKDEPT
```

### A constant, and a filter on a source value

A literal string is quoted twice, once for YAML and once for CEL
(`examples/mysql-to-openldap.yaml`, `examples/oracle-via-debezium.yaml`):

```yaml
flows:
  title: '"Contractor"'
  uid: lower(source.LOGIN)
publications:
  - filter: e.status == "ACTIVE"
```

### Flags from a status

NORMAL_ACCOUNT (512) and SMARTCARD_REQUIRED when the person has a smart card, by name
with `uac()` and `uac_set()`:

```yaml
- name: accountControl
  output: 'uac_set(uac("NORMAL_ACCOUNT"), "SMARTCARD_REQUIRED", e.smartcard == "yes")'
  tests:
    - { input: { smartcard: "no" }, expect: "512" }
    - { input: { smartcard: "yes" }, expect: "262656" }
```

A publication's `account_control` block writes the same without a computed attribute
(`flags: [NORMAL_ACCOUNT]`); see
[Connectors](connectors.md#active-directory-conveniences).

### Multi-valued values from text

A team's members held as comma-separated employee ids, turned into a reference
(`member` must be in `attributes.multi_valued`):

```yaml
views:
  - name: teams
    sources:
      - connector: hr_db
        object: team
        project: true
        flows:
          name: source.name
          member: split(source.members, ",")
    references:
      member: { view: people, match: employeeId }
```

### A container built from data

```yaml
publications:
  - name: people_out
    dn: uid={uid},{dn:container}
    dn_attributes:
      container: >-
        coalesce(e.parentDn, "ou=" + escapeRdn(e.department) + ",l=" + escapeRdn(e.office)
        + ",o=Staff,dc=example,dc=com")
    create_containers: true
```
