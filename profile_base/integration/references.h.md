+++
kind = "provider"
"module lead" = true
prelude = []
+++
Representation-neutral evidence for semantic closed change: [occurrence] discovery, [reference sight], [target identity] and [resolution] of [foundation.reference]s, with declared [fidelity] and every [uncertain finding] made explicit.

## Structure

```
  occurrence        a discovered [foundation.reference] in a [foundation.artifact], preserving the
                    concrete form and designation that carry it and the evidence needed to revisit
                    it
  reference sight   the [foundation.target]s that [foundation.reference]s in one
                    [foundation.artifact] domain may designate in another, independently of general
                    design visibility and [foundation.package] [foundation.dependency] authorization
  target identity   the [foundation.identity] a provider attributes to an [occurrence]'s
                    [foundation.target], including one that is an identified [foundation.artifact]
  resolution        the determination of the [foundation.target] designated by an [occurrence]
                    through its designation and [target identity], under one rule for every reader
  fidelity          the declared quality of [occurrence] discovery, [reference sight],
                    [target identity] and [resolution] mappings: mechanical, agent-inferred and
                    reviewed, partial or unsupported
  uncertain finding  an explicit finding of ambiguous, incomplete, unsupported or suspected gaps in
                     [occurrence], [reference sight], [target identity] or [resolution] evidence,
                     naming the affected [occurrence]s and the scope whose certainty remains open
```

## Rules

```
  requires:
    occurrence discovery  every [foundation.reference] in the provider's declared
                          [foundation.artifact] scope yields an [occurrence], including one whose
                          designation is ambiguous or whose [foundation.target] cannot be resolved
    sight bounded         every [occurrence] designating a [foundation.target] across
                          [foundation.artifact] domains is authorized by [reference sight], with no
                          unresolved or unauthorized crossing presented as resolved
    resolved targets      every [occurrence] receives [resolution] to its [target identity] wherever
                          the evidence determines one; an ambiguous, incomplete or unsupported
                          result yields an [uncertain finding], never an invented
                          [foundation.target] or a silent omission
    declared fidelity     every mapping supplying [occurrence discovery], [reference sight],
                          [target identity] and [resolution] declares its [fidelity]; partial or
                          unsupported [fidelity] yields an [uncertain finding] and never excuses an
                          omitted obligation of this provider [foundation.interface]
    change evidence       [occurrence discovery], [target identity] and [resolution] supply the
                          evidence needed to locate every statement whose [foundation.target]'s
                          designation or meaning change may require review, with every gap an
                          [uncertain finding]; the provider supplies no judgement of which
                          statements need semantic rewriting
```
