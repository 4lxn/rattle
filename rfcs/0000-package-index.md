- Start date: 2026-12-20
- RFC PR: (fill in after opening)
- Tracking issue: [#405](https://github.com/openrattleorg/rattle/issues/405)

# Summary

Give Buzztail ([rfcs/0000-packages.md](0000-packages.md)) a place to find packages: an **index**, which is a Git repository with one append-only JSON Lines file per package, read over plain HTTPS. `buzztail publish` opens a pull request on it, and a bot that never runs code from the package merges it when a validator passes. A version never changes and can only be yanked. The project keeps a copy of each archive under its hash, so that an author deleting a release breaks no build. A static **website** built from the index has search, versions and a page per package.

The index is used when you write `buzztail.json`, never when you build. A build still reads only that file and checks the archive's SHA-256. A mark on the website is a statement by whoever runs the site, not a proof on your machine: only your own build proves anything.

# Motivation

[`rfcs/0000-packages.md`](0000-packages.md#finding-packages) leaves "find the URL yourself" as the first step and names an index as the fifth. Since then [`rattle/bazel/buzztail.bzl`](../rattle/bazel/buzztail.bzl) has learned to take a package from a `url` and its `sha256`, and [`stack/buzztail`](../stack/buzztail/README.md) (#513 and #520, by Zdgsd) has `buzztail pack`, `add URL` and `proof-status`. Its README says: "`buzztail add` takes a URL because there is no index yet (that is issue #405's job)."

Missing is the answer to "where is `http`, and which versions exist?" Issue #405 asks the maintainers three questions (where the index lives, which address the website has, whether to keep copies) and has no answer yet. "Unresolved questions" turns them into defaults. Zdgsd asked on #405 whether an entry carries one release or the version list. This RFC says the version list, each with its URL and hash.

# Guide-level explanation

## Terms

This RFC uses these words only for these things.

| Term | Meaning |
|---|---|
| **Index** | The Git repository, as clients read it |
| **Package file** | The file of the index for one package |
| **Record** | One line of a package file: `owners`, `version`, `yank` or `unyank` |
| **Owner** | A GitHub account, by numeric id, that may add records |
| **Archive** | The `.zip` of one version, as in the RFC for packages |
| **Copy** | The project's own copy of an archive, found by its SHA-256 |
| **Lock** | The `packages` part of a program's `buzztail.json`. The only thing a build reads |
| **Validator** | The program that decides whether a pull request on the index is valid |
| **Bot** | The scheduled workflow that runs the validator and merges |
| **Declared** | What a package's manifest and `specs/` say, read without a build |
| **Report** | The result of a build of a package on a machine of the project |
| **Checked** | The website level that shows a report |

## Which commands exist

`stack/buzztail/buzztail` is v0.1.0, in Python.

| Command | Today | With this RFC |
|---|---|---|
| `buzztail pack [FOLDER]` | Exists. Makes `NAME-VERSION.zip`, prints its sha256 | Unchanged |
| `buzztail add URL` | Exists. Downloads, checks the hash, writes `{version, url, sha256}` | Unchanged. An argument that does not start with `https://` or `file:///` is a name |
| `buzztail add NAME`, `update`, `audit` | New | Look up a name; take newer versions; compare the lock with the index |
| `buzztail publish URL`, `yank`, `unyank`, `owners` | New | Add one record by pull request |
| `buzztail proof-status` | Exists. Prints a "proved" mark from `rattle.toml` | Unchanged (see section 5) |

`buzztail review` (step 4 of the RFC for packages) exists nowhere yet.

## Using

`buzztail add http` picks the newest version of `http` that is not yanked and writes the line you would have typed:

```json
{
  "packages": {
    "http": {
      "version": "0.1.1",
      "url": "https://github.com/someone/http/releases/download/v0.1.1/http-0.1.1.zip",
      "sha256": "b2bc88467c1dc2631530efd32d636ecca9c60eb32e458be6627638e58e6e7d86"
    }
  }
}
```

From step 6, it also writes a `mirrors` list with the copy's URL. If `http` has `requires`, `add` also adds those packages, at the least version that meets every `requires`. `buzztail audit` lists yanked versions with their reason, and any version whose hash in the index differs from your lock. That must never happen.

## Publishing

Run `buzztail pack`, upload the archive as a release asset of your repository (not GitHub's generated archive for a tag, see [the RFC for packages](0000-packages.md#prior-art)), then:

```
buzztail publish https://github.com/someone/http/releases/download/v0.1.1/http-0.1.1.zip
```

It downloads the archive, builds the record from the archive's `buzztail.json`, forks the index, adds one line to `packages/ht/http.json` and opens a pull request. The bot validates and merges it, usually within ten minutes, or comments why not. The first version of a name makes you its owner.

`buzztail yank http 0.1.0 "unsound contract of Request::parse"` appends a yank record. Locks that name that version go on building, as with Go's [`retract`](https://go.dev/ref/mod#go-mod-file-retract) ("Builds that depend on retracted versions should continue to work"), but `add` and `update` skip it.

# Reference-level explanation

## 1. The index

### Layout and names

```
buzztail-index/
  config.json      {"schema": 1, "archives": "https://archives.openrattle.org/sha256/{prefix}/{sha256}.zip"}
  reserved.txt
  packages/ht/http.json
```

`{prefix}` is the first two hex digits. A client takes the index's URL from its settings.

**Names.** `buzztail.bzl` fails a name unless it "needs a name of lowercase letters and digits that starts with a letter", and fails one that "has the name of a crate in Rattle's library". `stack/buzztail` has the same rule (`^[a-z][a-z0-9]*$`). The index adds a length of 3 to 32, in the index only: `buzztail.bzl` stays as it is. `reserved.txt` holds `rattle`, `buzztail` and `antt`.

**Paths.** A package's file is `packages/` + the first two letters + `/` + the name + `.json`. GitHub [recommends at most 3,000 entries in a directory](https://docs.github.com/en/repositories/creating-and-managing-repositories/repository-limits). Two letters keep that for about 2.8 million packages (26 x 36 folders x 3,000).

### Package file

JSON Lines: one object per line, UTF-8, `\n`, no blank line. The file after a change must begin with the exact bytes of the file before. crates.io differs: "The JSON objects should not be modified after they are added except for the `yanked` field" ([docs](https://doc.rust-lang.org/cargo/reference/registry-index.html)). Here a yank is a new line, so nothing is edited.

| `t` | Other keys, in this order | Meaning |
|---|---|---|
| `owners` | `github`: list of `{"id": number, "login": text}` | Who may add records from now on; the latest counts. First line of every file. `login` is display only |
| `version` | `vers`, `url`, `sha256`, `size`, `crates`, `requires`, `rattle`, `description`, `license`, `repository` | One published version |
| `yank` | `vers`, `reason` | Do not choose this version |
| `unyank` | `vers` | Undo the latest `yank` of it |

For `version`:

- `vers` is three numbers without leading zeros, as `_check_version` requires ("needs a version of three numbers, like \"0.1.0\"").
- `url` starts with `https://` (the extension also takes `file:///`; the index does not). `sha256` is 64 lowercase hex digits.
- `size` is the archive's bytes, at most 32 MiB: `_MOST_BYTES = 32 << 20` in `buzztail.bzl` ("The largest archive, in bytes. A package is source code."), and `MOST_BYTES` in `stack/buzztail`.
- `crates` is the sorted crate names of the manifest. `requires` is the manifest's `requires`. `buzztail.bzl` refuses that key today (`_LATER = ["requires"]`), so it is `{}` until step 3 of the RFC for packages. `rattle` is the manifest's commit hint, left out if absent.
- `description` (at most 280 characters, optional), `license` (an [SPDX](https://spdx.org/licenses/) expression, required) and `repository` (an `https://` URL, optional) are **written by the author into the record**, since the extension rejects unknown manifest keys and a new key would change a trusted file for no gain. `publish` takes them from flags or `rattle.toml`. The validator checks their form, not their truth.

The rest comes from the archive's manifest. The validator builds the record from it and requires the line to be byte for byte the same: compact JSON, keys in the table's order (`json.dumps(record, separators=(",", ":"), ensure_ascii=False)`). So the index holds no claim about name, version, crates or requirements that the archive does not make.

A record is at most 4 KiB, a file at most 1 MiB. Readers ignore unknown keys and record types, so `schema` 1 can grow; the validator refuses them. The latest `yank` or `unyank` of a version decides whether it is yanked.

### Example

`packages/ht/http.json`. The hashes are those of the strings "http-0.1.0 example archive" and "http-0.1.1 example archive". User id 1000001 is invented. `requires` is shown as it will look after step 3 of the RFC for packages.

```
{"t":"owners","github":[{"id":1000001,"login":"someone"}]}
{"t":"version","vers":"0.1.0","url":"https://github.com/someone/http/releases/download/v0.1.0/http-0.1.0.zip","sha256":"53d60abdb42fd37a50a40c2d55ec8ca1a9e049bb4301035c13eafb6fa31753bb","size":48211,"crates":["http"],"requires":{"ascii":"0.2.0"},"description":"An HTTP/1.1 parser","license":"Apache-2.0"}
{"t":"version","vers":"0.1.1","url":"https://github.com/someone/http/releases/download/v0.1.1/http-0.1.1.zip","sha256":"b2bc88467c1dc2631530efd32d636ecca9c60eb32e458be6627638e58e6e7d86","size":48390,"crates":["http"],"requires":{"ascii":"0.2.0"},"description":"An HTTP/1.1 parser","license":"Apache-2.0"}
{"t":"yank","vers":"0.1.0","reason":"unsound contract of Request::parse, fixed in 0.1.1"}
```

`add http` drops 0.1.0, chooses 0.1.1, fetches `packages/as/ascii.json` for `requires`, and takes the least version that meets every requirement ([minimal version selection](0000-packages.md#versions)), with no archive and no solver.

### Reading it

A client asks only for the files it needs, sends `If-None-Match` with the ETag it kept, and gets `304` when nothing changed. This is crates.io's [sparse protocol](https://doc.rust-lang.org/cargo/reference/registry-index.html) ("Cargo caches the crate metadata files, and captures the ETag or Last-Modified HTTP header from the server for each entry"), adopted because with a Git index "clients must download the entire index" ([Rust blog](https://blog.rust-lang.org/2022/06/22/sparse-registry-testing/)). No client here clones. A record is about 300 bytes (the two version lines above are 304), so 500 versions are about 150 KB.

Two sources are tried in order, from the client's settings:

1. `https://packages.openrattle.org/index/`, on Cloudflare Pages, which ["always sends Etag headers for 200 OK responses"](https://developers.cloudflare.com/pages/configuration/serving-pages/) and answers `304` on a match.
2. `https://raw.githubusercontent.com/openrattleorg/buzztail-index/main/`, which needs no service of ours. On 2026-12-20 a raw file of this repository came back with `Cache-Control: max-age=300` and an `ETag`. I found no documented rate limit, so this is the fallback.

The history is never squashed, unlike crates.io's (["to minimize the history Cargo needs to download"](https://blog.rust-lang.org/2022/02/14/crates-io-snapshot-branches/)), which matters only to clients that clone. A history nobody rewrites is part of what the index promises.

### How it joins what exists

A program's `buzztail.json` entry takes one more key, `mirrors` (step 5), since `buzztail.bzl` refuses unknown keys. Its `rctx.download` then gets `[url] + mirrors`. Bazel's [`download`](https://bazel.build/rules/lib/builtins/repository_ctx#download) takes a "List of mirror URLs referencing the same file", and with a `sha256` "the repository cache will first be checked for a file with the given hash". A mirror is untrusted: the hash decides.

The extension never reads the index. A deleted or hijacked index can stop `add` and `update`. It can't change a build.

## 2. Publishing

### The bot

The bot follows [`automerge.yml`](../.github/workflows/automerge.yml) and not `pull_request_target`. GitHub's [docs](https://docs.github.com/en/actions/reference/security/securely-using-pull_request_target) say it provides "a default event policy that blocks the `pull_request_target` event in public repositories", and this repository's `test_automerge_gate.py` fails if any workflow names that event.

- It runs on `schedule` and `workflow_dispatch`. ["Scheduled workflows run on the latest commit on the default branch. The shortest interval you can run scheduled workflows is once every 5 minutes"](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule). The same page says runs "can be delayed during periods of high loads" and, in a public repository, are "automatically disabled when no repository activity has occurred in 60 days". So the merge comes usually within ten minutes, and a quiet index needs a keep-alive.
- A scheduled run is not triggered by a pull request, so the setting that holds a first-time contributor's workflow for approval ([settings page](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/enabling-features-for-your-repository/managing-github-actions-settings-for-a-repository), about "workflows on pull requests") should not apply. That is my reading; step 4 tries it.
- A merge by `GITHUB_TOKEN` starts no `push` workflow ("events triggered by the `GITHUB_TOKEN` will not create a new workflow run", except `workflow_dispatch` and `repository_dispatch`: [docs](https://docs.github.com/en/actions/concepts/security/github_token)). So the bot deploys the site itself.

One run at a time (`concurrency`, no cancelling):

1. For each open pull request, a few per run: read `head.sha`, the author's numeric `user.id` and the changed files from the REST API; `git fetch` the head and verify it is `head.sha`; read files with `git show SHA:PATH`. **Never check out the head.**
2. **Job `validate`** (`contents: read`, no secrets) runs the validator, from a pinned commit of this repository, on the index at `main`, the pull request's file as text, and the archive. It outputs a number, a SHA and a verdict, and comments the reasons on a refusal.
3. **Job `merge`** (the write token, the copy storage credentials and the deploy token are here only) runs default-branch code and takes a number and a SHA from job 1. It repeats V1 to V3 (text only), streams the archive to the copy storage under its hash while computing its SHA-256 (a mismatch refuses), then runs `gh pr merge N --merge --match-head-commit SHA`: "Commit SHA that the pull request head must match to allow merge" ([gh manual](https://cli.github.com/manual/gh_pr_merge)). The REST `sha` answers `409` "if sha was provided and pull request head did not match" ([REST docs](https://docs.github.com/en/rest/pulls/pulls#merge-a-pull-request)). A push after validation changes the SHA, and nothing merges.
4. One merge per run, validated against the `main` of that moment.

The bot never runs, builds, imports or installs anything from a package or pull request, other than V7's `bazel query`.

### What the validator does

| # | Rule |
|---|---|
| V1 | **The change.** Exactly one file under `packages/` changed, at the path its name gives, and nothing else (so no workflow, no `config.json`). The old bytes are a prefix of the new. The added lines are one of: `owners` + `version` (new name); one `version`; one `yank` or `unyank`; one `owners`. Each line is JSON without duplicate keys, with exactly the keys above |
| V2 | **The name**, if new. 3 to 32 characters; not in `reserved.txt`. Its *confusable key* (`0` read as `o`, `1` as `l`, `rn` as `m`) differs from every other name's. A name within edit distance one of another waits for a maintainer (`needs-human`). At most three new names per account in 24 hours. These rules are this RFC's own, not taken from a registry |
| V3 | **The owner.** The author's numeric `user.id` is in the latest `owners` record of the base file; for a new name, the first `owners` record names the author alone. Ids, not logins: after a rename "your old username becomes available for anyone else to claim" ([docs](https://docs.github.com/en/account-and-profile/concepts/username-changes)) |
| V4 | **The download.** `https` only; at most three redirects, each `https`; the host is no IP literal and resolves to no private, loopback or link-local address; the connection goes to the address that was checked; a time limit; at most 32 MiB; no credentials. SHA-256 and length equal the record |
| V5 | **The zip**, parsed in memory, never extracted by the validator. At most 10,000 entries and 256 MiB uncompressed. Every name starts with `NAME-VERS/`, has no `..`, no leading `/`, no backslash, no duplicate (also after case folding), no symbolic link. Local headers agree with the central directory. (`buzztail.bzl` notes that "both readers write outside of it for a name with `..`".) |
| V6 | **The manifest.** `NAME-VERS/buzztail.json`, parsed with depth and size limits and duplicate keys refused (a parser that keeps the last and one that keeps the first would see different files). The record equals the one made from it |
| V7 | **The package's own rules, by the real extension.** A program whose `buzztail.json` names the archive by a `file:///` URL and the hash, and `bazel query @NAME//...` at the pinned commit. This is what [`check.sh`](../rattle/tests/packages/check.sh) does ("It analyzes rules and runs none of them, so it needs no built compiler"). So a package is in the index if and only if the extension accepts it. Bazel unpacks the zip here, in the job without secrets, as every build does. I have not run this on a real archive |

**Owner changes.** An `owners` record must be added by a current owner. It may add accounts only if each added account approves the pull request. It may remove only the author. Removing anyone else, or leaving no owner, waits for a maintainer, who may also take back an abandoned or squatted name. Model: [RFC 3463](https://rust-lang.github.io/rfcs/3463-crates-io-policy-update.html) ("If the current owner agrees, they can add you as an owner").

The validator is `.github/scripts/buzztail_index.py` with its test and vectors beside it (see question 6 for why there). The index repository's workflow checks this repository out at a pinned commit, which a maintainer moves by pull request. The validator, `stack/buzztail` and the website builder pass the same vectors.

## 3. Archive copies

**Recommendation: yes, from the first merge.** The validator already downloads every archive. Without a copy, one deleted release breaks every build that locks it, and a hash can't bring a file back. crates.io [serves every crate file itself](https://github.com/rust-lang/crates.io/blob/main/docs/ARCHITECTURE.md): "Crate files are immutable once published".

**Where.** A Cloudflare R2 bucket, public through `archives.openrattle.org`, key `sha256/<two hex digits>/<sha256>.zip`. Nothing is overwritten, equal bytes are one object, and a client checks the bytes with the hash it has. Only job `merge` can write. A custom domain gets Cloudflare's cache: "By default, only certain file types are cached" ([R2 docs](https://developers.cloudflare.com/r2/buckets/public-buckets/)), and `ZIP` is in [the default list](https://developers.cloudflare.com/cache/concepts/default-cache-behavior/). I did not verify whether a public bucket sends an object's stored `Cache-Control`.

**Cost** ([R2 pricing](https://developers.cloudflare.com/r2/pricing/), updated 2026-12-15, read 2026-12-20): Standard storage is $0.015 per GB-month, and $0.0185 for new subscriptions from 2027-01-01 and existing ones from 2027-03-15. The free tier is 10 GB-month, 1 million Class A and 10 million Class B operations a month, and egress is free. Archives are source, usually under 1 MiB: 10,000 versions fit the free tier, and 1 TB would be about $18.50 a month. The risk is one provider; the lock keeps the author's URL too, and anyone can re-host the objects by hash.

**Alternatives.** Release assets of a separate repository ("no limit on the total size of a release, nor bandwidth usage": [docs](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases)), but the URL is not a function of the hash. Or the copy's URL as the lock's only `url`: no change to the extension, no second source.

**Takedown.** A copy needs the author's permission, so `license` is required and the terms of use say that publishing grants the right to keep a copy. A maintainer can remove an object for a legal reason or malware; the record stays, with a `yank` that says why.

## 4. The website

A static site built by one script from the index, in a Cloudflare Pages project of its own (`buzztail`) at `packages.openrattle.org`, like [`build_site.sh`](../.github/scripts/build_site.sh) builds `site/`. It is not part of `site/` (an owned path), so a publish never redeploys the main page.

Pages: `/` (search, newest), `/p/NAME/` (versions, yanks, owners, license, repository, dependents, readme, "what it declares"), `/search.json` (name, description and latest version of each package, searched in the browser) and `/index/…`.

[Pages' limits](https://developers.cloudflare.com/pages/platform/limits/): 20,000 files per site on Free, 100,000 on paid plans. At two files a package that is about 10,000 packages. Readmes are rendered with no raw HTML, under the main page's `script-src 'self'`. Whether a [direct upload](https://developers.cloudflare.com/pages/get-started/direct-upload/) counts against the 500 builds a month that the limits page gives for Git pushes, it does not say; `pages.yml` deploys by `wrangler pages deploy`.

### What the website shows, and what it means

| Level | What | Who is trusted |
|---|---|---|
| **Declared** | Per crate: `axioms`, `unproved`, `unproved_tests`, `deps`; the text of `specs/`. From the archive's manifest and files | The index, for what the archive contains. Nobody for what it means: a build takes these keys as inputs, and each crate has to list the axioms of its dependencies ([REFERENCE.md](../rattle/docs/REFERENCE.md)), but a weak contract is still weak |
| **Checked** | A report: the build of this version passed or failed at a Rattle commit; the axioms the verdict printed; the modules left unproved. Made after the merge; publishing never waits for it | The project's verifier machine and the trusted base |
| **Yours** | What your program's verdict says | Your build and the threat model's trusted base |

**A verdict shown on a website is not a proof on the reader's machine.** "Declared" says what the author wrote. "Checked" says that a machine of the project once said yes, to be believed as far as you believe the project and that machine. You hold neither. The page says so beside the mark, names who checked, at which commit and when, and gives the command for the same verdict on your own machine. Only a build you run, with your own AnTT, gives a verdict you can rely on, and the RFC for packages already makes every build do that.

"Checked" builds hostile source, which [the threat model](../rattle/docs/THREAT_MODEL.md) does not defend against ("We don't defend against hostile source code, dependencies or build files"). It needs a sandbox and a Rattle compiler in CI, which takes hours to build. It is out of scope and needs its own RFC (step 9).

## 5. What each step trusts

| Step | You rely on | What it can't do |
|---|---|---|
| `add NAME` | The index gave the hash of what the author published; the validator ran; the account owned the name | Show the author is honest or the contracts right. About the trust of copying a URL and hash from a web page, plus a validator |
| A build, `audit` | The lock, `buzztail.bzl`, Bazel's SHA-256 check, AnTT in your build. `audit` asks the index | A build never asks the index. A lying index can silence `audit`, not change a build |
| Website | Whoever runs it; for "checked", the verifier | Be a proof on your machine |
| `proof-status` | `rattle.toml`, the author's own file | It prints "proved" from a field the author wrote, though the RFC for packages gave manifests no `proved` key. The website does not show that mark |

**The index promises:** (1) for a name and version there is at most one record, and its `sha256` never changes; (2) a record was added by an account that owned the name then, and says what the archive's manifest says; (3) the archive had that hash and passed the extension's rules when validated, and from step 6 a copy exists; (4) nothing from a package ran while it was validated, other than V7's `bazel query`.

**It does not promise** that an author is honest, that contracts say what you want, that proofs hold, that an author's URL stays up, that an account wasn't taken over, that a name isn't a squat, or that two clients see the same file. Go's [checksum database](https://go.dev/blog/module-mirror-launch) detects the last.

## 6. Attacks

| Attack | What stops it, and what does not |
|---|---|
| **A pull request edits the workflow or validator** | The workflow that runs is the default branch's; the validator is from a pinned commit; V1 allows one file under `packages/`. *Not stopped:* a maintainer merging a bad change to the workflow or the pin |
| **A fork changes a package file it doesn't own** | V3 compares the author's numeric id with the base file's latest `owners`; V1 refuses any change to an old line |
| **Gap between the validated and the merged commit** | `--match-head-commit`; one merge per run against the current `main`. *Not stopped:* a maintainer merging in between. Two edits of one file then conflict, but two confusable new names in different files could both pass |
| **The URL serves other bytes to the validator than to users** | The record holds the validator's hash. A build refuses other bytes, and `mirrors` has the validated ones. It can break a build, not change one |
| **A redirect to a private address; a zip bomb, `..` path or duplicate name** | V4 to V6. The extension also keeps only entries below one folder. *Not stopped:* a hole in the runner's own network policy |
| **Squatting, confusable names** | V2, the daily limit, `needs-human`. *Not stopped:* a squatter with many accounts, or pairs V2's key doesn't map |
| **An `owners` record that removes the other owners** | Only the author can be removed; the rest needs a maintainer; a package can't be left without owner |
| **A compromised owner account** | *Nothing stops it from publishing a new version or adding an attacker as owner* (the attacker approves their own addition). Old versions don't change, no lock moves until its owner runs `update`, and owners and maintainers can yank. A delay before `update` takes a new version would help (question 7) |
| **A bug in the zip parser or Bazel's extractor during validation** | The job has no secrets. It could forge "valid" to job `merge`, which repeats V1 to V3 only. *Not stopped:* a listed package the extension would refuse; every build runs the extension again |
| **Index history rewritten** | No force push or deletion on `main`; a rewrite shows to anyone with an older clone and to `audit`. *Not stopped:* the operator showing one person other files, or a compromise of the GitHub organization |

## 7. Steps

Each step is one pull request (or a few), has its own tests, and is useful alone.

1. **The format and the validator for index changes:** `.github/scripts/buzztail_index.py` with V1 to V3 and the record builder (no network, no archive, no Bazel), its test, and vectors (the example above as a valid index, one invalid case per refusal). *Done when:* the vectors pass in CI and the example's lines are rebuilt byte for byte from a manifest. Anyone can then run an index on a static host.
2. **`buzztail add NAME`, `update`, `audit`** in `stack/buzztail`, against an index folder or URL, passing the same vectors. *Done when:* `add http` on the example index writes the lock above and `audit` reports the yank.
3. **The archive part:** V4 to V6, with built hostile zips (duplicate name, `../x`, symbolic link, bomb, header mismatch, duplicate JSON key, redirect to a private address). *Done when:* each is refused with its reason and the archive of `tests/packages` passes.
4. **The index repository and a read-only bot:** `config.json`, `reserved.txt`, branch protection, V7, and a workflow that validates every pull request and comments, while maintainers merge by hand; with a trial pull request from an account that has never contributed. *Done when:* a good pull request passes, and one that edits a workflow, changes a past line or has the wrong hash gets its reason.
5. **`mirrors` in `buzztail.bzl`** (trusted path), with cases in `check.sh`: a dead first mirror, a mirror with other bytes, an `http://` mirror, a non-string value. *Done when:* a lock with a dead `url` and a good mirror builds, and other bytes fail with the hash error.
6. **Job `merge` and the copies:** `--match-head-commit`, the R2 bucket, the secrets. *Done when:* a good pull request merges alone, its archive is at `archives.openrattle.org/sha256/…`, and a push after validation does not merge.
7. **`buzztail publish`, `yank`, `unyank`, `owners`.** *Done when:* a package goes from a folder to a merged record with no hand edit.
8. **The website at the "declared" level.** *Done when:* `packages.openrattle.org/p/http/` shows versions, readme and declared parts, with the sentence on what the mark means.
9. **The "checked" level** and, if question 7 says so, a transparency log: each its own RFC.

# Soundness and the trusted base

**What becomes trusted.** In a build, one change: `buzztail.bzl` (trusted, `/rattle/bazel/`) gains `mirrors`, extra URLs tried in order. The SHA-256 check is the same line that decides. The index, validator, bot, copies and website are **not** in the trusted base. If all of them lied, a build would still prove every crate from its own source and refuse bytes that don't match the lock. A hijacked index can lead `add` and `update` to a hash of the attacker's choice, but can't change a lock that exists. The website can show a wrong "checked", which is why the levels are kept apart and "checked" names who checked.

**Why no false proof passes.** As in the RFC for packages, a package's crate goes through `rattle_library` with its source in your build and AnTT checks it. This RFC adds no other source of a verdict, and no mark from the website enters a build.

**Trusted paths touched.** The validator is under `.github/` and decides what merges into the index, so its PR carries a `## Soundness` section. So does the `mirrors` PR, which also adds a paragraph to `rattle/docs/THREAT_MODEL.md`: the index and website are outside the trusted base, and what a lock fixes.

# Drawbacks

- **Something new to run:** a repository, a bot, a bucket, a Pages project, secrets, and a flat set of names that invites squats. No server, but a maintainer, and copies are a duty (storing, taking down, paying).
- **One operator.** Until a transparency log exists, the operator can show different files to different people.
- **GitHub is the identity.** Someone without an account can't publish.
- **Latency and lapse.** A version appears after the next bot run; scheduled workflows lapse after 60 days without activity.
- **V7 needs Bazel in CI,** slower to start than a script (not measured).

# Alternatives

- **A server with a database,** as crates.io has: tokens, counts, a search API, but it must be run, secured, paid for, and can be down.
- **No index (`buzztail add URL`),** which is where Zig is ([prior art](0000-packages.md#prior-art)) and where Buzztail is today. Nobody can find anything. It stays possible: a lock never needs the index.
- **Doing nothing:** users copy URLs and hashes by hand.
- **A Bazel registry,** declined by the RFC for packages (it brings Bazel code that runs). **Git tags of the author's repository,** as `rattle-pm` does. No central place for a name, no owner of a name, and a tag can move. A hash covers that for one program, not the first user.
- **Mutable lines,** as on crates.io: a yank is an edit. Appends give the prefix rule for free.
- **`pull_request_target`:** faster, but blocked by default in public repositories and forbidden by this repository's own test.

# Prior art

| System | What we take | What we don't |
|---|---|---|
| [crates.io sparse index](https://doc.rust-lang.org/cargo/reference/registry-index.html) | A file per package over HTTPS, a JSON object per line, a checksum, ETag caching, "each version only appears once" | Lines that change (`yanked`); a server that keeps a Git index in step |
| [Go modules](https://go.dev/ref/mod) and [checksum database](https://go.dev/blog/module-mirror-launch) | A version's content never changes; retraction keeps builds working; an untrusted proxy | The Merkle tree, for now. It answers "the operator shows different files" |
| [crates.io policies](https://rust-lang.github.io/rfcs/3463-crates-io-policy-update.html) (RFC 3463) | First come, first served; takeover by the owner's agreement; no deletion by owners, "to keep the registry as immutable as possible" | Owners deleting a crate. We never delete a record |
| This repository's [`automerge.yml`](../.github/workflows/automerge.yml) | A scheduled bot reading pull requests as git data; numeric ids; off switches | Its rule that owned paths never merge |
| [rattlebell](https://github.com/rattlebell/rattlebell) | Nothing yet | An independent "security-first package manager and registry" with its own CLI, `bell`. I read only its README. Not an index for Buzztail |

**Coordination.** The [`rattle-pm`](https://github.com/Zdgsd/rattle-pm) README (the prototype that `stack/buzztail` grew from) says it does not host a registry and that "The index (`buzztail add http`), publishing CI, and the website are the next steps (openrattleorg/rattle#405)". It plans no index of its own. Its open issue on a registry-independent proof-evidence receipt is where "checked" could take its format. The reader of the index in `stack/buzztail` should be written with its author (step 2).

# Unresolved questions

For the maintainers, each with the default this RFC proposes.

1. **Where does the index live, and who creates it?** (#405, first question.) Default: `openrattleorg/buzztail-index`, created by a maintainer, with no force push and no deletion on `main`. Steps 1 to 3 happen in this repository meanwhile.
2. **Which address?** (#405, second.) Default: `packages.openrattle.org` for site and index, `archives.openrattle.org` for copies, in a Pages project of its own. Neither name resolved on 2026-12-20. A path under `openrattle.org` would tie it to the main page's deploys and file limit.
3. **Keep copies from the first merge?** (#405, third.) Default: yes, in R2. If the maintainers would rather not pay or hold secrets, the fallback is no copies and an empty `mirrors`.
4. **Which rules on names and licenses?** Default: 3 to 32 characters in the index only, V2's confusable key, and a required SPDX `license` (declared, not verified) with the right to keep a copy.
5. **May the bot merge new names from accounts it has never seen?** Default: yes, within V2's limits, with a `hold` label and an off switch. Else a maintainer merges new names.
6. **Where does the validator live?** Default: `.github/scripts/`, an owned path in [CODEOWNERS](../.github/CODEOWNERS), so a maintainer reviews every change to the program that decides merges, with a `## Soundness` section, and the existing CI step `python3 -B -m unittest discover -s .github/scripts -p 'test_*.py'` (`antt.yml`) runs its tests. `stack/` has no owner, so the merge bot would merge a change there alone.
7. **What is left to later?** Default: all three of a transparency log; the "checked" level and its verifier (its own RFC); and a delay before `update` takes a version younger than N days, which needs a time that the bot writes into the record.

# Revisions

- 2026-12-20: first draft.
