# User guide

This guide walks through every screen available to signed-in users. What you see depends on the
permissions an administrator has given you. Administrator-only screens are described in the
[Administrator guide](admin-guide.md).

## Signing in

Open the portal's address in your browser. The login page shows the portal name and any notice
your organisation has configured (for example help-desk contact details), and, if configured, a coloured banner at the top and
bottom of every page.

If your organisation has turned on the **notice and consent banner** (the U.S. Government
information system notice), the login page shows it first. Read it and choose **I agree**; you
can't sign in until you do. You see it again before each sign-in.

=== "Username and password"

    Enter your **directory** username and password. These are the same credentials as your LDAP
    / directory account; the portal has no separate passwords.

    - After repeated failed attempts (8 within 15 minutes unless your administrator has changed
      it), further attempts from your address are refused for that username for a while ("Too many
      failed login attempts. Try again later.").
    - From v0.0.14 the portal also limits how many sign-in attempts one address makes a minute,
      whatever the username: *Too many sign-in attempts from this address* asks you to wait a
      minute.
    - If the portal cannot reach the directory, the page shows **Directory unreachable**.
    - From v0.0.6, a portal that serves **several directories** shows a **Directory**
      list above the username: choose the directory that holds your account (for example your
      forest or enclave). The browser remembers your choice for next time. With one directory there
      is no list. The same username in two directories is two different accounts, each with its own
      password and access.

=== "Single sign-on"

    If your organisation has set it up, the login page shows a button such as **Sign in with single
    sign-on**. You sign in at your organisation's identity provider and come back signed in, as long
    as the directory holds exactly one account for you (with several directories, you sign in to
    the first directory, in the order your organisation set, that holds an account for you). **Sign out** ends your portal session only,
    not your session at the identity provider, unless your organisation has set the portal to sign
    you out there too (from v0.0.4); you then come back to the sign-in page.

=== "Certificate (smart card)"

    If certificate sign-in is enabled, choose **Sign in with certificate** and let the browser
    present your client certificate (for example a CAC/PIV smart card).

    - Some sites sign you in automatically when your browser presents a valid certificate. After
      you sign out, automatic sign-in stays off until you click **Sign in with certificate** again.
    - If your certificate is refused, **Certificate not accepted** explains why. For example, it
      has expired, it wasn't issued by a trusted authority, or no directory account matches it.

Your session ends:

- after a period of inactivity (30 minutes by default; administrators may have a shorter limit).
  Leaving the portal open in a tab doesn't keep you signed in;
- a fixed time after you signed in, whatever you are doing (12 hours by default);
- when you sign in somewhere else, if your organisation limits how many sessions you may have:
  the oldest one ends;
- within a few minutes of your directory account being removed or, from v0.0.9, disabled or
  locked.

The sign-in page then tells you why you were signed out. Use the **Sign out** button in the top
bar to end your session yourself.

## Layout

| Area | Contents |
|---|---|
| Sidebar | **Home**, **My profile**, **Metrics**, then one item per directory you can read; **Group access** where it is on, and from v0.0.13 **Sponsored entries** once you sponsor an entry. Administrators also get the **Admin** section |
| Top bar | The bell for **background tasks**, your name, and **Sign out** |
| Banners | Optional fixed top and bottom banner (for example a classification marking) |

On narrow screens, the sidebar opens from the menu button.

From v0.0.14 the administration and metrics pages are loaded the first time you open one, so
people who never use them don't download them; meanwhile the page area shows a spinner. If the
portal was updated since your tab opened, the tab reloads once by itself to get the new version.
If a page still can't be loaded, or fails while it is shown, the page area says *This page could
not be loaded* or *Something went wrong on this page*, with a **Reload** button; the rest of the
portal keeps working.

## Home

The home page lists the **Directories** you have access to, each with its icon and description.
Read-only directories carry a **Read only** badge ("White pages: read only for everyone"). A
**My profile** card links to your own entries. If no directory has been set up yet, you see
*No directories yet*.

## Browsing a directory

Choose a directory in the sidebar (address `/d/<slug>`).

- **Search**: type in the search box to match the directory's quick-search attributes (substring
  match).
- **Sort**: click a column heading. Click again to reverse the order. The default sort is the
  directory's title attribute.
