+++
kind = "consumer"
implementation = "self"
prelude = ["package", "interface", "item"]
+++
Opt-in semantic compatibility for independently evolving parts: a declared [compatibility guarantee], asymmetric [consumer growth] and [provider growth], changes that may break either side, and [native refinement]s that add target-specific evidence without replacing the common rules.

## Structure

```
  compatibility guarantee  a declared semantic-compatibility promise for one [interface] or part of
                           a [package], applying only where that part opts in and independently of
                           every other part; it concerns who must change when meaning evolves, not
                           binary linkage, and a [semantics.graph.version] alone declares no
                           guarantee
  native refinement       additional source, binary, link-time or runtime compatibility rules a
                          [workflow.profile.native profile] declares for its mappings, with their
                          [workflow.profile.profile fidelity] and evidence explicit; these refine
                          the common semantic guarantee for the target rather than replacing it
  open:
    compatibility declaration  the concrete declaration by which an [interface] or [package] part
                               adopts a [compatibility guarantee], left for the design that
                               implements that guarantee
```

## Rules

```
  requires:
    opt in               each [compatibility guarantee] binds only the [interface] or [package] part
                         that declares it; rapidly evolving parts without consumers may change
                         freely, stable parts may freeze independently, and no whole-language freeze
                         or default stability obligation follows
    consumer growth      adding an ordinary consumer-facing [item] is usually compatible under a
                         [compatibility guarantee], subject to naming and inherited-member
                         conflicts; removing or renaming an existing [item], or changing its
                         signature or promise, may break consumers or realizations on either side
                         and requires compatibility review
    provider growth      adding a required obligation to a provider [interface] breaks its existing
                         realizations under a [compatibility guarantee]; such growth instead uses a
                         separate optional provider capability under
                         [workflow.profile.provider capabilities], which may include its base only
                         through same-kind [interface] inclusion under [semantics.design.includable]
                         and is explicitly discovered by consumers, and no default member makes a
                         newly required obligation compatible
    native refinements   a [native refinement] adds its source, binary, link-time or runtime rules
                         to [consumer growth], [provider growth] and the other common semantic
                         rules; it neither substitutes binary compatibility for semantic
                         compatibility nor weakens a common guarantee
```
