<!-- guide: id=pages-home audience=all title="Linkly AI Pages: the user's own homepage" -->
## The User's Own Homepage (Linkly AI Pages)

Every account with Linkly AI Pages has a homepage at `https://<address>.linklyai.page/`. The default one shows the profile, the pinned Page and every public Page and library. The user can replace it with a page of their own: one `index.html` you write, which reads their Pages from the data the site gives it. The default comes back whenever they want.

**The homepage is public:** anyone can open it and search engines may index it, and a save goes live for everyone within about a minute. Show the user what the page will look like and **ask before you save it**.

<!-- only: cli -->
Save it with the Linkly Pages CLI (`cli-pages`):

```bash
pages site update --home index.html
```

Images the file references by a relative path, in its folder or below, go with it, as for an HTML Page.
<!-- only: mcp -->
Call `pages` with `action: "save"`, `url` set to the homepage's address and `file_path` set to the HTML file, then upload it as the answer says; or send the text with `content` and `content_type: "html"`. curl sends the file alone: images it references need the Linkly Pages CLI (`pages site update --home index.html`) or full `https://` addresses.
<!-- only: end -->

- **One HTML file.** Styles and scripts go inside it; only images are uploaded with it. The limits are those of an HTML Page.
<!-- only: cli -->
- **Afterwards:** `pages site update --name … --bio …` changes the homepage's name and introduction, which the page reads from its data; `pages site update --home default` brings the default homepage back; `pages site get` shows the settings. The avatar, website, social links, pinned Page and the rest are changed at `https://linkly.ai/dashboard/pages/settings/general`.
<!-- only: mcp -->
- **Afterwards:** `update` with `title` or `description` changes the homepage's name and introduction, which the page reads from its data; `delete` brings the default homepage back; `get` shows the settings. The avatar, website, social links, pinned Page and the rest are changed at `https://linkly.ai/dashboard/pages/settings/general`.
<!-- only: end -->

**How the page is shown:** in a frame that fills the window, served from a host of its own. Three things are added first in its `<head>`:

- `<script type="application/json" id="linkly-data">`: the site and the first page of its list (`pages-home-data`), so the page can draw without a request.
- `<base target="_top">`, unless the page has a `<base>` of its own: a link the visitor clicks opens in the whole window. So a link that changes only the query (`?page=2`) leaves the page: make filters, paging and search buttons that fetch and redraw. Don't add a `<base>`.
- A script that keeps `#section` links inside the page.

Also:

- The public API answers on the same host, at the relative address `/_api/v1/` (the `api` field of `linkly-data`). Draw only the answer to the newest request: when a visitor changes the filter quickly, an older answer can arrive last.
- Link to a Page or a library with the `url` the data gives.
- A small Linkly AI button sits in the bottom-right corner of the window: keep that corner free.
- Search engines and AI read a text version of the homepage, made from the site's data and the page's own text, so the list of Pages doesn't have to be in the HTML.
- Opened from disk, the page has no data; the template (`pages-home-template`) says so. To see it with the user's Pages, save it and open the homepage.

<!-- guide: id=pages-home-data audience=all title="Homepage data: linkly-data and the public API" -->
## Homepage Data: linkly-data and the Public API

`linkly-data` is `{ "site": <site>, "items": { "items": [<item>, …], "pagination": <pagination> }, "api": "/_api/v1/" }`: the first 24 items, newest update first, as `/_api/v1/items` gives them. Read it with `JSON.parse(document.getElementById("linkly-data").textContent)`.

**The public API** (also at `https://<address>.linklyai.page/_api/v1/…`): GET, no sign-in, any origin, public content only. Answers are JSON that may be a minute old. 120 requests a minute per IP, then `429`. Errors are `{ "error": { "code", "message", "param" } }`, with `code` such as `not_found`, `invalid_param` or `rate_limited`. Version 1 only ever gains fields.

