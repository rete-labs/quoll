+++
kind = "provider"
prelude = []
+++
Representation-neutral exact-state evidence for [foundation.package]s.

## Structure

```
  identity  the ecosystem-owned Package URL of a [foundation.package]
  version   the ecosystem-owned identifier under which an [identity] is published and selected
  state     the [foundation.artifact]s selected for an [identity], each exact, evidenced by an
            immutable registry [version], source revision, vendored state, content digest or
            equivalent ecosystem evidence
  selector  the ecosystem-owned [foundation.reference] that designates a [foundation.package] by a
            requirement rather than by an exact selection; it fixes no [state] by itself, and the
            ecosystem's own rules interpret it
  profile version    the [foundation.identity] and version of the profile that supplies a result,
                     covering whatever it takes to run
  uncertain package  an [finding.uncertain] that an [identity], [version], [state] or
                     [profile version] is not established; that a [selector] selects no
                     [foundation.package] or that the exact [foundation.reference] for its selection
                     is not established, its candidates the [foundation.package]s it may select; or
                     that the [foundation.dependency]s of a [foundation.package] or the
                     [foundation.reference] designating one of them is not established
```

## Flow

```
  select package  return the [foundation.reference] that designates exactly the [foundation.package]
                  the requested [selector] selects under its ecosystem's own rules, with the
                  [profile version] that produced it, or an [uncertain package]
  map package     return the [identity], [version], [state] and [foundation.dependency]s of the
                  [foundation.package] the requested [foundation.reference] designates exactly, each
                  [foundation.dependency] with the [foundation.reference] that designates it, with
                  the [profile version] that produced it, or an [uncertain package]
```
