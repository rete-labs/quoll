+++
kind = "provider"
"module lead" = true
prelude = []
+++
Representation-neutral [occurrence] evidence for semantic closed change.

## Structure

```
  occurrence        a discovered [foundation.reference] in a [foundation.artifact], preserving the
                    concrete form and designation that carry it and the evidence needed to revisit
                    it
  target identity   the [foundation.identity] a provider attributes to the [foundation.target] an
                    [occurrence] designates, under the supplying representation's visibility and
                    scope rules
  uncertain target  an [finding.uncertain] that an [occurrence]'s [target identity] is not
                    established within the [target scope], its candidates the [foundation.target]s
                    the occurrence may designate
  defines:
    source scope  requested set of [foundation.artifact]s to search for [occurrence]s
    target scope  requested set of [foundation.artifact]s within which an [occurrence]'s
                  [foundation.target] is established
```

## Flow

```
  resolve  return every [occurrence] in a [source scope] with its [target identity] established
           within the [target scope], or its [uncertain target]
  check    return every [occurrence] in a [source scope] with no [target identity] established
           within the [target scope]
  find     return every [occurrence] in a [source scope] whose [target identity] is the requested
           [foundation.identity] within the [target scope], with every [uncertain target] that may
           designate it
```

## Rules

```
  established references  every [foundation.reference] in a [source scope] yields an [occurrence]
                          with exactly one [target identity] established within the [target scope],
                          or an [uncertain target]
```
