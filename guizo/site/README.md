# The site

The pages at <https://guizo-lang.org/>. The workflow [site.yml](../../.github/workflows/site.yml) builds them on every change that touches them, and publishes them from `main`.

They carry two proof checkers, compiled to WebAssembly: that of the base and that of the fork. The first page asks both about one false statement, [demo/Main.antt](demo/Main.antt), which the base accepts and the fork refuses. The page `check/` takes any proof. Both checkers run in the reader's browser, and no text leaves it.

## What the pages may say

A page says what the repository says, and [build.py](build.py) stops when two sources do not fit.

| What | Where it comes from | What stops the build |
|---|---|---|
| The corrected faults, and the segments of the rattle | [corrections.toml](../registry/corrections.toml), the commit of each correction, and the last record of its tests. Those from before that registry are in [faults.toml](faults.toml) | A file that [policy.toml](../registry/policy.toml) declares belongs to none of them, or no record shows a correction as its commit has it |
| What was proved or measured | [evidence.toml](evidence.toml), and for what is measured again and again the last record of its kind | There is no such record, or an entry names a run that none of its records names |
| The programs of the first page, their mistakes and what the compiler said | [demos.toml](demos.toml) names the function and the mistakes. The code is read from the tree, and the words of the compiler from the last record of the run | A mistake no longer applies to the function, or the last run did not refuse it with the words that its file asks for |
| The page of the programs | The table of [guizo/programs](../programs/README.md), [programs.toml](programs.toml) for the groups, and [figures.toml](../registry/figures.toml) for the numbers | A program of the tree is in no group, or the mistakes of the groups are not all those of the last run |
| The page of the changes | [CHANGELOG.md](../../CHANGELOG.md) | It has a line of a kind that the site does not know |
| Every number that grows | [figures.toml](../registry/figures.toml), which says where each one is read | A page asks for a number that is not there |
| What the two checkers print about the statement | [demo/ask.mjs](demo/ask.mjs), run in the same workflow | The base does not accept it, or the fork does not refuse it |
| How far the checkers can be trusted in a browser | [checker/compare.mjs](checker/compare.mjs), run on the module that is published | An answer differs from that of the native checker of the same commit, or a false statement is accepted |
| The program that splits a price, and its refusal | [the example](../examples/installments/README.md) and the record of its run | The example no longer has the line that the recorded mistake changes |
| Where a vulnerability is reported, in `.well-known/security.txt` | [SECURITY.md](../../SECURITY.md) | It has no address to write to |
| The compiler that can be installed, and `install.sh` | [released.toml](../toolchain/released.toml), the record that it names, and the commands of [its page](../toolchain/README.md) | The record lacks an archive, the page of the toolchain lost a command, or the second build of the compiler gave another file |

So a new correction is on the site as soon as the registry and a record of its tests have it, and the rattle grows by a segment with every fifth. A new record of a run changes what the site says of it. Nobody writes a number twice.

The page of the repository, [.github/README.md](../../.github/README.md), speaks as the site does, and from the same sources. The site is built at every merge, but the forge shows that page as the tree has it. So it is written into the tree, from [pages/repository.txt](pages/repository.txt), with its pictures, the table of [STATUS.md](../docs/STATUS.md), the list of [FEATURES.md](../docs/FEATURES.md) from [features.toml](../registry/features.toml), and the numbers of the other pages of `guizo/docs`:

```bash
python3 guizo/tools/run.py refresh
```

[written.py](written.py) does it. `docs-check` runs on every change and fails when one of those files is not what this command writes.

## The folders

| Path | What it holds |
|---|---|
| [pages/](pages/home.html) | The text of each page. `{{name}}` is a value that `build.py` gives, or a number of [figures.toml](../registry/figures.toml), which has `{{name:words}}` too |
| [site.css](site.css), [js/](js/home.js) | The style and the scripts, with no library and no step that compiles them |
| [programs.py](programs.py), [changes.py](changes.py), [wording.py](wording.py) | What `build.py` takes from the programs and from the changelog, and how text and code are set |
| [js/models.js](js/models.js) | Models of the programs of the first page, which the reader tries. Nothing is proved about them. `test/e2e.mjs` compares them with the records |
| [woodcut.py](woodcut.py) | Draws the snake, the rattle and the bell as SVG, in the manner of the woodcuts of the *literatura de cordel* |
| [written.py](written.py) | Writes the page of the repository and what else says again what another file says first |
| [banner.py](banner.py) | Prints the pictures of the page of the repository, for the light and for the dark, with the animal of `woodcut.py`. A picture there can load no font, so its words are outlines: [letters.py](letters.py) wrote them into [letters.json](letters.json) |
| [fonts/](fonts/subset.py) | The three fonts, cut to the letters that the pages use, with their licenses |
| [checker/](checker/build.sh) | Builds the checker for the browser, with a patch that is applied to a copy of the sources, and compares it with the native one. A test in `guizo/tools/tests/test_site.py` fails when the patch no longer fits the sources |
| [demo/](demo/Main.antt) | The statement of the first page |
| [test/](test/e2e.mjs) | Opens every page in Chrome, in light, in dark and on a small screen, and uses both checkers as a reader would |

The checker for the browser, the editor and the report of an answer come from [rattle-tab](https://github.com/yacinealloul/rattle-tab), by Yacine Alloul, under Apache-2.0. Each file says what it took. [NOTICE](../NOTICE) lists them.

## The address

`guizo-lang.org` is registered with Cloudflare, in an account that is the project's own, and is renewed each year on 24 December. Cloudflare answers for its DNS, which is signed, and stands aside for the pages: the name and `www` lead to GitHub Pages without its proxy, since GitHub has to be reached under the name to renew the certificate.

The address is written once, in `ADDRESS` of [build.py](build.py). What the site had before, `cfigueiroa.github.io/guizo/`, leads here, so the commands of the first releases still work.

Mail to `security@` and `hello@` is passed on to the maintainer. No mail is sent from the name, and its DMARC record asks others to refuse what claims to be.

## Building it

Python 3.11 or later builds the pages, and Node 26 runs the rest. The checkers need the Rust toolchain of `antt/rust-toolchain.toml`, and take about twenty minutes each on four processors.

```bash
base=3237c1496bb7566637d2bacf51c67d8c984d4e56
for name in base guizo; do
  if [ "$name" = base ]; then commit=$base; else commit=HEAD; fi
  guizo/site/checker/build.sh "$commit" "/tmp/checkers/$name"
  node guizo/site/checker/compare.mjs "/tmp/checkers/$name" "/tmp/compared/$name"
  cp "/tmp/compared/$name/comparison.json" "/tmp/checkers/$name/"
done
node guizo/site/demo/ask.mjs /tmp/checkers /tmp/answers.json
python3 guizo/site/build.py /tmp/site --checkers /tmp/checkers --answers /tmp/answers.json
node guizo/site/test/e2e.mjs /tmp/site /tmp/pictures
```

The tests of `build.py`, and of the links and the markup of the pages, need none of that and run with the other tests of the tools: `python3 -m unittest discover -s guizo/tools/tests -p test_site.py`.

## What is not covered

- The comparison runs in Node, with the call stack that a browser gives. Another browser, or a smaller stack, may leave more proofs without an answer. No proof has got a different one.
- The test in a browser uses Chrome alone. Nobody has used the pages in Firefox or Safari and recorded it.
- The pages check proofs. They do not compile programs: the compiler is a program for Linux on x86-64.
- Nobody has tried the pages with a screen reader. The test covers the order of the headings, the names of links and buttons, and the contrast of the text.
