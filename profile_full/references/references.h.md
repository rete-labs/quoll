+++
kind = "provider"
prelude = []
+++
Representation-neutral reference-declaration and edition evidence: [alias declaration], [use declaration] and [alias resolution], plus exact [edition identity], [prelude selection], [edition binding] and [selected bindings] carrying terminal spellings and opaque target identities without consumer interpretation, dependency or closure semantics.

## Structure

```
  alias declaration  an explicit file-local alias in a [profile_base.foundation.artifact],
                     preserving its local spelling, qualified value, place and declaring unit
                     without changing [profile_base.integration.references.target identity] or
                     visibility
  use declaration    an explicit use mapping in a [profile_base.foundation.artifact], preserving its
                     qualified prefix, ordered source text of continuations, place and declaring
                     unit; continuation order carries no semantic ordering
  alias resolution   the association of an explicit or derived local spelling with an already
                     visible [profile_base.integration.references.target identity] through
                     [profile_base.integration.references.resolution], with collision, cycle,
                     ambiguity and unresolved-target evidence retained
  edition identity   the exact identity of the language edition named for an artifact or workspace,
                     joined to [profile_base.integration.packages.package identity] and
                     [profile_base.integration.packages.selected state] rather than to a location or
                     selector alone
  prelude selection  the omitted, empty or explicit-subset prelude declaration applying to one
                     [profile_base.foundation.artifact], preserving its spelling, place and selected
                     terminal names without inheritance
  edition binding    one terminal spelling and its opaque
                     [profile_base.integration.references.target identity] declared by the authority
                     of an [edition identity], with no consumer target meaning assigned here
  selected bindings  the [edition binding]s selected for one [profile_base.foundation.artifact] by
                     its [prelude selection], preserving terminal spelling and opaque
                     [profile_base.integration.references.target identity] for mechanical reference
                     resolution
```

## Rules

```
  requires:
    alias coverage       every explicit alias yields an [alias declaration] and every declaration
                         derived from a [use declaration] is accounted for, including duplicates,
                         collisions and invalid targets as evidence
    use expansion        each explicit continuation of a [use declaration] maps to one local
                         spelling taken from its final segment, with no alias for the prefix, no
                         wildcard inference and no additional continuation derived implicitly
    alias targets        every [alias resolution] resolves only an already visible target through
                         [profile_base.integration.references.reference sight],
                         [profile_base.integration.references.target identity] and
                         [profile_base.integration.references.resolution]; collisions, cycles,
                         ambiguity and unresolved targets yield a
                         [profile_base.integration.references.uncertain finding] rather than an
                         invented target or added sight
    edition exactness    every [edition identity] joins its named edition to base
                         [profile_base.integration.packages.selected state] exact enough to recover
                         the authoritative binding records, with no edition inherited between
                         independent package or workspace declarations
    binding authority    every [edition binding] is carried as a record of its named
                         [edition identity]'s authority; the provider neither invents a binding nor
                         enumerates or substitutes consumer targets of its own
    selection completeness  every [profile_base.foundation.artifact] receives [selected bindings] by
                            applying its omitted, empty or explicit-subset [prelude selection] to
                            exactly the bindings of its [edition identity], with unknown or
                            duplicate selections retained as explicit uncertainty
    binding opacity      every [edition binding] and [selected bindings] carries an opaque
                         [profile_base.integration.references.target identity] without interpreting
                         consumer meaning or creating a [profile_base.foundation.dependency],
                         [profile_base.integration.references.reference sight] or
                         [profile_base.integration.packages.exposure] edge
```