- **Paging**: 25 entries per page, with previous/next buttons. From v0.0.14 the list sorts every
  matching entry, not only the first 1,000, so every page can be reached. In a directory the
  portal sorts itself, a search with more than 10,000 matches (unless your administrator changed
  that) shows "10,000+ entries" and says the list holds the first 10,000, sorted among themselves.
- Click the first column of a row to open the entry.
- **New ...** (for example *New employee*) appears when you may edit the directory.

Search, sort and page are kept in the address, so you can bookmark or share a view. From v0.0.14
the search box follows the address when it changes by navigation (**Back**, a link in the sidebar),
instead of keeping the old text. A page past the end of the list (an old link, or entries removed
since) says *Nothing on this page* with a button to the last page (or to page 1 when nothing is
left).

## Viewing an entry

The entry page shows the entry's title, its DN (with a **Copy DN** button; from v0.0.14, where the
browser doesn't allow copying, *Copy failed: select the DN and copy it by hand.*) and a **Details** card
with the form's fields, grouped by section. Drop-down values are shown with their option labels.
For example, a manager's DN appears as the person's name.

- **Show raw attributes** displays the entry in LDIF-like form (`dn:` plus every
  `attribute: value` returned). Password attributes are never sent to the browser.
- **Edit** and **Delete** appear when you have edit access.
- **History** (administrators only) opens the audit log filtered to this entry.

## Creating an entry

1. In the directory, click **New ...**.
2. If the directory allows several containers, choose one in **Create in** (the parent DN for the
   new entry).
3. Fill in the form. Required fields are marked. Fields may be free text, text areas or drop-downs,
   and can hold one value or several.
4. Click save. The entry is named from the form's naming attribute (for example `uid=jdoe,...`).

Drop-downs work in one of these ways:

- a fixed list, which may also accept your own values
- a list loaded from the directory
- **search as you type**: start typing (usually at least 2 characters) and pick from the matches.
  Each word you type must match one of the configured attributes (such as name, user ID or e-mail).

Values are validated in the browser and again on the server: required fields, single-value fields,
formats (e-mail, phone, URL, number, DN), patterns, maximum length and drop-down options. Errors
are shown next to the field.

## Editing and deleting

- **Edit** opens the form with the current values. Only attributes you changed are sent to the
  directory.
- Changing the value of the naming attribute (for example `uid`) **renames** the entry. From
  v0.0.9 your other changes are made first and the rename last. If the directory refuses the
  rename (for example because the name is taken), the message says *The other changes were saved,
  but the entry was not renamed* and gives the entry's name as it is now: the other changes are
  kept.
- If somebody else changes the entry while you have its form open, the form says *This entry
  changed since you opened it* (v0.0.9). Saving sends only the fields you changed, so their
  change is kept; **Discard my changes and load the current entry** starts again from the entry
  as it is now.
- From v0.0.14 a save over a field somebody else changed after you opened the form is refused:
  *Someone else changed Job title after you opened this entry, so your changes were not saved.
  Load the current entry and make your changes again.* The form then offers the current entry.
  Fields nobody else touched save as before, and in a member list only your own additions and
  removals are made, so members somebody else added or removed meanwhile stay as they left them.
- **Delete** asks for confirmation (*Delete entry?*) and then removes the entry from the directory.

