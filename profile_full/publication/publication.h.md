+++
kind = "provider"
prelude = []
+++
Representation-neutral publication, edition and workspace-level evidence.

## Structure

```
  source locator       the ecosystem-owned [profile_base.foundation.reference] that designates one
                       selection of a [profile_base.foundation.package] by where it is found and at
                       which revision, preserving its exact content or revision identifiers where
                       supplied; the [profile_base.integration.packages.selector] says which package
                       is wanted and the [source locator] says where it is found, and the
                       [source locator] changes when hosting moves while the package's
                       [profile_base.integration.packages.identity] does not
  exposure  a discovered declared association of a name or path with a whole
            [profile_full.design.interface] of a [profile_base.foundation.package], identifying
            that [profile_full.design.interface] and carrying its exact content and place under the
            [profile_base.integration.packages.state]
  dependency authorization  the evidence authorizing a [profile_base.foundation.package]'s
                            [profile_base.foundation.reference]s to land on another
                            [profile_base.foundation.package]'s [exposure]s, read from
                            [profile_base.integration.packages.map package] for the package and, for
                            each declared [profile_base.foundation.dependency] whose designating
                            [profile_base.foundation.reference] is a
                            [profile_base.integration.packages.selector], from
                            [profile_base.integration.packages.select package] for that reference
                            and then [profile_base.integration.packages.map package] for the exact
                            reference it returns; where the designating reference already
                            designates its package exactly, directly from
                            [profile_base.integration.packages.map package]; in either case the
                            target's [profile_base.integration.packages.identity] and
                            [profile_base.integration.packages.state] supply the target evidence

  release evidence     a discovered declaration that one [profile_base.foundation.package] is
                       published at one [profile_base.integration.packages.version] under its
                       ecosystem's own mechanics, preserving its
                       [profile_base.integration.packages.identity],
                       [profile_base.integration.packages.version], exact
                       [profile_base.integration.packages.state], concrete form, place and source
                       attachments
  distribution evidence     the declared means and integrity evidence by which a
                            [profile_base.foundation.package]'s content is delivered under its
                            ecosystem's own publication and integrity rules, preserving content
                            digests, locations and distribution declarations without replacing
                            [profile_base.integration.packages.state]
  edition identity     the exact identity of the language edition named for a
                       [profile_base.foundation.package]'s or a
                       [profile_base.foundation.workspace]'s own artifacts, joined to that edition's
                       [profile_base.integration.packages.identity] and
                       [profile_base.integration.packages.state] rather than to a [source locator]
                       or [profile_base.integration.packages.selector] alone
  workspace evidence   a discovered [profile_base.foundation.workspace] declaration in a
                       [profile_base.foundation.artifact], preserving its concrete form, place and
                       attached declarations
  membership evidence  the association of a [workspace evidence] with each member
                       [profile_base.integration.packages.identity] and its declared location,
                       preserving independent member declarations and exact evidence of membership
```

## Rules

```
  publication declaration coverage  in the [profile_base.foundation.artifact]s the caller supplies,
                                    every source declaration yields a [source locator], every
                                    release declaration yields [release evidence] and every
                                    distribution declaration yields [distribution evidence]; any
                                    source, release or distribution declaration whose required
                                    evidence is not established yields
                                    [profile_base.integration.finding.uncertain] naming the affected
                                    declaration and open evidence
  surface exactness       in the [profile_base.foundation.artifact]s the caller supplies, every
                          [exposure] declaration yields an [exposure]; every supplied [exposure]
                          identifies its target and has [profile_base.foundation.identity]; only
                          root-reachable [exposure]s form that surface, while missing, ambiguous,
                          partial or unsupported reading yields a
                          [profile_base.integration.finding.uncertain] naming the affected scope and
                          no claim of a complete public surface
  authorized crossing     every [profile_base.foundation.reference] crossing a
                          [profile_base.foundation.package] boundary has [dependency authorization]
                          through a declared [profile_base.foundation.dependency] and lands only on
                          what a root-reachable target [exposure] makes available; a crossing
                          reference whose target or dependency no means establishes yields a
                          [profile_base.integration.finding.uncertain] naming the reference
  edition exactness       every [profile_base.foundation.package] or
                          [profile_base.foundation.workspace] edition declaration in the
                          [profile_base.foundation.artifact]s the caller supplies yields an
                          [edition identity]; every [edition identity] joins its named edition to
                          base [profile_base.integration.packages.state] exact enough to recover the
                          prelude names of that edition's own
                          [profile_base.foundation.artifact]s, with no edition inherited between
                          independent package or workspace declarations; an edition whose state no
                          means establishes yields a
                          [profile_base.integration.packages.uncertain package]
  workspace completeness  every [profile_base.foundation.workspace] declaration in the
                          [profile_base.foundation.artifact]s the caller supplies yields
                          [workspace evidence]; every declared member of a [workspace evidence]
                          yields [membership evidence], no member is invented from storage alone,
                          and a workspace, membership or edition declaration that no means
                          establishes yields a [profile_base.integration.finding.uncertain] naming
                          the affected declaration and the unsupported representation scope
```
