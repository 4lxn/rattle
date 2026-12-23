# 0003. Guizo stays under Apache-2.0 and keeps every notice

- Status: Accepted. The copyright holder line awaits the owner's confirmation.
- Date: 2026-12-20

## Context

- The base is under Apache-2.0, "except where a folder's NOTICE or license file says otherwise" (`README.md:107-111`, read by the inventory).
- The tree holds third party material under several permissive licences, each with its own notice (INVENTORY, [inventory/08-licensing-provenance.md](../inventory/08-licensing-provenance.md)). That inventory has not been reviewed by a second reader.
- The owner asked that no copyright notice or original licence be removed.
- This record is an engineering decision, not legal advice.

## Decision

1. The fork's own files are under Apache-2.0, the licence of the base. Each new source file carries `SPDX-License-Identifier: Apache-2.0`.
2. The fork's new files name their author as the copyright holder: `Copyright 2026 Caio Figueirôa`. No file of upstream gets this line.
3. `LICENSE`, every `NOTICE` and every licence file of the base stay as they are. They may grow and never shrink.
4. A changed upstream file keeps its header and gains a notice of the change.
5. A component from another project enters only under [LICENSE_POLICY.md](../LICENSE_POLICY.md), with its licence and notice in place.

## Consequences

- Guizo can take changes from upstream and upstream could take changes from Guizo, since the licence is the same.
- Code under a copyleft licence cannot be ported into Guizo's tree without a new decision. It can be studied and cited.
- The fork has a notice of its own, [guizo/NOTICE](../../NOTICE), since 2026-12-23, when it took in the first component of another project. It names what came from other projects, and upstream's notices stay as they are.

## Alternatives

- A different licence for the fork's files. Rejected: it would split the tree into two licences for no gain.
- A collective holder such as "the project's authors". Not chosen: the project had one author when this was decided. Since 2026-12-22 it has a second one, `xWuWux`, whose new files carry `Copyright 2026 xWuWux`, as point 2 asks.
