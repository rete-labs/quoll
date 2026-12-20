+++
kind = "provider"
prelude = []
+++
Representation-neutral evidence for the local names an artifact declares or selects from its edition.

## Structure

```
  defines:
    alias  a name available for use within one [profile_base.foundation.artifact]

  use declaration   the whole of one explicit prefix-and-continuations use mapping in a
                    [profile_base.foundation.artifact], preserving its qualified prefix, ordered
                    source text of continuations, concrete form, place and declaring unit, whether
                    empty, unsupported, ambiguous or yielding derived [alias]s
  alias resolution  the evidence for one explicit or derived [alias], preserving its complete source
                    declaration, concrete form, place and declaring unit together with its established
                    [profile_base.integration.references.target identity] or an explicit
                    [profile_base.integration.finding.uncertain] finding, retaining collision,
                    cycle, ambiguity and unresolved-target evidence
  prelude names     the names one [profile_base.foundation.artifact] draws from its
                    [publication.edition identity] under an omitted, empty or explicit-subset
                    selection, preserving the selection's concrete form and place and each selected
                    terminal spelling with its opaque
                    [profile_base.integration.references.target identity], including an empty
                    selection
```

## Rules

```
  alias coverage  every explicit [alias] yields complete [alias resolution] evidence, retaining
                  duplicates and collisions
  use expansion   every explicit use mapping yields a [use declaration], and its declared
                  continuations yield complete [alias resolution] evidence, including an empty
                  result where there are none; every unsupported or ambiguous outcome yields a
                  [profile_base.integration.finding.uncertain]
  prelude completeness  every [profile_base.foundation.artifact] yields [prelude names], without
                        inheritance between [profile_base.foundation.artifact]s; an unknown or
                        duplicate selection, or a selection whose target is missing, ambiguous or
                        unresolved, yields [profile_base.integration.finding.uncertain] naming the
                        affected selection and its candidates, preserving the selection without
                        choosing a target
```
