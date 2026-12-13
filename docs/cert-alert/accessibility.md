# Accessibility

CertAlert **targets** WCAG 2.1 level AA (Section 508). It does not yet claim conformance: the
accessibility conformance report is a draft, and screen-reader testing is the main step still to do.

## How it is checked

Every page is scanned with axe-core on every build (the `a11y` CI job), and the build fails on a
serious or critical violation.

From 0.0.7 the scan also covers the **Post-quantum** page with its folded filters, sources and
policy form opened, a server page carrying a post-quantum TLS result, and the **Email templates**
page with a message previewed: the editor, the preview and its plain text, and the rendered email
on a page of its own, because the preview's frame is sandboxed with scripts off and axe cannot run
inside it.

From 0.0.8 the scan fails on any uncaught error in a page's scripts, and submits the
Notifications page's **Add a base DN** form. From 0.0.9 it also drives the keyboard pickers, the
copy buttons and a refused change in Chromium, checks that a directory value written as markup
stays text, and runs a second time with CertAlert under a context path (`/ca`), failing on any
request outside it. At 0.0.9's final commit it ran 82 page checks, at the root and under `/ca`,
with no WCAG violation.

## What the pages offer

- A **Skip to main content** link first in the tab order, landmarks (banner, navigation, main, the
  classification regions) and one level-one heading per page.
- Text, badges, field edges and focus rings at WCAG contrast; links in text are underlined.
- Every control named and operable from the keyboard. The search tables' rows open with a button
  that says whether the row is open.
- From 0.0.7 everything folded away (the **Filters** panel, the **Columns** menu, the
  **Administration** and account menus, the export menus, the **New ...** forms, and a
  certificate's serial and fingerprint) opens from a button that says whether it is open
  (`aria-expanded`). A filter chip is a button named *Remove filter: ...*; when it goes, focus
  moves to the next chip, or back to **Filters**. The column chooser is a fieldset of labelled
  check boxes.
- Every entry on the bar comes from one fragment, and the page you are on is marked
  (`aria-current="page"`).
- Status is a word, never a colour alone: from 0.0.7 a tinted badge where it needs attention, and
  a plain word with a decorative dot where it does not.
- Result counts, job status and form messages announced as status messages; from 0.0.7 the email
  template editor's results (saved, reset, sent) and a preview's notes too. A template the email
  sandbox refuses lists every reason, with its line, in an alert that takes focus.
- A warning two minutes before the idle timeout ends the session, with **Stay signed in**. From
  0.0.8 it counts activity in every tab, restarts its countdown only when the server answers, and
  says the session has ended as soon as the server has ended it.
- From 0.0.9 the project page's **Find a person** and **Find a server** boxes and a server's
  contact picker are ARIA comboboxes: Tab or the down arrow reaches the suggestions, which stay
  open when the box loses focus; the arrows move through them and Escape closes them.
- From 0.0.9 an audit log row opens from the keyboard, with a button in its time cell.
- From 0.0.9 a **Copy** button says *Copied* only when it copied; otherwise it leaves the field
  selected and says *Select and press Ctrl+C*.
- From 0.0.9 a change that is refused while you are signed in says it was not allowed, instead of
  sending you to the sign-in page, and forms disable their button while they send, so a double
  click sends once.
- From 0.0.8 the Notifications page opens with an alert (`role="alert"`) when nothing is being
  sent to anybody, its text darkened to meet contrast.
- The [classification banner](configuration.md#classification-banner-cert-alertbanner), where used,
  is real text that assistive technology reads.

## The round-up email

The round-up is sent as HTML and plain text, with layout tables marked as presentation and data
tables with header cells. From 0.0.7 its `<html>` says its language (`lang="en"`), and its grey for
dates, serial numbers and the footer is `#68727d` (4.9:1 on white) instead of `#7b8794` (3.7:1),
found by the scan of a previewed message. Administrators can now edit the templates (see
[Admin guide → Email templates](admin-guide.md#email-templates)): what they write is theirs to keep
accessible, the preview is where to check it, and the packaged templates are the model.

Screen-reader testing still to do includes, from 0.0.7, the Email templates editor (two long
monospace text areas, and the rendered preview in a frame).

## Conformance documents

Kept in the CertAlert source repository under `docs/accessibility/`:

| Document | Status |
|---|---|
| `wcag-2.1-aa-self-audit.md` | A self-audit against WCAG 2.1 AA: what was checked, what was fixed, what still falls short |
| `vpat-2.5-rev508-draft.md` | A **draft** Accessibility Conformance Report in the ITI VPAT 2.5 Rev 508 format, for ENS Solutions to review before it is published |

Ask ENS Solutions for the current copies when a procurement needs them.

## Upgrading

The page title is now each page's `h1` and card titles are `h2` (the look is unchanged). Custom CSS
that targeted `h2.page-title` or `h3.card-title` needs the new element.
