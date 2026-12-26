# Using these docs with AI assistants

Every time this site is published, it also publishes a plain-Markdown copy of itself for AI
assistants such as Claude, ChatGPT, Microsoft Copilot or Gemini. Give an assistant one of these
files and it can answer questions from the documentation itself, rather than from whatever it
remembers about these products. The copy is rebuilt from the same pages every time the site is,
so the two never drift apart.

!!! warning "Check your organization's rules first"
    The documentation is public, but your questions may not be. Use only the AI services your
    organization allows. Never paste passwords, keys, license files, certificates, internal host
    names or directory data into an assistant.

## What is published

| File | What it holds | Roughly |
|---|---|---|
| [`llms.txt`](https://winllc.github.io/ens-apps-documentation/llms.txt) | An index: every page of the site, grouped by application, each with a link to its Markdown copy | 3,000 tokens |
| [`llms-full-cert-alert.txt`](https://winllc.github.io/ens-apps-documentation/llms-full-cert-alert.txt) | Every CertAlert page in one file | 190,000 tokens |
| [`llms-full-directory-services-portal.txt`](https://winllc.github.io/ens-apps-documentation/llms-full-directory-services-portal.txt) | Every Directory Services Portal page | 175,000 tokens |
| [`llms-full-readyroom.txt`](https://winllc.github.io/ens-apps-documentation/llms-full-readyroom.txt) | Every ReadyRoom page | 230,000 tokens |
| [`llms-full-rsa-operations-portal.txt`](https://winllc.github.io/ens-apps-documentation/llms-full-rsa-operations-portal.txt) | Every RSA Operations Portal page | 180,000 tokens |
| [`llms-full-syncd.txt`](https://winllc.github.io/ens-apps-documentation/llms-full-syncd.txt) | Every syncd page | 1,050,000 tokens |
| [`llms-full.txt`](https://winllc.github.io/ens-apps-documentation/llms-full.txt) | The whole site in one file | 1,850,000 tokens |
| Any page's `index.md` | One page. Take the page's address and add `index.md`: `…/cert-alert/install/` becomes `…/cert-alert/install/index.md` | Varies |

A token is about four characters of text. Most assistants accept between 100,000 and 1,000,000
tokens at once. That is why `llms-full.txt` is too large for nearly all of them, and why one
application's file, or a few pages, is usually the right amount. syncd's file is itself over that
limit: give an assistant the syncd pages that your question needs, or add the file as a knowledge
source that the assistant searches.

## Ways to use it

### Ask an assistant that can read web pages

Give the assistant the index and your question, and let it fetch the pages it needs. For
example:

```text
Read https://winllc.github.io/ens-apps-documentation/llms.txt, then read the pages
you need from it, and answer from those pages only, with a link to each page you used:
How do I set CertAlert up to use PostgreSQL in a high-availability pair?
```

This suits assistants that can browse, such as Claude, ChatGPT and Copilot, and coding
assistants such as Claude Code, Cursor or GitHub Copilot.

### Give an assistant one application's documentation

To ask many questions about one application, download its `llms-full-…` file from the table
above. Then add it to the assistant as a file or as a knowledge source, for example in:

- a Claude project;
- a ChatGPT project or custom GPT;
- a Copilot notebook;
- Google NotebookLM.

For syncd, use a tool that searches the file instead of reading it whole.

Download it again after a new release, because the file you added does not update itself.

### Give an assistant one page

For a single question about one page, give the assistant that page's Markdown copy, either by
address or as a downloaded file. A page's `index.md` is smaller and easier for an assistant to
read than the page in the browser.

### Add the docs to a coding assistant

- **Cursor:** add `https://winllc.github.io/ens-apps-documentation/llms.txt` as a docs source
  (type `@Docs` in the chat, then **Add new doc**), and refer to it with `@Docs` from then on.
- **Claude Code, and other assistants that read a project instructions file such as
  `CLAUDE.md` or `AGENTS.md`:** add a line saying that the ENS documentation index is at that
  address. The assistant can then fetch the pages it needs while it works on deployment files,
  Helm values or API clients.

## Getting good answers

- **Name the application and the version you run**, for example "syncd 0.11.0". Several pages
  describe behaviour that changed between versions ("From 0.0.4 …").
- **Ask for the page links behind each answer,** and check the page before you change a
  production system. An assistant can misread a page or mix two applications up.
- **If an answer is wrong because a page is unclear,** raise an issue in the documentation
  repository (the GitHub link at the top of every page), so the page is fixed for everyone.