| Endpoint                | Parameters                                                                                                                                                                                     | Answer                                                                                                     |
| ----------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------- |
| `/_api/v1/site`         |                                                                                                                                                                                                | the site                                                                                                   |
| `/_api/v1/items`        | `type`: `all` (default), `html`, `markdown`, `pdf`, `image` or `library`; `sort`: `updated` (default), `published` or `views` (then without libraries); `page`: from 1; `per_page`: 1–100, default 24 | `{ items, pagination }`: Pages and libraries in one list, as the default homepage shows them              |
| `/_api/v1/pages`        | `type`: `html`, `markdown`, `pdf` or `image`; `prefix`: a folder, such as `docs`; `sort`, `page`, `per_page` as above                                                                           | `{ pages, folders, pagination }`; `folders` are the folders one level under `prefix`                      |
| `/_api/v1/pages/<path>` |                                                                                                                                                                                                | one Page; `404` when no public Page has that path                                                          |
| `/_api/v1/libraries`    | `page`, `per_page`                                                                                                                                                                             | `{ libraries, pagination }`; empty when the user hides their libraries                                     |
| `/_api/v1/search`       | `q`: 1–100 characters; `type`: `html`, `markdown`, `pdf` or `image` (not `all` or `library`)                                                                                                    | `{ pages, total }`: at most the 50 best, without paging. Every word must be in the title, description or excerpt |

**Objects.** Links are full `https://` addresses and times are ISO 8601. A field marked "or null" may be `null`.

