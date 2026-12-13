# Accessibility

The web client is built and checked against WCAG 2.1 levels A and AA. It does not yet claim
conformance: the accessibility conformance report is a draft self-assessment for ENS Solutions to
review before publication.

## How it is checked

Every build runs axe-core against the web client (the `accessibility` CI job: 23 pages and 3
dialogs, in the light and dark colour schemes, plus keyboard checks). A serious or critical
violation fails the build. From v0.0.11 the checks also cover the page of an open group and the
group access dialogs: a member's end date, adding people from a pasted list, asking for access, and
deciding several requests at once. From v0.0.12 they also cover the **New group** page of an
organizational unit's owner, with its errors shown, and the **Delete group** confirmation.

## What changed for accessibility

- Darker secondary text, and underlined links in text.
- Form-field borders at 3:1 contrast.
- A skip link, and a title for every page.
- From v0.0.14: the schema browser's list is marked busy (`aria-busy`) while it catches up with
  the filter typed; a page that fails to load or to show keeps the layout and says so, with a
  **Reload** button; in a dialog, the keyboard focus no longer jumps away while you type (before,
  keystrokes could land in another field).

## Conformance documents

Kept in the portal's source repository under `docs/accessibility/`:

| Document | Status |
|---|---|
| `wcag-2.1-aa-self-audit.md` | A self-audit against WCAG 2.1 AA |
| `vpat-2.5-draft.md` | A **draft** VPAT 2.5: a self-assessment for ENS Solutions to review before publication |

Ask ENS Solutions for the current copies when a procurement needs them.
