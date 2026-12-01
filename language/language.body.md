+++
prelude = ["interface", "uses"]
implements = ["default"]
+++
## Rules

```
  ensures:
    own surface          the root's [semantics.design.default interface] includes no part's
                         [interface]

    semantics reference inputs  [semantics.reference] [uses] [profile_base.foundation],
                                [profile_base.integration.references], [profile_full.references] and
                                [profile_full.design] alone
    semantics design inputs     [semantics.design] [uses] [profile_base.foundation],
                                [profile_base.integration.structure], [profile_full.design],
                                [profile_full.composition] and [semantics.reference] alone
    semantics decisions inputs  [semantics.decisions] [uses] [profile_base.foundation],
                                [profile_base.integration.references], [profile_full.intent],
                                [semantics.reference] and [semantics.design] alone
    semantics graph inputs      [semantics.graph] [uses] [profile_base.foundation],
                                [profile_base.integration.references],
                                [profile_base.integration.packages], [profile_full.references],
                                [profile_full.publication], [semantics.reference],
                                [semantics.design] and [semantics.decisions] alone
    semantics rich inputs       [semantics.rich] [uses] [profile_base.foundation],
                                [profile_base.integration.structure], [profile_full.design],
                                [profile_full.intent], [semantics.design] and [semantics.decisions]
                                alone
    workflow profile inputs     [workflow.profile] [uses] all three base provider [interface]s,
                                [profile_base.foundation], all five full provider [interface]s and
                                the five language semantics [interface]s alone
    workflow generation inputs  [workflow.generation] [uses] [profile_base.foundation],
                                [profile_base.integration.references],
                                [profile_base.integration.packages], [profile_full.composition], the
                                five language semantics [interface]s, [workflow.profile] and
                                [workflow.composition] alone
    workflow evolution inputs   [workflow.evolution] [uses] [semantics.design], [semantics.graph]
                                and [workflow.profile] alone
    workflow composition inputs  [workflow.composition] [uses] all three base provider [interface]s,
                                 [profile_base.foundation], [profile_full.composition],
                                 [profile_full.references], the five language semantics [interface]s
                                 and [workflow.profile] alone
    principles inputs           [principles] [uses] the five language semantics [interface]s,
                                [workflow.profile], [workflow.generation] and [workflow.evolution]
                                alone
```
