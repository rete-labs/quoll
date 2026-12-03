+++
kind = "consumer"
implementation = "self"
prelude = ["module", "interface", "item"]
+++
The meaning and authority of recorded choices interpreted from [profile_full.intent.decision collection], [profile_full.intent.decision occurrence], [profile_full.intent.entry occurrence], [profile_full.intent.entry identity], [profile_full.intent.entry form] and [profile_full.intent.field occurrence] evidence: each [decision] and its stable ID, its [field]s, the [module tree] holding its history, and one collection attached to each composed [module].

## Structure

```
  decision     why a [module], its [item]s or the structure it owns are as they are: a
               [profile_full.intent.decision occurrence] or [profile_full.intent.entry occurrence]
               interpreted under its stable ID, carried by [profile_full.intent.entry identity],
               which names it alone across changes and moves; its statement is the choice it makes,
               its active or pointer-only [profile_full.intent.entry form] preserves its history, it
               is no [item], and its [module] holds one collection for all its [decision]s across
               representations
  field        a part of a [decision] under one of the language's words for it, discovered as a
               [profile_full.intent.field occurrence] with its contained
               [profile_full.intent.reference occurrence]s: Stated by,
               [semantics.reference.reference]s to the [item]s, [interface]s or other
               [profile_base.foundation.unit]s whose own statements or structure enact the choice,
               naming only those enactors and resolving them through
               [profile_base.integration.references.resolution], rather than everything its reasons
               or implementation use; where no such [profile_base.foundation.target] is named, the
               current [profile_base.foundation.unit]'s structure enacts it; Because, its reasons;
               Accepting, its costs; Revisit, what would call for a provisional choice to be taken
               again; Rejected, each rejected option and its reason; Superseded by, its successor,
               preserved as [profile_full.intent.successor evidence]; Formerly, the stable ID it
               bore before a move, preserved as [profile_full.intent.former identity]; and Taken by,
               the role of a writer who took the choice alone, preserved as
               [profile_full.intent.writer role evidence]
  module tree  one [module] and all its parts considered as one design and history holder: their
               [decision] IDs remain stable within it, its
               [profile_full.intent.decision collection]s gain their owning context through
               [profile_full.intent.owner attachment], and it adds no material kind or [decision]
               collection beside those of its [module]s
```

## Rules

```
  requires:
    decision authority   a composed [module] has exactly one [decision] collection across every
                         [profile_base.foundation.artifact] and representation contributing to it;
                         Stated by [semantics.reference.reference]s and
                         [profile_base.foundation.unit] authority distinguish enacting contract
                         choices from delegated implementation choices, and different ownership or
                         lifecycles call for separate [module]s rather than parallel collections; no
                         [semantics.reference.reference] in a [interface] lands on a [decision], so
                         a public contract cannot depend on the history explaining it or form a
                         mutual reliance with it
    decision scope       a [module]'s [decision] may name [item]s of its
                         [semantics.design.default interface] and [semantics.design.body] bare, both
                         halves where [profile_full.design.pair evidence] carries one
                         [profile_full.design.pair target identity] for a [semantics.design.body]
                         [item], while an [item] of every named [interface] requires qualification
    decision separation  each [profile_base.foundation.package] retains authority over its own
                         [decision] collection and stable IDs, including where another
                         [profile_base.foundation.package] is derived from it; derivation alone
                         merges neither their histories nor their ownership
```
