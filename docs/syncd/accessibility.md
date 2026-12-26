# Accessibility

From syncd 0.5.0 the web console is checked against **WCAG 2.1, levels A and AA**, on every build,
and its makers have written a **self-audit** against those criteria and a **draft accessibility
conformance report** in the VPAT 2.5 international layout (WCAG, Revised Section 508, EN 301 549).
Both are self-assessments: nobody has tested the console with a screen reader or other assistive
technology, or with users, and no accessibility auditor has reviewed them. syncd does **not**
claim conformance: the report lists several criteria as only partially supported (see
[Known limits](#known-limits)).

This page describes syncd 0.8.0 (tag `v0.8.0`, commit `5fc0d9f`). The self-audit and the draft
report in the source still describe 0.5.0's console, with a section added in 0.7.0 for the
governance pages; what 0.5.1, 0.5.5, 0.6.0, 0.7.0, 0.7.1 and 0.8.0 change for accessibility is
noted below. 0.5.2, 0.5.4 and 0.6.1 change nothing for accessibility. 0.7.0 adds the
[governance pages](#the-governance-pages), which the automated checks scan on every route in
both themes; 0.8.0 reworks them, with labels, focus and status words in common (see
[What 0.8.0 changes](#what-080-changes)). **The screen-reader pass of the reviewer's and the
requester's pages, which the plan asks for, has not been done**. 0.8.1 (tag `v0.8.1`, commit
`f102341`) and 0.9.0 (tag `v0.9.0`, commit `4a9a6ab`) are in
[What 0.8.1 and 0.9.0 change](#what-081-and-090-change). 0.9.1 (tag `v0.9.1`, commit `7919791`)
changes no console page: the console compiles against the new engine API and shows nothing new.
0.9.2 (tag `v0.9.2`, commit `fb61cab`), 0.9.3 (tag `v0.9.3`, commit `5379f8b`) and 0.9.4 (tag
`v0.9.4`, commit `d124a62`) add a few controls and dialogs; see
[What 0.9.2 to 0.9.4 change](#what-092-to-094-change). 0.10.0 (tag `v0.10.0`, commit `987581d`)
adds a page for errors and two columns on **Users**; see
[What 0.10.0 changes](#what-0100-changes). 0.10.2 (tag `v0.10.2`, commit `021e3bd`) changes
nothing for accessibility. 0.11.0 (tag `v0.11.0`, commit `feca3d6`, the latest release published)
and 0.12.0 (commit `aab2c74`, not yet tagged or published at the time of writing, 26 December
2026) add pages and correct focus and contrast; see
[What 0.11.0 and 0.12.0 change](#what-0110-and-0120-change). Neither updates the self-audit or
the draft report.

## How it is checked

| Check | Status |
|---|---|
| Automated accessibility scan | **axe-core 4.14** through Playwright, with the rule tags `wcag2a`, `wcag2aa`, `wcag21a` and `wcag21aa`, in Chromium, on every route of the UI and every dialog, each in the light and the dark theme: 104 checks (64 page states, 40 dialog states), 208 scans (`console/web/e2e/a11y.spec.ts`, and `x509.spec.ts` for the sign-in page with certificate sign-in). The build fails on a violation axe rates serious or critical, and a test fails for a route that no check visits. The run at 0.5.0 reports no violation of any impact. 0.5.1 adds a check of the dialog that now confirms a password reset before the one-time password is shown; the counts above are 0.5.0's. 0.7.0 adds the governance pages: 33 page states, each in both themes, and three of their dialogs (see [The governance pages](#the-governance-pages)); 0.7.1 and 0.8.0 add states of the settings page, the **Add a system** dialog and a person's page. The run at 0.8.0 is 25 tests |
| Exclusions from the scan | The insides of the Monaco code editors and React Flow's own canvas, controls and attribution, which the libraries generate. Their names, keyboard behaviour and the alternatives around them are tested instead; colour contrast inside them is **not** verified |
| Keyboard and behaviour tests | In the same suite: the skip link, page titles and the announcement of a navigation, status regions, every dialog (its name, focus moved in and kept in, **Escape**, focus given back), the notice before sign-in, adding and removing a role assignment, unlocking an account, the Promote dialog, leaving the code editors, the data flow designer without a pointer, focus order against visual order on eight pages, reflow at 320 and 640 CSS pixels on seventeen pages and two dialogs (twenty-one pages from 0.9.0), and text spacing on five pages |
| Contrast | Calculated for the palette steps the UI uses for text, field borders and the focus ring: body text 17:1 (light) and 16:1 (dark), secondary text 4.8:1 and 6.7:1, field borders 4.8:1 and 6.7:1, the focus ring 5.3:1 and 6.7:1 |
| Screen-reader and assistive-technology testing | **Not done**: no NVDA, JAWS, VoiceOver, TalkBack or Orca, no magnifier, no speech input, no switch. Names, roles and live regions were checked in the accessibility tree through Playwright and axe, which is not the same as hearing them |
| Browsers | Chromium only (Playwright 1.56). Firefox, Safari, and high-contrast and forced-colours modes were not tried |
| Roles and states | Scanned as an administrator of everything, and as an operator of one engine, a viewer, a designer and an auditor of everything, and an auditor and an administrator of one environment. Not scanned: the governance roles (a person's own pages are scanned as the administrator, not as a `participant`), other roles at the scope of one engine or environment, the roles dialog of an account that signs in through an identity provider, and states the test fixture does not produce (an HA pair, drift findings, quarantined entities, the password synchronisation card, expiring certificates, a FIPS build) |
| Banner colours | The server refuses any banner whose text-to-background contrast is below 4.5:1; a unit test covers the calculation |

axe decides perhaps a third to a half of the success criteria on its own. Whether a label is a
good label, whether an order makes sense, whether an error message helps, were judged by reading
the code.

The checks found, and 0.5.0 fixed: insufficient contrast of secondary text (mostly in the dark
theme), a malformed definition list on the dashboard, the PagerDuty **Routing key** button and
an account's **change** roles link named differently from what they show, scrolling regions (the
audit log's table, the dependency graph, the notice before sign-in) that the keyboard could not
reach, a refused Audit log page without its heading, and focus lost while the Promote dialog
waited.

## Conformance documents

In the syncd source repository, under `docs/accessibility/`:

| Document | What it is |
|---|---|
| `wcag-2.1-aa-self-audit.md` | The self-audit: each WCAG 2.1 A and AA success criterion with its status (Supports, Partially supports, Does not support, Not applicable), how it was checked (axe rule, test or reading), and remarks; the scan's results, its exclusions, the exported documents, and the known limits in one list |
| `vpat-2.5-draft.md` | A **draft** Accessibility Conformance Report, VPAT 2.5 international edition: WCAG 2.1 A and AA (and so 2.0), Revised Section 508 and EN 301 549 V3.2.1, with exported PDF files answered under EN 301 549's chapter on non-web documents. Not reviewed by an auditor, not a certification and not a legal claim of conformance |

Both cover the console's web interface and the files it exports, not the `syncd` and `syncdctl`
command lines or the engine's API. Contact for both is the project's issue tracker; there is no
separate accessibility contact. Ask ENS Solutions when a procurement needs a reviewed report.

## What the console offers

- **Language and structure**: the page declares `lang="en"`. The banners, the header, the main
  navigation (labelled **Main**), the main content and the footer are landmarks. Each page has one
  level-one heading, and cards and dialogs have their own headings.
- **Skip link** (from 0.5.0): the first **Tab** on any page reaches **Skip to main content**, which
  moves the focus to the main content.
- **Page titles** (from 0.5.0): each page's title is its heading and "syncd console" ("Audit log ·
  syncd console"), and a navigation inside the console is announced.
- **Forms**: every form field has a label tied to it, and a field's hint is linked as its
  description; groups of checkboxes (token scopes, webhook events, the roles of a new account) are
  named groups. Buttons that show only an icon have a text name (for example **Reset password of
  …**, **Remove engine**, **Retry …**, **Discard …**); decorative icons are hidden from assistive
  technology. Row buttons name what they act on: **Revoke &lt;token&gt;**, **Send a test to
  &lt;webhook&gt;**, **Edit ops-chat**, **Change roles of &lt;account&gt;**, **Review group
  &lt;group&gt;**, **Join &lt;record&gt; to &lt;entity&gt;**. Since 0.5.0 a PagerDuty webhook's
  **Routing key** button is named **Routing key of &lt;webhook&gt;**, matching what it shows. Sign-in
  and password fields carry `autocomplete` for password managers.
- **Messages**: errors are announced as alerts (`role="alert"`), and other notices (success,
  information, warnings, the count of audit entries shown, a promotion's result) as status
  messages. From 0.5.5 a request the console has not answered within ten minutes is given up,
  and the page says so ("The console did not answer within 10 minutes ...") instead of waiting
  for good.
- **Keyboard**: everything is reached with standard links, buttons and form controls, and the
  keyboard focus has a visible outline, fields included. Dialogs are native modal dialogs, named by
  their title: focus moves in and stays inside while one is open, **Escape** closes it, and focus
  goes back where it was. A frame that scrolls (a wide table, the notice before sign-in) takes a tab
  stop while its content overflows.
- **Code editors**: the YAML editor and the expression editors use **Tab** for indentation. Press
  **Escape**, then **Tab** (or **Shift+Tab**), to leave an editor; the page says so beside each one.
- **Data flow designer**: **Tab** reaches nodes and edges, **Enter** selects, the arrow keys move a
  selected node, and **Delete** removes a selected source edge (it no longer removes a node). The
  **Connections** list under the graph does the same edits as forms: add an object to a view,
  publish a view to a directory, remove a source. Everything can also be done in the **Forms** view
  and the **YAML** tab.
- **Dependency graph**: "The same as a list" under the picture has its content in text.
- **Expression editors**: CEL expressions can be built as **Blocks** (made of drop-downs, fields and
  buttons) as well as typed in the code editor.
- **State**: toggles such as the metrics time window and the visual editor's **Forms** / **Data
  flow** switch say whether they are pressed; the editor's tabs say which is selected; the selected
  item in the configuration editor's list is marked as current; a count of errors on an item is
  read out as text, not only shown as a red icon.
- **Status shown as text**: engine, source, version and dead-letter states, held-change reasons, HA
  roles, audit severities, output states, correlation scores, whether an engine's password keys are
  sealed, and the dashboard's data-quality counts are words, not colour alone. From 0.5.0 high CPU
  and memory carry a warning sign named "High", old and new values in an entity's history and on
  the **Compare** tab are marked up as deleted and inserted text with "was" and "now", and the one
  link inside a sentence is underlined.
- **Charts** (live metrics): each chart is an image with a name, can be focused, and is read with the
  arrow keys, **Home** and **End** (**Escape** clears); the values at the chosen point are announced
  as a status message. Each series is named in a legend and labelled at the line's end, and a table
  under the charts gives the same rates as numbers.
- **Sparklines**: the dashboard's CPU and memory sparklines are images with a name, with the current
  values beside them as text. The **Data quality** page's sparklines (the last seven days and, from
  0.5.0, the last 24 hours) are images whose name reads out every count.
- **Downloads**: the reconciliation report comes as CSV, Excel (from 0.5.0) or PDF, and an entity's
  lineage as JSON or PDF. From 0.5.0 the PDFs are **tagged** (PDF 1.7 with a structure tree in
  reading order, headings, tables with header cells, the language and the title; page furniture
  marked as artifacts) and print Latin, Greek and Cyrillic text. They were checked with qpdf and
  poppler, **not** with veraPDF, PAC, Acrobat or a screen reader, and make no PDF/UA claim. From
  0.5.5 a PDF report holds at most 20,000 rows: a larger one is refused as PDF (download CSV or
  Excel, which have no such limit), and a scheduled one is cut there, saying so in its mail.
  From 0.7.0 the governance reports, and a campaign's evidence report, come as CSV, Excel or
  PDF too; a campaign report is refused as PDF above 20,000 items and as Excel above 200,000,
  and comes as CSV at any size.
- **Light and dark, and motion**: the console follows the operating system's light or dark setting
  and, from 0.5.0, its reduced-motion setting (spinners stand still, transitions are off).
- **Banners**: the top and bottom [banners](admin-guide.md#banners) are text in landmarks that
  assistive technology reads, and their colours must contrast at least 4.5:1 (WCAG AA for normal
  text). White on yellow, for example, is refused.
- **Notice before sign-in**: with the consent banner on, the notice is shown alone, scrolls from the
  keyboard, and is acknowledged with a button.
- **Confirmations** (from 0.5.1): leaving an editor (the configuration editor, the Studio) with
  unsaved changes opens a **Leave without saving?** dialog (**Stay**, **Leave and discard**), and
  **Disable** and **Reset password** on the **Users** page ask first, in the same native modal
  dialogs as the rest. A sign-out the console did not confirm is said in an alert, **Not signed
  out**.
- **Lists of DNs** (from 0.5.1): fields whose values hold commas, such as **Groups never touched**,
  are text areas with one value per line instead of a comma-separated line.
- **Dashboard** (from 0.5.0): the message of the day is plain text with its line breaks kept, and
  refused sign-in attempts since the previous sign-in are a warning with its count in words.
- **The DSML connector's form** (from 0.6.0; see [Air-gapped synchronisation](air-gap.md)) is
  built from the same labelled fields, hints and drop-downs as the other connectors' forms; its
  SFTP fields appear only once the location starts with `sftp://`, and *Browse the files* is the
  same dialog as for CSV files. No accessibility check opens it (none of the test fixtures has a
  `dsml` connector), so it has not been scanned.

## The governance pages

From 0.7.0, with the Governance pack, the console has two more groups of pages: the
administrators' (`/governance/...`: settings, catalog, access search, reports, risk, access
reviews, requests, workflows, roles, policies, violations, lifecycle, fulfilment,
assignments, workgroups, scopes, the parallel run, connected products) and everyone's own
(`/my/...`: my access, my reviews and a review, requesting access, my requests and a request,
my approvals, while I am away, my team, my policy violations, my tasks, my password). They
are built from the same components as the rest of the console and fall under the same checks.

| Check | Status |
|---|---|
| Automated scan | Every one of these routes, in the light and the dark theme (`console/web/e2e/a11y.spec.ts`), with axe as for the rest of the console; the route-list test fails for a new route no check visits. 0.7.1 adds the settings page with a help tip open and with **Check and preview** run; 0.8.0 adds a person's page (`/governance/assignments/<id>`). Pages that need a record (a person, a role, an access review, a review task, a request) are scanned with an id that does not exist, so they are checked as they say so, not filled in. Four of their dialogs are scanned: **Add a system** (also with an engine chosen, from 0.7.1), a new workgroup, a new governance scope, connecting a product |
| Dialogs not scanned | Deciding a review item, delegating items, approving or rejecting a request, asking for access with a reason, creating a campaign, editing a policy or a role, an exception, an emergency termination, the Catalog's entitlement details, editing a system, a workflow's steps, relinking people, removing an engine anyway. They use the dialog component the other dialog checks cover, but their content is not checked by axe |
| Browser tests | From 0.8.0, `console/web/e2e/governance.spec.ts` drives the governance pages against two real engines, PostgreSQL and OpenLDAP, through their labels and roles: settings, giving and ending access, a request and its approval, terminate and reinstate, an access review, a role version, the section navigation as each of five accounts, and forms that refuse to send an empty field. They run no axe scan |
| As whom | A person's own pages are scanned as the administrator, who is also a person of the test fixture's identity view; not as a `participant` |
| Screen reader | **Not done.** The plan asks for a pass with NVDA and Firefox, and VoiceOver and Safari, of the reviewer's and the requester's pages first (my reviews and a review, delegating items, requesting access, my requests, my approvals), since they have the most users. The protocol is written in the self-audit's "The governance pages"; the pass needs a person with a screen reader and has not happened |

### What 0.8.0 changes

0.8.0 reworks the governance and self-service pages, and with them:

- **Labels.** Every form field has a visible label tied to it. A required field says
  **Required** beside its label and is marked `aria-required`; the hint and the error are the
  field's description, not its name. Buttons that act on one row say which in their accessible
  name ("Approve db-admins", "Details Payroll Admin"). Roles in the header are words
  ("Operator on prod"), not ids.
- **Errors and focus.** Forms are checked before anything is sent: each problem shows under its
  field, in words and with an icon, the field is marked `aria-invalid` (and gets a red border),
  and the focus moves to the first one. A button that cannot be used yet says beside it why
  ("Choose a system first."), never a disabled button alone. Dialogs name what they act on,
  have a **Close dialog** button as well as Escape, keep their buttons in view, and give the
  focus back to what opened them.
- **Colour is never the only signal.** One table of status words and colours serves every
  page: each state, severity and kind has a label that says it, and the colour repeats it
  (red only for failed, refused or serious; amber only for "worth a look"). A role version's
  changes are marked "Added" and struck through as well as coloured, the setup checklist says
  **Done**, **To do** or **Could not be checked** beside its icons, and a count that needs
  attention carries a mark with a name ("Needs attention", "High risk").
- **The combobox.** People and entitlements are picked from a field that searches as you type,
  built on the ARIA combobox pattern: `role="combobox"` with `aria-expanded`,
  `aria-controls` and `aria-activedescendant`, a named list box of options, the arrow keys to
  move, Enter to choose, Escape to close the list (and put the choice back), a named clear
  button, and "Searching…", "Nothing matches." and errors as status or alert messages.
- **Navigation.** The section navigation is a named `nav` landmark ("Governance", "My
  access") with the page shown marked `aria-current="page"`; on a narrow window it is a button
  that says the section and the page and opens the list (`aria-expanded`). Detail pages have a
  breadcrumb (a `nav` named **Breadcrumb**). Sortable columns say how they are sorted
  (`aria-sort`). Tables say when they scroll.

These are covered by the scan of every governance route in both themes; the dialogs listed as
not scanned above are not, and no screen reader has been used.

### What 0.8.1 and 0.9.0 change

**0.8.1** changes how pages wait, not how they are built: reads give up after 60 seconds with a
message that says what to do, the live status stream closes while its tab is hidden, and the
**Users** page is paged (**More**) and searched (a search field named **Find accounts**). A large
selection of approvals can be stopped part way and shows how far it got. The accessibility
suite at 0.8.1 is 0.8.0's.

**0.9.0** adds the [master user record](master-user-record.md)'s screens. At the tag `v0.9.0`
(commit `4a9a6ab`), and as the source repository's self-audit records under "The golden-record
pages":

- **Checked.** The **Identities** (`/engines/{id}/identities`) and **Source mismatches**
  (`/engines/{id}/mismatches`) pages are new routes, and the suite's last test fails for a route
  no check visits: both are scanned by axe in the light and the dark theme, and both are among
  the pages of the reflow check at 320 and 640 CSS pixels, now **twenty-one pages** (the self-audit
  said seventeen before). The **Functions** page is scanned with its list of built-in functions loaded. On the
  Correlation page, a record waiting as `reused` with its **Confirm key** button, and the
  **Confirm the identity key?** dialog (its name, focus and Escape, and the call it makes), are
  checked with the engine's answers stood in for. The **Decisions from a CSV** file picker takes
  the width it has, so that page no longer scrolls sideways at 320 CSS pixels.
- **Not shown to the checks.** The Identities page is scanned with its lookup form, not with an
  identity looked up. Of 0.9.0's additions to other pages: the Data quality page's **Duplicates**
  card (the test engines set no `duplicates`), the result of a **first-load dry run** (its card
  is scanned, before a run), the Correlation page's **Proposed decisions** (the test engines do
  not use four-eyes), the rows and outcome of a checked CSV (the empty form is scanned), the
  unjoin dialog's split and the **Resolvers** card. They use the same components, but no
  automated or manual check has confirmed them.
- The self-audit's and the draft VPAT's reflow and resize-text rows now say twenty-one pages.

### What 0.9.2 to 0.9.4 change

None of the three adds a route, and the self-audit and the draft report in the source are
unchanged. In the suite (`console/web/e2e/a11y.spec.ts`):

- **Checked.** 0.9.2: **Push** on a publication's row of an engine's page, its dialog
  (**Push &lt;publication&gt; to &lt;target&gt;?**, with its **Create missing parent containers** check
  box) scanned in both themes and the push's result read from the row's status region, and
  the **Push every publication?** dialog of **Push all**, scanned and cancelled. 0.9.3: the
  **Discard dead letters?** dialog of **Discard all** on the Dead letters page and the
  **Rebuild view &lt;view&gt;?** dialog on the Correlation page, each through the dialog checks
  (its name, focus moved in and kept in, **Escape**, focus given back). The per-row discard
  button is now found by its full name (**Discard uid=…**), since **Discard all** also begins
  with "Discard". 0.9.2's reworked **Precedence** section is part of a view's form, which the
  suite scans as before, in the state its test configuration gives it; its move and remove
  buttons are named after the source and the order they act on (**Move hr up in the priority
  of title**, for example).
- **Not shown to the checks.** 0.9.3's **Sign-in** and **Keytab** fields (the test
  configurations have no SQL Server connector), and 0.9.4's **More** under a check's failing
  entities on the Data quality page (the check the suite opens has one failing entity). They use the same components, but no automated or manual
  check has confirmed them.

### What 0.10.0 changes

0.10.0 adds no route, and the accessibility suite (`console/web/e2e/a11y.spec.ts`) and the
self-audit and draft report in the source are unchanged. The browser suite against PostgreSQL,
OpenLDAP, two engines and the console passed at the release, 72 tests, the accessibility
checks of every route among them.

- **The Users page** gains two columns, scanned with the page in both themes: **Self-service**,
  a check box named "&lt;user&gt; is the person's own directory login (self-service)", and
  **Person**, whose button shows "change" and is named "Change the person &lt;user&gt; belongs
  to". The browser suite found the button first named otherwise than what it shows ("Link
  &lt;user&gt; to a person"), which the release corrects, so that the visible label is part of
  the name (WCAG 2.5.3). The field it opens ("Directory login of the person &lt;user&gt; belongs
  to", with **Save** and **Cancel**) is not shown to the checks.
- **A page that fails** now shows why inside the layout, with the header, the navigation and the
  banners kept and the main landmark in place: a heading (**Not available to you**, **Not
  found** or **This page could not be shown**), the reason in an alert, and a link back to the
  start page or **Try again**. No check opens a failing page.
- **My password** shows a message, in an alert, when an administrator has not confirmed the
  account, in place of the two cards.
- The code editor loads only on the pages that use it: its keyboard behaviour (**Escape**, then
  **Tab**, to leave it) is unchanged where it appears.

### What 0.11.0 and 0.12.0 change

**Corrected.**

- **A busy button keeps the focus** (0.11.0). Up to 0.10.2 a button that waited for its answer
  (**Preview**, **Save**, **Start** and the others) was disabled, and the browser took the focus
  away from it, out of an open dialog too, so that a keyboard user was left nowhere. It now says
  that it is busy (`aria-busy`, `aria-disabled`), keeps the focus and ignores presses, **Enter**
  in its form included, until the answer comes.
- **Contrast of grey text** (0.12.0): the tabs that are not selected and the expression field in
  the Studio and the configuration builder, and a chosen item in the access request form, were too
  faint up to 0.11.0.
- **Dialogs**: from 0.11.0 **Escape** leaves the page and its dialog in step, so that a button
  pressed right after it opens its dialog. From 0.12.0 a cancelled dialog no longer hands its
  reason, choice or error to the next one opened, and a late answer to it no longer closes that
  one.
- **Messages** (0.12.0): a report or an export that the console refuses says why on the page that
  asked, instead of replacing the page with raw JSON (the export of the whole audit log, which
  opens in another tab, still shows it there); lists that are cut say so; and signing out with
  unsaved edits asks first ("Stay", "Sign out and discard").
- **Search fields follow the address** after Back and Forward (0.12.0), so that a field and the
  results beside it agree.

**New pages.** The suite's last test still fails for a route that no check visits, so each new
route has been scanned by axe in both themes: from 0.11.0 the explanation of an entity over an
interval, the join key profile and the comparison of join rules, the assessments (the list, the
setup and a run) and the parity comparisons; from 0.12.0 the page that shows sync and governance
side by side (`/evidence`). Scanned as well, with the engine's or the model provider's answers
stood in for: the registry's panel and approval dialog on **Identities**, the **Users** dialog
with a registry's operator, a person's relationships with the dialog that ends one, the
termination dialog with its preview, "why these values" on an entity, adopting an unmanaged entry,
the correlation queue with a rejected suggestion, and the [assistant](assistant.md): before asking,
with a proposal to review, a new attribute, a question back, a refusal and a saved version, its
governance and own-access panels, and its switch on **Users**. The assistant's review is also
checked at 320 and 640 CSS pixels, and for a visible focus on the controls that **Tab** reaches.

**Not shown to the checks.** The assessment pages are scanned as they are without a run: the
findings are driven by a browser test that runs no axe scan. No new page has been used with a screen reader, and the pages added since 0.9.0 are
not in the reflow check's list of twenty-one.

## Known limits

The criteria the self-audit and the draft report give as **partially supported** at 0.5.0:

| Criterion | What falls short |
|---|---|
| 1.3.1 Info and Relationships | The tab lists have `tab` roles and the selected state, but no tab panels tied to them; some explanations are only browser tooltips (`title`), shown on hover |
| 1.4.3 Contrast (Minimum), 1.4.11 Non-text Contrast | Not verified inside the Monaco editors and React Flow's controls, nor for text and lines drawn in SVG (chart labels and lines, the dependency graph), which axe does not measure; the unselected state of tabs and the time-window buttons |
| 1.4.10 Reflow | Data tables scroll inside their own frame, and the flow designer, the dependency graph, the charts and the YAML editor need two dimensions; whether the last three stay usable at 320 CSS pixels was not judged |
| 2.2.1 Timing Adjustable | A session ends after its idle timeout (30 minutes by default) without a warning and without a way to extend it from the page; from 0.5.1 a page that refreshes itself does not count as activity, so an unattended tab reaches the timeout sooner than in 0.5.0. Text not saved in the configuration editor is lost when the session ends (leaving the page on purpose asks first, from 0.5.1). After signing in again the user is back on the same page |
| 2.2.2 Pause, Stop, Hide | An engine's status and the metrics charts update once a second and cannot be paused; from 0.5.1 the **Engines** page refreshes every ten seconds instead |
| 2.4.5 Multiple Ways | No search across pages and no site map; an engine's sub-pages are reached from the engine's page |
| 4.1.3 Status Messages | Not every inline result was audited, and counts that change with the live status are not announced |

Also:

- **No assistive-technology testing**, one browser, and not every role at every scope (see
  [How it is checked](#how-it-is-checked)).
- **Governance** (from 0.7.0): no screen-reader pass of the reviewer's and the requester's
  pages, most governance dialogs not scanned, pages that need a record scanned empty, and a
  person's own pages not scanned as a participant (see [The governance pages](#the-governance-pages)).
- **Assessments** (from 0.11.0): the pages with findings are not scanned (see
  [What 0.11.0 and 0.12.0 change](#what-0110-and-0120-change)).
- **PDF exports**: characters outside Latin, Greek and Cyrillic (Chinese, Japanese, Korean, Arabic,
  Hebrew, the Indic scripts, Thai, emoji) are drawn and read as U+FFFD; there are no bookmarks; the
  table text is 7 points; and the files were not validated against PDF/UA-1. The CSV, Excel and
  JSON exports carry every character.
- **Data quality**: a check's name is a button that lists its failing entities below the table; it
  does not say whether the list is open.
- **The DSML connector's form** (from 0.6.0) has two fields with the same label, **Files read**:
  the pattern of the files read (a text field with the placeholder `*.xml`), and what is done
  with files once read (a drop-down with a hint). Their kinds tell them apart, but their names do
  not.
- **Target sizes**: native checkboxes are 13 pixels and the tabs of an expression editor about 16;
  WCAG 2.1 AA sets no minimum, but WCAG 2.2's 24-pixel rule (2.5.8) would not be met without
  spacing.
- **English only.**
