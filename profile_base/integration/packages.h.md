+++
kind = "provider"
prelude = []
+++
Ecosystem-owned publication and [foundation.dependency] evidence: [package identity], [version] and [dependency mapping], exact [selected state] with optional [lock evidence], public [exposure]s and [public unit]s, and [dependency authorization] for closed change.

## Structure

```
  package identity  the stable ecosystem-owned [foundation.identity] of a [foundation.package],
                    independent of its hosting or storage location
  version           the ecosystem-owned state identifier under which a [foundation.package] is
                    published and selected under its [package identity]
  dependency mapping  the identification of each [foundation.dependency] declared by a
                      [foundation.package], with its ecosystem-owned requirement and target
                      [package identity]
  selected state    the exact state selected for a [foundation.package] or [foundation.dependency],
                    evidenced by an immutable registry [version], source revision, vendored state,
                    content digest or equivalent ecosystem evidence rather than a requirement or
                    selector alone
  lock evidence     optional evidence from the ecosystem's own lock or equivalent record supporting
                    a [selected state], without replacing the native resolver's authority
  exposure          an externally visible association of a name or path with a whole
                    [foundation.interface] of a [foundation.package], identifying that
                    [foundation.interface] rather than copying it
  public unit       an identified [foundation.unit] supplied through an [exposure] for reading a
                    public surface, with its exact content and locator under the [selected state];
                    it need not be a file
  dependency authorization  the [dependency mapping] evidence authorizing a [foundation.package]'s
                            [foundation.reference]s to land on another [foundation.package]'s
                            [exposure]s and [public unit]s; neither an [exposure] nor a
                            [selected state] alone grants that authorization
```

## Rules

```
  requires:
    ecosystem authority  [package identity], [version], [dependency mapping] and [selected state]
                         retain the native manifests', registries' and resolvers' authority, with no
                         duplicate [foundation.package] metadata authority or universal Quoll
                         resolver imposed
    exact selection      every selected [foundation.package] and [foundation.dependency] has a
                         [selected state] exact enough to reconstruct the reviewed
                         [foundation.dependency] state; the evidence form follows the ecosystem and
                         absence of a lock never makes exactness optional
    lock neutrality      where the ecosystem supplies [lock evidence], it records its support for
                         [selected state]; no lock or particular lock format is required where the
                         ecosystem supplies other exact evidence
    surface evidence     the provider supplies every [exposure] and [public unit] needed to read the
                         selected [foundation.package]'s public surface exactly; every [public unit]
                         has [foundation.identity], exact content and a locator traceable to its
                         [foundation.package]'s [selected state]
    authorized crossing  every [foundation.reference] crossing a [foundation.package] boundary has
                         [dependency authorization] through a declared [foundation.dependency] and
                         lands only on what the target [exposure] and [public unit] make available;
                         public visibility alone does not create that authorization
```