You can only read and write entries inside the directory's namespace. The portal rejects anything
outside it. From v0.0.9 that includes a value that would take the entry out of the directory: if the
directory only lists, say, the Sales department, an entry can't be saved there with another
department (*it would not match the directory's filter*). Read-only (white pages) directories can never be edited, not even by administrators.

## My profile

**My profile** (`/me`) shows who you are and where you appear across the directories:

- **Your account**: username, display name, distinguished name, e-mail, groups, whether you are an
  **Administrator**, and how you signed in (with the certificate subject for certificate
  sign-ins).
- **Your entries**: for every directory that is set up to find you (for example where the entry's DN
  is yours, or where you are a `member` of a group, or a device's assigned user), the matching entries.
- **Self-service**: fields marked as self-service can be edited here on your own entries, even if you
  have no edit access to the directory itself. Other fields stay read-only.
- **Not listed in**: directories that could not find an entry for you.

If no directory can locate you, the page shows *No directories can locate you*.

From v0.0.4, a directory that finds you by an attribute (such as your `uid` or `mail`)
shows a message instead of your entries when that match is not safe: when it finds more than one
entry for you, or when users can edit one of the matched attributes in self service. Ask an
administrator to fix the directory's set-up.

## Group access

**Group access** (`/groups`, from v0.0.7) appears in the menu when an administrator has turned it
on for a directory of groups. It shows the groups of the directory you signed in to.

- **Find groups** by name or description. Each group shows whether you are a member, own it, or
  have asked to join.
- **Request access**, with a reason (some directories require one). **My requests** lists your
  requests and their answers; you can withdraw one that is still open.
- **My groups** lists the groups you are in. You can **leave** a group when its directory allows it;
  otherwise ask its owners.
- **To review** (for a group's owners): approve or reject requests, with a note the requester sees.
  The menu shows how many requests are waiting. You can't decide your own request.
- **Owners** open a group to add people (search by name, login or e-mail) and remove members.

Some groups can be looked up but don't take requests (**Closed to requests**); ask their owners or
an administrator. Group access comes with your organisation's license for the directory editor or
for **My profile**.

From v0.0.11, depending on how your administrator has set the directory up:

- **Open groups.** A group marked **Open to join** has a **Join** button instead of **Request
  access**: you are a member at once, without anyone's approval.
- **Access until a date.** When you ask to join, **Access until (optional)** is the last day you
  need the access. The owner who approves may shorten it. Your groups then show **Member until**
  that day: you belong to the group through it, and the portal removes you shortly after it has
  passed (days are counted in UTC). Some directories limit how long any membership lasts; you then
  get an end date even when you ask for none. To stay longer, ask the owners to move the date, or
  ask again afterwards.
- **Requests that nobody answers** may expire after a number of days. **My requests** then shows
  *Nobody answered within N days. You can ask again.*

From v0.0.13, where your organisation's identity governance console decides who holds the groups
of a directory (**governed** groups), your request goes to the console's approval workflow instead
of the group's owners. **My requests** shows its state there and links to it in the governance
portal; withdraw it there, not in the portal. Joining such a group is always a request.

### If you own a group

Open the group from **Group access** (or from a request in **To review**). From v0.0.11 its page
has more for owners:

- **Requests to join** lists the open requests. With several, tick the ones you want (or **Select
  all shown**) and use **Approve selected** or **Reject selected** with one note for all, at most
  50 at once. If one of them could not be decided (somebody else answered it meanwhile, for
  example), the result says which and why; the others are decided.
- When you approve a request that asks for access until a date, you can set an earlier date under
  **Access until (optional)**, not a later one.
- **Members.** Besides adding people one by one:
    - **End date for people you add (optional)** gives the people you add a last day in the group.
    - **End date** next to a member sets, changes or removes theirs. Where the directory limits
      how long memberships last, a date can be moved within that limit but not removed.
    - **Add from a list**: paste logins, e-mail addresses or DNs, one per line (at most 200), and
      choose **Check the list**. You see who was found, who is already a member, which lines nobody
      matches and which match several people (use their login or DN instead). Nothing is added
      until you confirm with **Add N people**.
    - **Export CSV** downloads the members with their name, login, e-mail, DN and end date (when
      your organisation's license includes the directory editor).
- **Owners.** Where the directory allows it, **Make owner** adds a person as an owner and
  **Remove** takes an owner away. The last owner can't be removed: add another one first.
- **Past requests** lists the group's decided, withdrawn and expired requests of the last year,
  newest first: who asked and why, who decided, when, and the note.

From v0.0.14 owners add only people as members; ask someone who may edit the directory to add a
group as a member. Members that aren't people are shown by their DN's first value. If a group
can't be read, its page shows the reason and **Try again**.

### If you own an organizational unit

From v0.0.12, where your administrator has set it up, the owners of an organizational unit (for
example `ou=groups`) create and delete the groups directly in it, without edit access to the
directory:

- **New group** on the **Group access** page: choose the unit under **Create in** if you own
  several, fill in the form and choose **Create group**. You become the group's owner and, where a
  group needs a member, its first member, unless you name others.
- **Delete group** on the page of a group directly in your unit, after a confirmation that names
  the group. Its open requests are closed with the note *The group was deleted.*

Owning a unit gives you nothing over the groups of the units below it, nor over the members of
groups you don't own.

## Sponsored entries

**Sponsored entries** (from v0.0.13) appears in the menu once you are the sponsor of an entry that
ends on a date, such as a contractor's or a guest's account. It lists those entries with their end
date and the days left. Each day from a number of days before the end (14 unless your administrator
changed it), you are mailed about each entry ending soon, where your organisation has set up mail.

To keep an entry that is still needed, choose a **New end date** and **Extend**: later than the
current date and than today, and no later than the date shown under the field (the longest extension
your administrator allows, 180 days from today unless changed). You can only move the date out,
never in, and you need no edit access to the directory for it.

## Metrics

**Metrics** (`/metrics`) offers statistics and charts computed from the directories you can
read. Every chart reads one directory, so it covers only entries you're allowed to see.

From v0.0.11 the metrics home page, the directory overviews and the dashboards **keep their
results until you refresh them**. Going to another page and coming back shows the same numbers
again, with the time they were computed, instead of computing them again. Use **Refresh** on an
overview or a dashboard, or **Refresh counts** on the home page, for current numbers. Reloading
the page in the browser also fetches them again.

### Metrics home

- **Entries per directory**: an entry count for each directory you can read. **Refresh counts**
  counts again; *Counted at* says when the numbers shown were counted.
- **Directory overviews**: a ready-made dashboard for each directory.
- **Dashboards**: dashboards that administrators have shared with all signed-in users. Dashboards
  that are not shared are marked **Admins only** and are visible to administrators only.

### Directory overview

Generated automatically from the directory's form. It shows:

- the entry count
- new entries per month
- a breakdown for every drop-down field and e-mail domain
- containers (for subtree directories)
- values per entry for multi-valued links (for example group members)
- how completely each field is filled in

### Working with a chart

| Control | Does |
|---|---|
| **Show table** / **Show chart** | Toggle between the chart and its data table |
| **Download CSV** | Save the chart's data as a CSV file |
| **Open in the explorer** / **Customize in the explorer** | Open the chart in the explorer to change it |
| **Refresh** (overviews and dashboards) | Compute the page's charts again. Until you do, the page shows the results it has, with the time each was computed |

In the explorer a chart is computed as you change its settings; the server reuses a result for a
short time (60 seconds by default). A chart marked as partial read more entries than the configured
limit allows, so its numbers cover only part of the directory.

From v0.0.14 a change an administrator makes to the portal's set-up (a directory, a form, the
schema) is reflected in the next charts computed, without waiting for that time. Renaming a chart
or changing its chart type in the explorer doesn't compute it again. A chart that can't be computed
shows its own error, and the other charts of the page are shown as usual. Dates are grouped by days
in UTC, and weeks start on Monday.

### Explorer

**Explore** (`/metrics/explore`) builds a chart from any directory you can read. The chart updates
as you change the settings:

| Measure | Shows | Chart types |
|---|---|---|
| Count | Number of entries | number |
| Breakdown | Entries per value of an attribute (top N, the rest as "Other", missing as "(none)"), optionally split by a second attribute | bars, columns, donut, stacked bars, table |
| Completeness | Share of entries with a value, per attribute | bars, table |
| Over time | Entries per day, week, month, quarter or year of a date attribute, optionally as a running total | columns, line, area, table |
| Numbers | Count, average, median, lowest and highest, plus a histogram, of numeric values or of how many values each entry has | columns, number, table |

Values can be grouped before counting, for example by lower/upper case, e-mail domain, the name in
a DN, its parent container, the first N characters, a regular expression's first group, or a
date's year, quarter, month, week or day. An extra LDAP filter narrows any chart.

You can chart the attributes the directory shows you (form fields, list columns, title) and
entry timestamps. The explorer settings live in the address, so you can bookmark a chart or send it
to a colleague. Administrators also see **Add to dashboard**.

## Background tasks

Metrics that take longer than a couple of seconds, and all data analyses, continue on the server in
the background. The **bell** in the top bar lists your recent tasks:

- While a task runs, its page shows what it is doing (for example "Reading Devices"), how many
  entries it has read and, when the source has been read before, how far along it is. You can
  cancel it.
- You can leave or close the page. When the task finishes, the portal shows a notification with a
  link to the result. With **Notify me on this device**, you also get a desktop notification while
  the tab is in the background. Tasks whose page is open are not announced; the page simply shows
  the result.
- Each entry in the bell list shows the task's status (running, ready, failed or cancelled). You
  can remove finished tasks from the list.
- Asking for the same result while it is computing joins the running task. Opening a result
  shortly after it finished shows it without computing it again.
- Each user can have a limited number of tasks running or queued at once (5 by default). Tasks are
  lost if the server restarts; where the portal runs on several servers, a task whose server
  stopped shows as failed (*The server running it stopped before it finished*). Run it again.
- From v0.0.14 a chart computation still running after 10 minutes (unless your administrator
  changed that) stops and fails. Your own metrics tasks use at most half of the server's metrics
  workers, so a few of yours may show as queued while others' run. Cancelling a queued task removes
  it at once.

## Exporting data

| What | How |
|---|---|
| Chart data | **Download CSV** on any chart (overviews, dashboards, explorer) |
| Analysis findings (administrators) | **CSV** on an analysis result: every finding matching the current filters |
| Custom schema (administrators) | **Export custom** on the Schema page (`.schema` file) |
| A single entry | **Show raw attributes** on the entry page, then copy the text |
| A directory's entries | **Export CSV** or **Export LDIF** on the directory page: the entries matching your search (all of them without one), up to 10,000 by default, with the form's fields and never passwords |
| A group's members | **Export** on the group's page (CSV or LDIF). Owners can also use **Export CSV** on the group's page under **Group access** (v0.0.11), which adds each member's end date |

## Importing entries and changing members in bulk

Where you may write to a directory:

- **Import** takes a CSV in the export's layout or an LDIF file. **Check file** first shows, row by
  row, what would be created, updated, left unchanged or refused, without writing anything; then
  **Import** writes. Every entry is checked like a form you saved yourself. If the page loses
  contact with the server during a long import, it says that the import may still be running or
  have finished: check the task in the bell menu before you import again.
- On a group, **Change members in bulk** adds and removes many members at once (one per line).
- From v0.0.14 binary attributes (photos such as `jpegPhoto`, certificates) are read and written
  as base64 in CSV files and on forms, and as their bytes in LDIF. Before, a photo saved through
  the portal could be stored as its base64 text; ask an administrator to upload such a value again.
- While a check or an import runs, its dialog can't be closed and nothing else can be started from
  it (v0.0.14).

See [Import and export](import-export.md) for the file formats and limits.

## Errors you may see

| Message | Meaning |
|---|---|
| *You do not have access to this directory* | No view permission for that directory |
| *This directory is read only* | Writes through a white pages directory are not allowed |
| *The other changes were saved, but the entry was not renamed ...* | The directory refused the new name; your other changes are kept. See [Editing and deleting](#editing-and-deleting) |
| *... (it would not match the directory's filter ...)* | With these values the entry would no longer belong to this directory, so it was not saved |
| *This group is open: join it without a request* | Use **Join** on the group |
| *The access asked for can be shortened, not extended* | An approval's end date can't be later than the day the requester asked for |
| *Memberships here have an end date* | This directory limits how long memberships last, so a member's end date can be moved but not removed |
| *Someone else changed ... after you opened this entry, so your changes were not saved* | From v0.0.14: somebody else changed one of the fields you changed. Load the current entry and make your changes again. See [Editing and deleting](#editing-and-deleting) |
| *The entry was changed by someone else while this change was being saved* | From v0.0.14, where the directory supports it: the entry changed between the portal's read and its write. Reload the entry and make the change again |
| *Too many sign-in attempts from this address* | From v0.0.14: too many sign-in attempts from your network address in a minute. Wait a minute, then try again |
| *Nothing on this page* | From v0.0.14: the page asked for is past the end of the directory's list. Use the button to go to the last page |
| *This page could not be loaded* | From v0.0.14: the page's files couldn't be fetched (the portal was updated, or the connection was lost). Use **Reload** |
| *You can only edit your own entry* | A self-service edit was attempted on another entry |
| *Authentication required* | You are not signed in, or your session has ended; sign in again |
| **Signed out**, on the sign-in page | Your session timed out (idle, or the maximum session length), or ended because you signed in elsewhere; the notice says which. Sign in again. *Your session has ended* without a reason means your directory account was removed, disabled or locked: if you can't sign in again, ask whoever manages your account |
| *... is not included in this portal's license* | That feature isn't licensed for your organisation; ask your administrator |
| *Page not found* | The address doesn't match any screen |
