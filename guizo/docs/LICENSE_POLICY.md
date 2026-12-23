# Licence policy

How licences are handled in Guizo. This is an engineering policy. It is not legal advice, and a real doubt goes to a lawyer before the code goes in.

## The licence of Guizo

Apache-2.0, the licence of the base. See [DECISIONS/0003-licence-and-notices.md](DECISIONS/0003-licence-and-notices.md).

## What the licence asks of a fork

Section 4 of Apache-2.0, as the project reads it:

| Duty | How it is met |
|---|---|
| Give recipients a copy of the licence. | `LICENSE` stays at the root, untouched. |
| Mark changed files with a prominent notice. | Each changed upstream file carries the words `Modified by the Guizo project` and what changed. The [provenance guard](DIVERGENCES.md#what-the-guard-enforces) fails without them. |
| Keep the copyright, patent, trademark and attribution notices of the source. | No header is removed. The guard fails when a copyright or licence line disappears. |
| Carry the attribution notices of the `NOTICE` file. | Every `NOTICE` of the base stays. Such files may grow and never shrink. |

The licence does not grant the use of upstream's names or marks. Guizo is described as a fork of Rattle because that is a fact, and nothing suggests that upstream endorses it.

## Component by component

Licences are decided for each component, never for a project as a whole, because one repository often holds several.

1. Read the licence files of the component at the commit being used. The forge's label is a pointer: UNKNOWN in [the registry](../registry/upstreams.toml) only means that the forge could not classify the files.
2. Record the SPDX identifier, the path of the licence text and the commit.
3. Ship the licence text and the notice with the component, and name the component in [guizo/NOTICE](../NOTICE).
4. Check every file's header, not only the root: a tree under one licence can hold files under another.

## What may enter Guizo's tree

| Class | Examples | Rule |
|---|---|---|
| Permissive and widely reviewed | Apache-2.0, MIT, BSD-2-Clause, BSD-3-Clause, ISC, Zlib, 0BSD, Unicode-3.0 | Allowed, with the component's licence and notice in place. |
| Any other permissive licence | | Needs a [decision record](DECISIONS/README.md) that quotes the licence's conditions. |
| Weak copyleft | MPL-2.0, LGPL | Needs a decision record that says how the component stays separable. Not allowed by default. |
| Strong copyleft | GPL, AGPL | Not allowed in Guizo's tree. May be studied and cited as a source of ideas, with the citation recorded, as the base itself does. |
| No licence, or terms that forbid redistribution or commercial use | | Not allowed. Not even as a temporary copy. |

Which licences the base already holds is listed in the fork's inventory ([inventory/08-licensing-provenance.md](inventory/08-licensing-provenance.md)). It found no copyleft licence text in the tree, and two components whose terms need a closer look before anything built from them is distributed. Most of that inventory has had one reader only, and a partial second reading corrected 12 of the 31 claims it checked, so read the licence of anything you touch, including files of the base.

## Projects with other licences

A project built with Guizo chooses its own licence. A component that cannot enter Guizo's tree may still be acceptable there. The registry records each upstream's licence so that this can be checked per project.

## Dependencies of the tools

The fork's tools use the standard library of Python only. A new dependency of any kind, for a tool, a workflow or the language, needs a decision record with its licence, its maintainers and its pinned version.

## When a licence changes upstream

The [watch](UPSTREAMS.md#the-watch) reports LICENSE_CHANGED and LICENSE_MISMATCH. Any port from that project stops until a person has read the new terms. What was taken under the old terms stays under the old terms, at the commit it was taken from.
