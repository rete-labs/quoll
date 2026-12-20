+++
prelude = ["interface", "uses"]
implements = ["default"]
+++
## Rules

```
  own surface        the root's [semantics.design.default interface] includes no part's
                     [interface]

  semantics reference inputs   [semantics.reference] [uses] [profile_base.foundation],
                               [profile_base.integration.references], [profile_full.design],
                               [profile_full.intent], [profile_full.naming],
                               [profile_full.publication] and [profile_full.composition] alone
  semantics design inputs      [semantics.design] [uses] [profile_base.foundation],
                               [profile_base.integration.structure],
                               [profile_base.integration.packages], [profile_full.design],
                               [profile_full.composition] and [semantics.reference] alone
  semantics decisions inputs   [semantics.decisions] [uses] [profile_base.foundation],
                               [profile_base.integration.references], [profile_full.intent],
                               [profile_full.design], [profile_full.publication],
                               [profile_full.composition], [semantics.reference] and
                               [semantics.design] alone
  semantics graph inputs       [semantics.graph] [uses] [profile_base.foundation],
                               [profile_base.integration.references],
                               [profile_base.integration.packages],
                               [profile_base.integration.finding], [profile_full.design],
                               [profile_full.naming], [profile_full.publication],
                               [profile_full.composition], [semantics.reference],
                               [semantics.design] and [semantics.decisions] alone
  semantics rich inputs        [semantics.rich] [uses] [profile_base.foundation],
                               [profile_base.integration.structure], [profile_full.design],
                               [profile_full.intent], [semantics.design] and [semantics.decisions]
                               alone
  workflow profile inputs      [workflow.profile] [uses] all three base provider [interface]s,
                               [profile_base.foundation], all five full provider [interface]s and
                               the five language semantics [interface]s alone
  workflow generation inputs   [workflow.generation] [uses] [profile_base.foundation],
                               [profile_base.integration.references],
                               [profile_base.integration.finding], [profile_full.design],
                               [profile_full.composition], the five language semantics [interface]s,
                               [workflow.profile] and [workflow.composition] alone
  workflow evolution inputs    [workflow.evolution] [uses] [semantics.design], [semantics.graph]
                               and [workflow.profile] alone
  workflow composition inputs  [workflow.composition] [uses] all three base provider [interface]s,
                               [profile_base.foundation], [profile_base.integration.finding],
                               [profile_full.design], [profile_full.composition],
                               [profile_full.publication], the five language semantics [interface]s
                               and [workflow.profile] alone
  principles inputs  [principles] [uses] [profile_base.foundation], [profile_full.composition],
                     the five language semantics [interface]s, [workflow.profile],
                     [workflow.generation] and [workflow.evolution] alone

  implements [default]:
    formal  have an agent read every statement as it is written or changed, revising it until the
            agent can follow it and can check each rule or weigh it as a judgement, while keeping
            the statement in natural language
```
