+++
kind = "provider"
prelude = []
+++
Representation-neutral structural evidence: shared [unit identity] and statement [attachment], [module mapping], [interface mapping], [body mapping] and [item mapping], broad [design sight] and actual [uses], [interface uses] as their [foundation.interface] subset, and exhaustive [interface kind] judgements.

## Structure

```
  unit identity    the [foundation.identity] a provider supplies for every mapped [foundation.unit],
                   distinct from any [foundation.identity] of the [foundation.artifact] holding its
                   statements
  attachment       the association of a statement in a [foundation.artifact] with the
                   [foundation.unit] whose meaning it supplies, through [unit identity] and
                   independently of the statement's concrete form or location or the
                   [foundation.unit]'s structural role
  module mapping   the identification of [foundation.module]s and their statements in a provider's
                   [foundation.artifact]s through [unit identity] and [attachment]
  interface mapping  the identification of [foundation.interface]s and their promises and freedoms
                     in a provider's [foundation.artifact]s through [unit identity] and
                     [attachment], whether named or unnamed and whether or not implementation
                     statements share the same construct
  body mapping     the identification of [foundation.body] implementation choices in a provider's
                   [foundation.artifact]s through [unit identity] and [attachment], including
                   choices sharing a construct with [foundation.module] or [foundation.interface]
                   statements
  item mapping     the identification of [foundation.item]s and the mapping of statements in a
                   provider's [foundation.artifact]s to those [foundation.item]s, with the provider
                   declaring which constructs supply [foundation.item]s and at what granularity,
                   including which local or intermediate constructs are excluded
  design sight     the [foundation.unit]s and [foundation.item]s visible to a declared semantic
                   design context, which may be a [foundation.module], [foundation.interface],
                   [foundation.body] or [foundation.item] and is never a [foundation.artifact]
  uses             the [foundation.unit]s within a context's [design sight], other than those the
                   context itself provides, whose statements the context actually relies on, whether
                   or not they are [foundation.interface]s
  interface uses   the subset of [uses] landing on [foundation.interface]s, supplying the reliance
                   evidence for dependency-inversion review
  interface kind   the consumer or provider judgement for a mapped [foundation.interface], supplied
                   by declared profile conventions, canonical supplements or reviewed inference and
                   distinct from any realization relation
```

## Rules

```
  requires:
    structural mappings  every [foundation.unit] in the provider's declared [foundation.artifact]
                         scope has [unit identity], every statement about it has [attachment], and
                         [module mapping], [interface mapping], [body mapping] and [item mapping]
                         together account for its structural meaning; every [foundation.item]
                         included by [item mapping] receives its [foundation.identity] and has its
                         statements in the provider's [foundation.artifact]s mapped to that
                         [foundation.item] within the declared granularity, while declared local or
                         intermediate exclusions remain possible; [item mapping] explicitly declares
                         the constructs and granularity supplied rather than inheriting canonical
                         names or member boundaries; no mapping confuses the [foundation.artifact]
                         holding a statement with its [foundation.unit]
    visible structure    for every declared semantic design context, [design sight] covers all
                         visible design context; [uses] records the context's actual reliance on
                         [foundation.unit]s in that sight, other than those the context itself
                         provides, and [interface uses] remains its [foundation.interface] subset;
                         neither visibility nor reliance makes a [foundation.module] a
                         [foundation.interface]
    exhaustive kinds     every mapped [foundation.interface] receives exactly one [interface kind]
                         judgement, consumer or provider, with no unclassified case; native syntax
                         or a realization relation alone does not establish the judgement, and
                         reviewed inference remains explicit under the provider's declared mapping
                         quality
```
