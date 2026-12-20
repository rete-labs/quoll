+++
kind = "provider"
prelude = []
+++
Representation-neutral [foundation.statement] evidence for [foundation.unit]s and [foundation.item]s.

## Structure

```
  statement attachment     the association of a [foundation.statement] in a [foundation.artifact]
                           with the [foundation.unit] or [foundation.item] whose meaning it supplies
  module mapping  the identification of the [foundation.statement]s of a [foundation.module] and of
                  every [foundation.unit] nested in it, through [statement attachment] to each and
                  to their [foundation.item]s
  item mapping    the selection of the [foundation.statement]s supplying an [foundation.item]
                  through [statement attachment], with whichever of its
                  [foundation.item declaration] and [foundation.item implementation] it carries told
                  apart where the representation shows them apart, the same
                  [foundation.statement]s supplying both where it shows them coinciding
  implementation relation  a relation a representation shows in which one [foundation.item]
                           implements another, with the [foundation.statement]s that carry it out,
                           which are the implementing [foundation.item]'s own
                           [foundation.item implementation] and are reached from the implemented
                           [foundation.item] through the relation
  uncertain mapping        an [finding.uncertain] that the requested [foundation.reference]
                           designates no [foundation.module] or [foundation.item], or that a
                           [module mapping], an [item mapping] or an [implementation relation] is
                           not established: which [foundation.unit]s are nested in a
                           [foundation.module]; which [foundation.unit] or [foundation.item] a
                           [foundation.statement] supplies; which of an [foundation.item]'s
                           [foundation.statement]s supply each [foundation.item declaration] and
                           [foundation.item implementation] it carries; which
                           [implementation relation]s an [foundation.item] takes part in
```

## Flow

```
  map module  return the [module mapping] of the [foundation.module] the requested
              [foundation.reference] designates
  map item    return the [item mapping] of the [foundation.item] the requested
              [foundation.reference] designates
  find implementations  return every [implementation relation] the [foundation.item] the requested
                        [foundation.reference] designates takes part in
```

## Rules

```
  structural mappings  the [module mapping] and [item mapping] of a requested [foundation.module] or
                       [foundation.item] account for every [foundation.statement] supplying its
                       declared structure, and every [implementation relation] it takes part in is
                       returned, or an [uncertain mapping]
  scoped reads  every action reads only the [foundation.artifact]s its caller supplies with the
                requested [foundation.reference]
```
