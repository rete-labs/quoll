+++
kind = "consumer"
implementation = "self"
prelude = ["package", "module", "interface", "item", "decision", "uses"]
+++
What every [semantics.decisions.module tree] keeps across its history and its writers, and what review judges of it, for whoever writes one, person or agent, and for any tool or reviewer that checks one: [information hiding], the root, read on a [semantics.decisions.module tree]'s relations, each reading a rule, whose breach is a fact about it, or a judgement, whose breach is an opinion, naming the [sign] that points review at a candidate; and beside them, rules and judgements of its [item]s and [decision]s, and of how its writers take and record their choices.

## Structure

```
  information hiding  the root of every principle here: a [module]'s [interface]s say only what
                      others need of it, so that its users may stay clueless about all they leave
                      unsaid, and the edits by which a [semantics.decisions.module tree] evolves
                      stay closed

  sign                what review reads off a [semantics.decisions.module tree] and its history, as
                      which of its [item]s change together, that points it at a candidate breach of
                      a rule whose breach is an opinion, a judgement, rather than a fact: itself no
                      breach; where a judgement names none, or the history a [sign] reads is not yet
                      written, review judges without one
```

## Rules

```
  ensures:
    applicability         a [workflow.profile.semantic profile] attaches each principle here by its
                          selected [workflow.profile.layer]s and the workflow whose terms it uses,
                          their composition where it uses several, rather than by its
                          representation; each applicable principle keeps one statement across
                          [workflow.profile.semantic profile]s, whose
                          [workflow.profile.profile fidelity] declares each applicable guarantee,
                          with additional principles owned by a
                          [workflow.profile.representation profile]; neither applicability nor a
                          guarantee class decides whether a principle is required or recommended, or
                          whether checking it is mechanical

    terms only             these [item]s speak of a [semantics.decisions.module tree] in the
                           language's consumer semantic terms alone: its [module]s, [interface]s,
                           [item]s, [decision]s and its history, never of how it is written or
                           stored, nor of who writes it or how review is run
  requires:
    single responsibility  [information hiding] read on what changes together: a [module] answers to
                           one reason to change, what changes together for one reason standing
                           together and what changes for different reasons apart; a judgement, its
                           [sign] co-change: [item]s that change together across [module]s, or apart
                           within one
    open closed            [information hiding] read on how change arrives: a feature arrives as
                           what is added, a new [module], as one implementing an [interface] already
                           stated or one keeping a requirement the root takes on, rather than as
                           edits across [module]s already standing, and an [interface] grows by
                           gaining [item]s; a judgement, its [sign] one feature's change touching
                           many [module]s
    substitution           [information hiding] read on implementing: a [module] or consumer
                           [interface] implementing a [semantics.rich.full interface] states nothing
                           against it, requiring of its users and of the world no more than the
                           [semantics.rich.full interface] requires, and ensuring no less than it
                           ensures, so that any implementation keeping it may stand in for another;
                           a breach is found over the whole [semantics.design.body] or realizing
                           [interface], no [semantics.design.pair] proving it kept, by review and,
                           once they are designed, by the [workflow.generation.tests]
    interface segregation  [information hiding] read on what users rely on: an [interface] serves
                           one group of users, and one whose users rest on disjoint parts of it is
                           split; a judgement, its [sign] disjoint use: [module]s whose
                           [semantics.reference.reference]s land on disjoint parts of one
                           [interface]
    dependency inversion   [information hiding] read on which way resting points: policy rests on no
                           mechanism, and the [interface]s most rested on are those stating least of
                           any mechanism and change least, so that what changes often rests on what
                           changes seldom; between an [interface] and what implements it or [uses]
                           it, the way resting points is [semantics.design.independent]'s rule, and
                           any stability promise is [workflow.evolution.compatibility guarantee]'s
                           to state; the rest a judgement, its [sign] churn: a [module] resting on
                           an [interface] that changes more often than the [module] itself
    no cycle               [information hiding] read on where cycles form: no [interface] rests on
                           itself, one resting on each [interface] it includes, on each its
                           [semantics.reference.reference]s land on, or on an [item] of, and on all
                           that each of those rests on, so that an edit to an [interface] reaches
                           what rests on it along paths that end
    link locality          [information hiding] read on how [item]s refer: a
                           [semantics.reference.reference] goes from the less stable toward the more
                           stable; [semantics.design.independent] keeps an [interface] from resting
                           on implementations or users, [semantics.design.sight] bounds what a
                           context may name, and between [interface]s it is [dependency inversion]'s

    bounded reading      [information hiding] read on what a writer reads:
                         [workflow.profile.bounded inputs] binds whatever representation holds the
                         [module], while native visibility bounds compiled dependents rather than an
                         agent able to read beyond it; a [workflow.profile.semantic profile] relying
                         on native visibility and review alone claims no full enforcement, and
                         [workflow.profile.profile fidelity] states how completely this bound is
                         kept
    session fit            a [module] fits one agent's session: one holding its
                           [semantics.design.body], its [decision]s, the [interface]s it provides
                           and implements, those it [uses] and those its parts provide, never their
                           [semantics.design.body]s, can do the work the [module] needs, as
                           reviewing, implementing or amending it, the root fitting as a leaf does;
                           a judgement, its [sign] that work outgrowing one session, which points
                           review at splitting the [module]
    several faces          a [module] providing several [interface]s is better with no
                           [semantics.design.default interface] among them; a judgement
    needed pairs           a [semantics.design.body] [semantics.design.pair]s an [item] of an
                           [interface] its [module] implements only where how it is kept needs
                           saying beyond the [semantics.design.body]'s other [item]s; a judgement

    acyclic definitions    no [item] rests on itself through the [item]s its
                           [semantics.reference.reference]s land on and theirs in turn, but by
                           naming itself, as a tree's node holds nodes, so that some order of
                           reading meets each [item] after all it rests on: a relation between two
                           [item]s is stated by one of them, and a family of [item]s by naming its
                           members, none of which names it; neither a [semantics.rich.view]'s
                           written [item] order nor its blank lines state a relation: the order may
                           group what a reader needs together rather than putting each definition
                           before its uses, and blank lines separate visual groups alone
    no restating           no statement restates what an [item] states: it
                           [semantics.reference.reference]s the [item], and may build on an [item]
                           through a [semantics.reference.reference] to it, a [decision]'s own
                           statement aside; a [decision] holds only what its
                           [semantics.decisions.field]s hold, Stated by among them; what holds of a
                           [semantics.decisions.module tree], across [item]s or within one, is an
                           [item]'s to state, never a [decision]'s alone; and no two [decision]s
                           state one choice
    own scope              each lead, [item] statement and [decision] statement states its own
                           subject positively: its meaning, promise or obligation, with the
                           relationships and prohibitions that bound that subject, rather than
                           inventories of its current environment or concerns owned elsewhere; an
                           unresolved matter stays stated as such, and each [decision] field serves
                           its own purpose
    edition terms          where a [package] names a [semantics.graph.edition], no statement
                           restates what that [semantics.graph.edition] states: the [package] writes
                           in that [semantics.graph.edition]'s terms
    stated items           every [item] is named under Stated by of some [decision], or is a plain
                           definition needing none; a judgement, its [sign] an [item] that no Stated
                           by names

    lifetime               a [decision]'s ID is fixed when it is first written, and no other
                           [decision] of its [semantics.decisions.module tree] ever bears it; until
                           it is committed to its [semantics.decisions.module tree]'s history it may
                           be withdrawn, leaving nothing in its place, and once committed it is
                           never withdrawn, only superseded or moved; a superseded one keeps only
                           its ID and Superseded by pointer, its former prose left to its history
                           and its former choice among its successor's Rejected options; one moving
                           to another [module] leaves its own, committed or not, for a successor
                           there, as [semantics.decisions.field]'s Formerly has it
    labels kept            an agent writing a [semantics.decisions.module tree] keeps every
                           [semantics.rich.label] people gave an [item] or a [decision], and gives
                           none of its own
    english                a [semantics.decisions.module tree] is better stated in English, the
                           language's own words being English, though it may be stated in any
                           natural language, or several; a judgement
    unstated choices       whoever writes a [semantics.decisions.module tree]'s [item]s and
                           [decision]s decides what those it writes from leave unstated, within all
                           they state, recording each choice it so takes alone as a [decision] under
                           Taken by, for people to review
    answerable             a writer takes no choice that some answer to a
                           [semantics.rich.open question] would force undone: where one choice keeps
                           every answer possible it takes that one, and where none does it decides
                           provisionally, recording its [decision] under Taken by and naming under
                           Revisit the [semantics.rich.open question] it rests on, so that answering
                           the question finds every [decision] resting on it; whether a choice keeps
                           every answer possible is review's to judge, the rule otherwise a fact
    body depth             a [semantics.design.body] says, of how its [module] keeps the
                           [semantics.rich.full interface]s it implements, all later
                           [workflow.generation.generation activity] of its implementation must not
                           change: whatever anyone outside the [module] would notice came out
                           otherwise, what it leaves for a later run or [semantics.graph.release] to
                           read among it; the implementation decides alone what later
                           [workflow.generation.generation activity] may change unnoticed, as its
                           data structures, algorithms, libraries and idioms, with
                           [workflow.generation.single authority] fixing what a
                           [workflow.generation.target] owns among those choices; whether anyone
                           would notice is review's to judge, the rule otherwise a fact
    reported questions     a writer meeting a question that what it writes from leaves open, and
                           that would be noticed outside what it writes, reports it against what
                           left it open and settles it provisionally until that answers it: a
                           [semantics.design.body]'s writer, meeting one that users would notice
                           through a [semantics.rich.full interface], against it, recording its
                           choice as a [decision] under Taken by, naming under Revisit the question
                           it reported; and a writer of an implementation, meeting one its
                           [semantics.design.body] should have settled, against the
                           [semantics.design.body], recording no choice for it in the
                           [semantics.decisions.module tree]; whether a question would be noticed is
                           review's to judge, the rule otherwise a fact

    closed change          a writer changing what an [item] states, or a [semantics.design.unit]'s
                           own statement or structure, its lead, identity, ownership, provided or
                           attached structure, [semantics.design.implementation] or
                           [semantics.graph.exposure] changing, or an [item] or sub-unit being
                           added, removed or moved, revisits each place where a
                           [semantics.reference.reference] landing on that [item] or
                           [semantics.design.unit] stands, each [semantics.design.pair] whose half a
                           changed [item] is, each [module] or consumer [interface] implementing a
                           changed [interface] or one that holds a changed [item], as its own or by
                           inclusion, and each [workflow.generation.target] [semantics.design.unit]
                           whose [workflow.generation.provenance] maps a changed
                           [workflow.generation.source] [semantics.design.unit] or one holding a
                           changed [item]: the union of current dependents across
                           [workflow.generation.source] and [workflow.generation.target]
                           [semantics.design.unit]s in every representation, whether what it
                           revisits restated the changed [item] or [semantics.design.unit] or only
                           relied on it, and amends each that no longer holds, revisiting in turn
                           those of each amended [item] or [semantics.design.unit], until a round
                           amends nothing; an existing [item]'s statement changing is not by itself
                           a change to its [semantics.design.unit]'s own statement or structure, and
                           enters unit-level review only where it changes that
                           [semantics.design.unit]'s own contract or structure; a
                           [workflow.generation.derived view] adds proposal-local dependents for its
                           proposal's closure alone, never another current graph; where a
                           [workflow.profile.semantic profile] supplies these relations
                           mechanically, finding every such place is mechanical; where its mappings
                           are inferred or partial, each inferred or unresolved dependent is an
                           explicit review obligation and a finding of uncertainty, never silent
                           success; and where discovery of a [semantics.design.unit] change,
                           [semantics.reference.reference], [semantics.design.pair], implementing
                           relation or [workflow.generation.provenance] is unsupported, the
                           unresolved scope is an explicit review obligation and a finding of
                           uncertainty, never silent success, with no claim of mechanical or
                           complete closure; whether one still holds is review's to judge, the rule
                           otherwise a fact

    present futures        a future a [semantics.decisions.module tree] is shaped for, an undecided
                           one aside, which is a [semantics.rich.open question], stands as a present
                           [item], most often a rule its [module] ensures, its reason the future, in
                           the [decision] that keeps it
    futures restrained     a future stands as [present futures] has it only where its arrival, left
                           unwritten, would change or remove what stands rather than add to it; a
                           judgement
```