| Object     | Fields                                                                                                                                                                                                                                                                                       |
| ---------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| site       | `address`, `url` (the homepage), `name`, `bio`, `avatar_url` (or null), `website` (or null), `social` (links by platform, such as `x` or `github`; `email` holds an email address, not a link), `joined_at`, `page_count`, `library_count`, `views`, `pinned` (a Page, or null), `feeds` (`{ "rss", "llms" }` links, or null when they are off), `card_url` (or null) |
| Page       | `path`, `url`, `title`, `description`, `excerpt` (the start of its text), `type` (`html`, `markdown`, `pdf` or `image`), `lang` (or null), `published_at`, `updated_at`, `views`, `thumb_url` (or null), `card_url` (or null), `markdown_url`, `file_url` (or null)                         |
| library    | `title`, `url`, `preview_only`, `documents`, `updated_at`                                                                                                                                                                                                                                    |
| item       | `kind` (`page` or `library`) and the fields of that object: a library item has no `path`, `type`, `description` or `thumb_url`                                                                                                                                                               |
| folder     | `path`, `url`, `count` (the public Pages under it, at any depth)                                                                                                                                                                                                                             |
| pagination | `page`, `per_page`, `total`, `next` (the next page's number, or null on the last)                                                                                                                                                                                                            |

<!-- guide: id=pages-home-template audience=all title="Homepage starter template" -->
## Homepage Starter Template

A complete homepage to start from: the profile, the pinned Page, a card for every public Page and library, a type filter, paging and search. It draws from `linkly-data` first and calls `/_api/v1/items` and `/_api/v1/search` afterwards; every link is the item's `url`, and all text goes in with `textContent`. Change the styles and words as the user wants, save it as `index.html`, and save that as the homepage (`pages-home`).

```html
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Homepage</title>
<style>
:root{--bg:#fff;--fg:#18181b;--muted:#71717a;--line:#e4e4e7;--card:#fafafa;--accent:#2563eb}
@media (prefers-color-scheme:dark){:root{--bg:#09090b;--fg:#f4f4f5;--muted:#a1a1aa;--line:#27272a;--card:#18181b;--accent:#60a5fa}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif}
main{max-width:1080px;margin:0 auto;padding:40px 20px 96px}
a{color:inherit}
button,input{font:inherit;color:inherit}
.profile{display:flex;gap:20px;align-items:center}
.avatar{width:84px;height:84px;border-radius:50%;object-fit:cover;flex:none}
h1{margin:0;font-size:28px;line-height:1.2}
h2{margin:36px 0 12px;font-size:13px;letter-spacing:.06em;text-transform:uppercase;color:var(--muted)}
.bio{margin:6px 0 0;color:var(--muted);white-space:pre-line}
.row{display:flex;flex-wrap:wrap;gap:6px 16px;margin-top:10px;font-size:14px;color:var(--muted)}
.row a{color:var(--accent);text-decoration:none}
.bar{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:36px 0 16px}
.bar button,.pager button,.search input{border:1px solid var(--line);background:var(--bg);border-radius:999px;padding:5px 14px}
.bar button,.pager button{cursor:pointer}
.bar button[aria-pressed=true]{background:var(--fg);color:var(--bg);border-color:var(--fg)}
.search{margin-left:auto;display:flex;gap:6px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:16px}
.card{display:flex;flex-direction:column;border:1px solid var(--line);border-radius:14px;overflow:hidden;background:var(--card);text-decoration:none}
.card:hover{border-color:var(--muted)}
.thumb{display:block;width:100%;aspect-ratio:16/10;object-fit:cover;background:var(--line)}
.text{padding:12px 14px 14px}
.kind{font-size:12px;color:var(--muted)}
.card h3{margin:2px 0 4px;font-size:16px;line-height:1.35}
.card p{margin:0 0 6px;font-size:14px;color:var(--muted)}
.pinned{flex-direction:row}
.pinned .thumb{width:42%;align-self:flex-start}
.thumb.top{object-position:top}
.pager{display:flex;justify-content:center;align-items:center;gap:12px;margin-top:24px;color:var(--muted)}
.pager button:disabled{opacity:.4;cursor:default}
.note{padding:48px 0;text-align:center;color:var(--muted)}
@media (max-width:640px){.profile,.pinned{flex-direction:column;align-items:stretch}.pinned .thumb{width:100%}.search{margin-left:0;width:100%}.search input{flex:1}}
</style>
</head>
<body>
<main>
  <header class="profile" id="profile"></header>
  <section id="pinned" hidden><h2>Pinned</h2></section>
  <div class="bar">
    <div id="types" role="group" aria-label="Show"></div>
    <form class="search" id="search" role="search">
      <input type="search" id="q" maxlength="100" placeholder="Search Pages" aria-label="Search Pages">
      <button type="submit">Search</button>
    </form>
  </div>
  <p class="note" id="note" hidden></p>
  <div class="grid" id="grid"></div>
  <nav class="pager" id="pager" aria-label="Pages of the list"></nav>
</main>
<script>
(function () {
  "use strict";
  var TYPES = [["all", "All"], ["html", "Web pages"], ["markdown", "Articles"], ["pdf", "PDFs"], ["image", "Images"], ["library", "Libraries"]];
  var KIND = { html: "Web page", markdown: "Article", pdf: "PDF", image: "Image" };
  var PER_PAGE = 24;
  var api = "/_api/v1/";
  var site = null;
  var state = { type: "all", page: 1, query: "" };

  function byId(id) { return document.getElementById(id); }

  // Text goes in with textContent: titles and descriptions never become markup.
  function el(tag, attrs, text) {
    var node = document.createElement(tag);
    for (var name in attrs || {}) node.setAttribute(name, attrs[name]);
    if (text != null) node.textContent = String(text);
    return node;
  }

  function https(link) { return typeof link === "string" && /^https:\/\//i.test(link) ? link : null; }

  function day(iso) { var date = new Date(iso); return isNaN(date) ? "" : date.toLocaleDateString(); }

  function count(n, one, many) { return n + " " + (n === 1 ? one : many); }

  function get(path) {
    return fetch(api + path).then(function (response) {
      return response.json().then(function (body) {
        if (!response.ok) throw new Error(body.error ? body.error.message : "HTTP " + response.status);
        return body;
      });
    });
  }

  function note(text) { byId("note").textContent = text; byId("note").hidden = !text; }

  function drawProfile() {
    var box = byId("profile");
    var avatar = https(site.avatar_url);
    if (avatar) box.appendChild(el("img", { class: "avatar", src: avatar, alt: "" }));
    var text = el("div");
    text.appendChild(el("h1", null, site.name));
    if (site.bio) text.appendChild(el("p", { class: "bio" }, site.bio));
    var links = el("div", { class: "row" });
    var website = https(site.website);
    if (website) links.appendChild(el("a", { href: website, rel: "me" }, website.replace(/^https:\/\/(www\.)?/i, "").replace(/\/$/, "")));
    Object.keys(site.social || {}).forEach(function (platform) {
      var value = site.social[platform];
      var href = platform === "email" ? "mailto:" + value : https(value);
      if (href) links.appendChild(el("a", { href: href, rel: "me" }, platform));
    });
    if (site.feeds && https(site.feeds.rss)) links.appendChild(el("a", { href: site.feeds.rss }, "RSS"));
    text.appendChild(links);
    var counts = [count(site.page_count, "Page", "Pages")];
    if (site.library_count) counts.push(count(site.library_count, "library", "libraries"));
    counts.push(count(site.views, "view", "views"), "Joined " + day(site.joined_at));
    text.appendChild(el("div", { class: "row" }, counts.join(" · ")));
    box.appendChild(text);
    document.title = site.name;
  }

  function card(item, pinned) {
    var link = el("a", { class: pinned ? "card pinned" : "card", href: item.url });
    var thumb = item.kind === "page" ? https(item.thumb_url) : null;
    if (thumb) link.appendChild(el("img", { class: item.type === "image" ? "thumb" : "thumb top", src: thumb, alt: "", loading: "lazy" }));
    var text = el("div", { class: "text" });
    text.appendChild(el("div", { class: "kind" }, item.kind === "page" ? KIND[item.type] : "Library · " + count(item.documents, "document", "documents")));
    text.appendChild(el("h3", null, item.title));
    var about = item.kind === "page" ? item.description || item.excerpt : "";
    if (about) text.appendChild(el("p", null, about));
    text.appendChild(el("div", { class: "kind" }, "Updated " + day(item.updated_at)));
    link.appendChild(text);
    return link;
  }

  function drawTypes() {
    var box = byId("types");
    box.textContent = "";
    TYPES.forEach(function (type) {
      if (type[0] === "library" && !site.library_count) return;
      var button = el("button", { type: "button", "aria-pressed": String(!state.query && state.type === type[0]) }, type[1]);
      button.addEventListener("click", function () {
        state = { type: type[0], page: 1, query: "" };
        byId("q").value = "";
        load();
      });
      box.appendChild(button);
    });
  }

  function draw(list) {
    var grid = byId("grid");
    grid.textContent = "";
    list.items.forEach(function (item) { grid.appendChild(card(item, false)); });
    note(list.items.length ? "" : state.query ? "No Pages match “" + state.query + "”." : "Nothing here yet.");
    drawTypes();
    var pager = byId("pager");
    pager.textContent = "";
    if (state.query) {
      if (list.total > list.items.length) pager.appendChild(el("span", null, "The first " + list.items.length + " of " + list.total));
      return;
    }
    var p = list.pagination;
    if (p.page === 1 && p.next === null) return;
    var previous = el("button", { type: "button" }, "Previous");
    previous.disabled = p.page === 1;
    previous.addEventListener("click", function () { go(p.page - 1); });
    var next = el("button", { type: "button" }, "Next");
    next.disabled = p.next === null;
    next.addEventListener("click", function () { go(p.next); });
    pager.appendChild(previous);
    pager.appendChild(el("span", null, p.page + " / " + Math.max(1, Math.ceil(p.total / p.per_page))));
    pager.appendChild(next);
  }

  // Only the answer to the newest request is drawn: after a quick change of filter, an older one may land last.
  var latest = 0;
  function load() {
    var mine = ++latest;
    var request = state.query
      ? get("search?q=" + encodeURIComponent(state.query)).then(function (found) {
          return { items: found.pages.map(function (page) { return Object.assign({ kind: "page" }, page); }), total: found.total };
        })
      : get("items?type=" + state.type + "&page=" + state.page + "&per_page=" + PER_PAGE);
    return request.then(
      function (list) { if (mine === latest) draw(list); },
      function (error) { if (mine === latest) note("Could not load the list: " + error.message); }
    );
  }

  function go(page) {
    state.page = page;
    load().then(function () { byId("types").scrollIntoView(); });
  }

  byId("search").addEventListener("submit", function (event) {
    event.preventDefault();
    state.query = Array.from(byId("q").value.trim()).slice(0, 100).join("");
    state.page = 1;
    load();
  });

  function start(siteObject, firstItems) {
    site = siteObject;
    drawProfile();
    if (site.pinned) {
      byId("pinned").appendChild(card(Object.assign({ kind: "page" }, site.pinned), true));
      byId("pinned").hidden = false;
    }
    draw(firstItems);
  }

  var data = null;
  try { data = JSON.parse(byId("linkly-data").textContent); } catch (error) { data = null; }
  if (data) {
    api = data.api || api;
    start(data.site, data.items);
  } else {
    // Opened from disk: the data comes only once the page is the homepage.
    Promise.all([get("site"), get("items?per_page=" + PER_PAGE)]).then(function (answers) {
      start(answers[0], answers[1]);
    }, function () {
      note("Save this file as your homepage to see your Pages here.");
    });
  }
})();
</script>
</body>
</html>
```
