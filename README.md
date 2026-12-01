# River 川

Short texts that move like a quiet river: fragments of a daily practice, read slowly, one after another.

Short texts by Yoso, Miyazaki. The site is a single `index.html`, published with GitHub Pages.

## RSS feed

The feed is `feed.xml` (<https://river.yoso.one/feed.xml>), one item per text. After adding or editing texts in the `TEXTS` list in `index.html`, run this in the river folder, then commit `feed.xml` and the pages with the change:

```
python3 build_feed.py
```

Each text keeps the date it first appeared in the feed, so readers only see new texts. Each item links to the text's own page (`/t/18/`), and the script then runs `build_pages.py` (see below).

© Yoso

## Search engines (one page per text)

River reads as one page, with each text at an address like `river.yoso.one/#t18`. Search engines ignore everything after `#`, so `build_pages.py` also gives every text, in every language, a real address that search engines can find and that is better for sharing:

- `/t/18/` English, `/ja/t/18/` Japanese, `/fr/t/18/` French
- `/about/`, `/ja/about/`, `/fr/about/`, and the homes `/ja/` and `/fr/`

Each is a copy of `index.html` that opens straight at that text, with the text written into the page, its own title and description, a link preview for social media (the About photograph) and the links between the three languages. It also writes `sitemap.xml` (named in `robots.txt`) and a plain list of the texts into `index.html`, between the `<!-- seo -->` and `<!-- prerender -->` marks.

`build_feed.py` runs it for you. After any other change to `index.html` (wording, About, styles), run:

```
python3 build_pages.py
```

A missing address (a deleted text, a mistyped link) shows `404.html`, also made by the script, which sends the reader to the River home in the same language (`/ja/…` to `/ja/`).

The folders `t/`, `ja/`, `fr/` and `about/` are made by the script: never edit them by hand, and never write inside the marks in `index.html`. `check.py` leaves those folders alone (`IGNORE`), because their links are read from the site's root.

To tell Google about the site once: in Google Search Console, add `river.yoso.one` and submit `https://river.yoso.one/sitemap.xml`. Bing Webmaster Tools can import it from Google.

## Seasonal texts

Yoso marks a seasonal text by writing `#seasonal` in it in Scrivener. On uses the tag to bring the text back in later years. The tag never appears on River: `book_drafts.py` removes it from the drafts, and `build_feed.py` stops with an error if it is ever found in `TEXTS`. Leave it out when copying a text into `TEXTS`.

## Book editions (PDF and EPUB)

When there has been enough change for a new edition, run this in the river folder:

```
python3 book.py
```

It reads the texts from `TEXTS` in `index.html` (English only for now), the About text and the beta number in `VERSION`, and makes two files in `editions/`, named with the beta number and today's date:

- `river-beta-0.4-2026-10-21.pdf`: an A5 book (cover, colophon, About, contents, one text per page)
- `river-beta-0.4-2026-10-21.epub`: the same book for phones and e-readers

Use `--date 2026-11-03` to put a different date on it. The book is set in Shippori Mincho, the site's own typeface, kept small in `book/fonts` (see `book/make_fonts.py`). It needs WeasyPrint and Pillow: `pip3 install weasyprint pillow`.

`editions/` is not committed. Keep the copies you want on the backup drive.

The book opens with 'A quiet river' as its dedication to Yuko (`DEDICATION_TEXT` at the top of `book.py`).

### Download page and donations

The home page's book promo leads to a download page (`#book`) with three steps: an optional donation (amount box, paid through Stripe), an optional tick-box for the River newsletter, then the PDF and EPUB. Donations run through a small Cloudflare Worker; `donate/README.md` explains the setup and how to switch them on.

### Putting an edition on the home page

The home page offers one edition for free download, under the list of texts. To replace it with a new one, publish a site update first so the beta number moves, then build with `--publish`:

```
python3 release.py --no-commit "New book edition"
python3 book.py --publish
```

`--publish` copies the PDF and EPUB into `books/` (removing the previous edition there) and writes `assets/book.js`, which the home page reads for the links, sizes, beta number and date. Then commit and push as usual. The download wording is in `BOOK_UI` in `index.html`; the Japanese and French are drafts.

## Publishing an update (beta number)

The footer of every page shows the site's beta number, for example 'Beta 0.4'. It goes up by one with each update. To publish, in this folder:

```
python3 release.py "What changed"
```

That moves the number up (kept in `VERSION`), writes it into every footer, runs the check below, and commits and pushes. If the check fails, nothing is changed and the number stays where it was. Edits made straight on GitHub's website do not move the number; the next `release.py` run catches up.

## Safety: check, publish, undo

**Before publishing**, run the check in this folder:

```
python3 check.py
```

It looks for broken HTML, links to missing files, script errors, a missing hub link or mailing-list form, and a broken `feed.xml` or `robots.txt`. GitHub runs the same check on every push ('Check and publish' under the Actions tab). Once Settings → Pages → Source is set to **GitHub Actions**, a version that fails the check is never published: the live site keeps its last good version, and GitHub emails you what went wrong.

**To undo the last change**, in this folder:

```
git revert HEAD
git push
```

**To go back to a known-good version** (kept as branches named `good-YYYY-MM-DD`):

```
git fetch origin
git checkout origin/good-2026-10-20 -- .
git commit -m "Back to the good version of 20 October 2026"
git push
```

A full copy of this site, with its history, is also backed up to the external drive (`BLACK_PUNK_/00 Yoso_one Websites Back up`).

## Mailing list

The sign-up form asks for an email address first; pressing **Continue** shows a list of Yoso's newsletters (One, Yosokuro, Shinsei, River, On), with this site's own one already ticked. Each ticked box reaches Buttondown as a tag (`one`, `yosokuro`, `shinsei`, `river`, `on`), so to write to one newsletter's readers, send to that tag. The step is run by `assets/list-choice.js`, which is the same file on every site; without it the boxes simply show under the email field and the form still works. To add or rename a newsletter, change the boxes in every form, `NEWSLETTERS` in `check.py`, and this list, on every site.
