// SPDX-License-Identifier: Apache-2.0
//
// From Open Rattle (https://github.com/openrattleorg/rattle), stack/ui/src/tests/fixtures/registry/card.rs, commit
// a0582d826dd6f805ca2345c12ac156852eceab3c, under Apache-2.0.
// Modified by the Guizo project: this note was added, and nothing else changed.

//! A ready-made card component used by the local registry tests.

use ui::element::{BuildError, Element, Node};

/// Builds a card containing `text`.
pub fn card(text: &str) -> Result<Element, BuildError> {
    let node = Node::new("section")?
        .attr("class", "card")?
        .child(Element::text(text))?;
    Ok(Element::node(node))
}
