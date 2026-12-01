+++
kind = "provider"
"module lead" = true
prelude = []
+++
Decision and entry realization evidence for a [profile_base.foundation.module] or another attached [profile_base.foundation.unit]: stable [decision collection] [profile_base.foundation.identity], explicit [owner attachment], [decision occurrence] and [reference occurrence] discovery, and [entry occurrence], [entry identity], [entry form], [field occurrence], [successor evidence], [former identity] and [writer role evidence] preserving recorded intent without judging its correctness.

## Structure

```
  decision collection   an identity-bearing [profile_base.foundation.unit] holding decisions,
                        independent of the [profile_base.foundation.artifact]s carrying its
                        occurrences
  owner attachment      the explicit relation of a [decision collection] to exactly one owning
                        [profile_base.foundation.module]
  decision occurrence   a discovered decision in a [profile_base.foundation.artifact], preserving
                        its concrete form and the evidence needed to revisit it, with its
                        [decision collection] and owning [profile_base.foundation.module] context
  entry occurrence      a discovered recorded entry in a [profile_base.foundation.artifact],
                        preserving its concrete form, place and attached-unit evidence, with its
                        [decision collection] and owning [profile_base.foundation.module] context
                        where it belongs to one
  reference occurrence  a [profile_base.integration.references.occurrence] standing in a
                        [decision occurrence] or [entry occurrence], carrying the same collection,
                        owner or other attached-unit context
  entry identity        the stable identifier attributed to an [entry occurrence], retaining its
                        spelling and attached-unit context across changes to its carrying
                        [profile_base.foundation.artifact] or location
  entry form            the active or pointer-only form of an [entry occurrence], preserving its
                        statement and fields or its sole successor pointer as written
  field occurrence      a discovered field of an [entry occurrence], preserving its field word,
                        order, text and contained [reference occurrence]s
  successor evidence    the successor identifier and pointer spelling declared by an [entry form],
                        without judging whether supersession is semantically correct
  former identity       the former identifier and whole- or in-part relation declared for an
                        [entry occurrence], preserving its historical identity evidence
  writer role evidence  the declared writer role carried by an [entry occurrence]'s Taken by field,
                        preserving its text without treating it as a ratified verdict
```

## Rules

```
  requires:
    collection identity         every [decision collection] retains its
                                [profile_base.foundation.identity] across changes to the
                                [profile_base.foundation.artifact]s carrying its occurrences; no
                                [profile_base.foundation.artifact] or storage location supplies that
                                identity
    explicit owners             every [decision collection] has [owner attachment] to exactly one
                                owning [profile_base.foundation.module], independent of where its
                                occurrences are carried
    intent occurrence discovery  every decision in the provider's declared
                                 [profile_base.foundation.artifact] scope yields a
                                 [decision occurrence], and every
                                 [profile_base.foundation.reference] in one a
                                 [reference occurrence], under
                                 [profile_base.integration.references.occurrence discovery],
                                 [profile_base.integration.references.resolution],
                                 [profile_base.integration.references.fidelity] and
                                 [profile_base.integration.references.uncertain finding]; this
                                 supplies realization evidence alone for closed change, judging no
                                 decision's meaning or semantic correctness and no statement's
                                 required rewrite
    entry coverage              every entry in the provider's declared
                                [profile_base.foundation.artifact] scope yields an
                                [entry occurrence], every field a [field occurrence] and every
                                [profile_base.foundation.reference] in one a [reference occurrence],
                                with artifact, place and attached-unit context preserved whether the
                                entry is active, pointer-only, module-owned or workspace-attached
    entry identity evidence     every [entry occurrence] receives [entry identity] and [entry form]
                                evidence, including its stable ID, active or pointer-only form and
                                any [successor evidence] or [former identity]; the provider judges
                                neither the correctness of those declarations nor the decision's
                                meaning
    field evidence              every [field occurrence] preserves its field word, order, complete
                                text and [reference occurrence]s under its [entry occurrence], with
                                no field normalized into consumer meaning or omitted because its
                                declaration is invalid
    entry uncertainty           missing, duplicate, ambiguous or unsupported [entry occurrence],
                                [entry identity], [entry form], [field occurrence], successor,
                                former or [writer role evidence] yields a
                                [profile_base.integration.references.uncertain finding] naming the
                                affected entry and open context, never an invented identity or
                                silent omission
```
