+++
kind = "provider"
prelude = []
+++
Representation-neutral publication and workspace-level evidence: [release evidence], [selector evidence], [source evidence] and [distribution evidence] over each base [profile_base.integration.packages.package identity] and its exact [profile_base.integration.packages.selected state], plus [workspace evidence], [membership evidence], independent [workspace edition]s, optional [workspace entries] and [coordinated publication], without imposing a workspace representation or consumer publication meaning.

## Structure

```
  release evidence   a discovered release declaration for a
                     [profile_base.integration.packages.package identity], preserving its
                     [profile_base.integration.packages.version], exact
                     [profile_base.integration.packages.selected state], concrete form, place and
                     source attachments
  selector evidence  a discovered requirement or selector declaration, preserving its target
                     [profile_base.integration.packages.package identity], spelling, place and
                     requested state without treating the selector as an exact
                     [profile_base.integration.packages.selected state]
  source evidence    the declared source location and revision evidence for a package or release,
                     kept distinct from its [profile_base.integration.packages.package identity] and
                     preserving exact content or revision identifiers where supplied
  distribution evidence    the declared means and integrity evidence by which exact package content
                           is delivered, preserving content digests, locations and distribution
                           declarations without replacing
                           [profile_base.integration.packages.selected state] or requiring a lock
  workspace evidence       a discovered workspace declaration in a
                           [profile_base.foundation.artifact], preserving its opaque identity,
                           concrete form, place and attached declarations without making the
                           workspace a [profile_base.foundation.package]
  membership evidence      the association of a [workspace evidence] with each member
                           [profile_base.integration.packages.package identity] and its declared
                           location, preserving independent member declarations and exact membership
                           evidence
  workspace edition  the edition declaration applying to a [workspace evidence]'s own artifacts,
                     carrying its opaque identity independently of every member's edition
  workspace entries  the optional [profile_full.intent.entry occurrence]s attached directly to a
                     [workspace evidence], preserving [profile_full.intent.entry identity], fields,
                     references and place without attaching them to a member module's sight
  coordinated publication  the declared shared-version and coordinated-release relations among
                           [membership evidence] and [release evidence], preserving publication
                           order declarations without treating the workspace as a published
                           [profile_base.foundation.package]
```

## Rules

```
  requires:
    publication authority     release, selector, source, distribution and workspace declarations
                              retain their ecosystem owners, with base
                              [profile_base.integration.packages.package identity],
                              [profile_base.integration.packages.version],
                              [profile_base.integration.packages.dependency mapping] and
                              [profile_base.integration.packages.selected state] supplying the
                              common evidence; this provider adds no metadata mirror or resolver
                              authority
    release exactness     every [release evidence] joins
                          [profile_base.integration.packages.package identity], base
                          [profile_base.integration.packages.version] and exact
                          [profile_base.integration.packages.selected state]; a [selector evidence]
                          alone never supplies an exact release
    source and integrity  every [source evidence] keeps location distinct from
                          [profile_base.integration.packages.package identity], and
                          [distribution evidence] carries exact content and integrity evidence where
                          supplied; base [profile_base.integration.packages.lock evidence] remains
                          optional and never replaces exact selection
    membership completeness   every member of a [workspace evidence] yields [membership evidence]
                              and every member's independent edition declaration is preserved, with
                              no member inheriting the [workspace edition] and no unlisted member
                              invented from storage alone
    workspace entry evidence  every supplied workspace entry yields
                              [profile_full.intent.entry occurrence] evidence attached through
                              [workspace entries], preserving entry fields and references while
                              giving no member module ownership or sight over it
    coordination evidence     every [coordinated publication] preserves shared-version and
                              coordinated-release declarations and their stated dependency order,
                              without making the [workspace evidence] a
                              [profile_base.foundation.package] or inferring an undeclared release
                              relation
    workspace uncertainty     unsupported, ambiguous or incomplete workspace, membership, edition,
                              entry or coordination uncertainty yields a
                              [profile_base.integration.references.uncertain finding] naming the
                              affected declaration and unsupported representation scope
  open:
    noncanonical workspace form  the concrete representation and resolver of a noncanonical
                                 workspace wait for a future profile and are not designed
```
