+++
kind = "consumer"
prelude = ["module", "interface", "item"]
+++
The meaning and authority of recorded choices interpreted from [profile_full.intent.decision collection], [profile_full.intent.decision entry], [profile_full.intent.owner attachment], [profile_full.intent.entry identity], [profile_full.intent.entry form] and [profile_full.intent.field occurrence] evidence: each [decision] and its stable ID, its [field]s, the [module tree] holding its history, and owner-scoped [profile_full.intent.decision collection]s attached to [module]s or [profile_base.foundation.workspace]s.

## Structure

```
  defines:
    decision     why a [module], its [item]s or the structure it owns are as they are, or a
                 [profile_base.foundation.workspace]'s membership and shared-version or ordered
                 publication, evidenced by [profile_full.publication.release evidence]: one
                 [profile_full.intent.decision entry] interpreted under its stable
                 [profile_full.intent.entry identity], which names it alone across changes and moves
                 within its owner-scoped [profile_full.intent.decision collection], attached through
                 [profile_full.intent.owner attachment] to exactly one [module] or
                 [profile_base.foundation.workspace]; its statement is the choice it makes, its
                 active or pointer-only [profile_full.intent.entry form] preserves its history, it
                 is no [item], and each [module] holds one
                 [profile_full.intent.decision collection] for all its [decision]s across
                 representations
    field        a part of a [decision] under one of the language's words for it, discovered as a
                 [profile_full.intent.field occurrence] with its contained
                 [profile_base.integration.references.occurrence]s and
                 [profile_base.integration.references.target identity] or
                 [profile_base.integration.references.uncertain target] evidence, including
                 [profile_full.intent.entry reference] evidence for collection-local designations:
                 Stated by, [semantics.reference.reference]s to the [item]s, [interface]s or other
                 [profile_base.foundation.unit]s whose own statements or structure enact the choice,
                 naming only those enactors and resolving them through
                 [profile_base.integration.references.resolve], rather than everything its reasons
                 or implementation use; where no such [profile_base.foundation.target] is named, the
                 owning [module]'s structure or owning [profile_base.foundation.workspace]'s
                 declaration enacts it; Because, its reasons; Accepting, its costs; Revisit, what
                 would call for a provisional choice to be taken again; Rejected, each rejected
                 option and its reason; Superseded by, its successor [profile_full.intent.entry
                 reference] and resolved [profile_full.intent.entry identity] or uncertainty,
                 preserved as [profile_full.intent.successor evidence]; Formerly, the stable
                 [profile_full.intent.entry identity] the same [profile_full.intent.decision entry]
                 bore before a move rather than a pointer to another current
                 [profile_full.intent.decision entry], preserved as
                 [profile_full.intent.former identity]; and Taken by, the role of a writer who took
                 the choice alone, preserved as [profile_full.intent.writer role evidence]
    module tree  one [module] and all its parts considered as one design and history holder: their
                 [decision] IDs remain stable within each owner-scoped
                 [profile_full.intent.decision collection], its
                 [profile_full.intent.decision collection]s gain their owning context through
                 [profile_full.intent.owner attachment], and it adds no material kind or
                 [profile_full.intent.decision collection] beside those of its [module]s
```

## Rules

```
  requires:
    decision authority   a composed [module] has exactly one
                         [profile_full.intent.decision collection] across every
                         [profile_base.foundation.artifact] and representation contributing to it,
                         while a [profile_base.foundation.workspace]'s
                         [profile_full.intent.decision collection] attaches directly to that
                         [profile_base.foundation.workspace] through
                         [profile_full.intent.owner attachment] and supplies no
                         [profile_base.foundation.identity] for the
                         [profile_base.foundation.workspace] or parallel member-[module]
                         [profile_full.intent.decision collection];
                         Stated by [semantics.reference.reference]s and
                         [profile_full.composition.fact authority] distinguish enacting contract and
                         implementation choices, and different ownership or lifecycles call for
                         separate [module]s rather than parallel
                         [profile_full.intent.decision collection]s; no
                         [semantics.reference.reference] in a [interface] lands on a [decision], so
                         a public contract cannot depend on the history explaining it or form a
                         mutual reliance with it
    decision scope       a [module]'s [decision] may name [item]s of its
                         [semantics.design.default interface] and [semantics.design.body] bare, both
                         halves where [profile_full.design.pair evidence] identifies the one
                         [profile_base.foundation.pair] they form for a [semantics.design.body]
                         [item], while an [item] of every named [interface] requires qualification
    decision separation  each [profile_base.foundation.package] holding
                         [profile_full.composition.fact authority] retains authority over its own
                         [profile_full.intent.decision collection] and stable IDs, including where
                         another [profile_base.foundation.package] is derived from it; derivation
                         alone merges neither their histories nor their ownership and grants the
                         derived [profile_base.foundation.package] no
                         [profile_full.composition.fact authority]
```
