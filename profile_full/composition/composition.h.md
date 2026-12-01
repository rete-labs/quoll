+++
kind = "provider"
prelude = []
+++
Representation-neutral composition evidence: [profile declaration], [capability selection] and declared [mapping fidelity], [assembly declaration], [target declaration], [realization record] and [trace occurrence] evidence, and [overlay marker] and [overlay declaration] discovery for generation and mixed-profile consumers, with profile discovery and concrete realization forms left open.

## Structure

```
  profile declaration  a discovered declaration of a profile in a
                       [profile_base.foundation.artifact], preserving its supplied profile identity,
                       [profile_full.references.edition identity], concrete form, place and attached
                       unit without inferring identity from location or syntax
  capability selection  the declared selection of a provider implementation and the capabilities it
                        supplies for an actual artifact operation, preserving the selected identity,
                        capability declarations and operation context; a contract reference alone
                        declares no selection
  mapping fidelity     the declared quality of profile, realization or overlay mappings: mechanical,
                       agent-inferred and reviewed, partial or unsupported, with every affected
                       scope and gap identified
  assembly declaration  a discovered declaration of an assembly in a
                        [profile_base.foundation.artifact], preserving its supplied identity, exact
                        source state, place and attached unit without assigning generation authority
                        or concrete assembly syntax
  target declaration   a discovered derived-target declaration, preserving its supplied target
                       identity, exact state, place and attachment without assigning source
                       authority or target semantics
  realization record   a discovered record joining an [assembly declaration], [target declaration]
                       or other source declaration to realized units, preserving exact states and
                       actual source-to-unit mappings without inferring conformance
  trace occurrence     a discovered trace attachment to a [realization record], preserving its role
                       spelling, place and [profile_base.integration.references.occurrence] evidence
                       without creating an undeclared dependency
  overlay marker       a discovered settled marker for an overlay in a
                       [profile_base.foundation.artifact], preserving its concrete spelling, place
                       and attached unit without imposing canonical metadata on another profile
  overlay declaration  the declarations carried by an [overlay marker], preserving supplied
                       [profile declaration], [profile_full.references.edition identity] and
                       co-located-unit attachments without replacing native authority
```

## Rules

```
  requires:
    declaration evidence  every supplied profile, edition and capability declaration is attached to
                          its [profile_base.foundation.artifact], place and unit under
                          [profile_base.integration.structure.attachment]; no profile or declaration
                          identity is inferred from location or syntax alone
    selection evidence    every [capability selection] identifies the selected implementation and
                          supplied capabilities needed by an actual artifact operation, with missing
                          selection or capability made explicit; referring to a provider contract
                          requires no selection
    fidelity evidence     every profile, realization and overlay mapping declares
                          [mapping fidelity], including mechanical, agent-inferred and reviewed,
                          partial or unsupported quality and every gap; fidelity excuses no required
                          evidence
    realization attachment  every [assembly declaration], [target declaration], [realization record]
                            and [trace occurrence] preserves its artifact, place and attached-unit
                            evidence under [profile_base.integration.structure.attachment],
                            including declarations whose concrete carrier is unsupported
    realization exactness   every [realization record] preserves exact source and target states and
                            actual source-to-unit mappings; no source authority, target authority or
                            semantic conformance is inferred from a mapping alone
    trace evidence          every [trace occurrence] preserves its declared role and base
                            [profile_base.integration.references.occurrence] evidence, with no
                            undeclared [profile_base.foundation.dependency] created by a trace
                            attachment
    unsupported realization evidence  an open or unsupported assembly, target, realization or trace
                                      carrier yields a
                                      [profile_base.integration.references.uncertain finding] rather
                                      than a fabricated declaration, map or trace
    overlay presence        every settled [overlay marker] in declared scope yields an
                            [overlay marker] with exact spelling and attachment; no canonical
                            metadata, storage or inheritance rule is imposed on its native carrier
    overlay declarations    every [overlay declaration] preserves supplied profile, edition and
                            co-located-unit attachments, with no replacement of native declaration
                            authority and no concrete schema invented where one is absent
    overlay uncertainty     unsupported, ambiguous or incomplete [overlay marker]s, declarations or
                            schema evidence yield a
                            [profile_base.integration.references.uncertain finding] naming the open
                            carrier and affected unit
  open:
    profile discovery form  concrete profile identity, discovery and per-unit selection wait for the
                            first consumer needing them; no discovery relation or schema is stated
                            here
```
