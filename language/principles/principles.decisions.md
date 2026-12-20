+++
prelude = ["workspace", "package", "module", "interface", "item", "decision", "uses"]
+++
**PRINC-1. State what every [semantics.decisions.module tree] keeps, and what review judges of it, in the language's consumer semantic terms alone, leaving who writes it and how review is run to a doctrine of their own.**
*Stated by* [terms only].
*Because* these rules then hold whatever form a [semantics.decisions.module tree]'s writing takes, as what it means does, and change only when what a [semantics.decisions.module tree] keeps changes.
*Because* who writes a [semantics.decisions.module tree], doing what, over which rounds and from which prompts, and where a report goes, change with how its writers work together, while what each of them keeps does not.
*Accepting* that a rule here says what a writer does, never who that writer is.
*Rejected* rules spoken of files and text, which move with every change of storage; who does what among the writers, their rounds, their prompts and where a report goes, stated here, a practice of their own; who answers a report against the root's [interface]s, people alone or an agent too, stated here, which is who writes; how a [package] is published and versioned, how its code is generated, how rules are checked, comments, and [decision]s binding several [module]s, each designed here ahead of its own design.

**PRINC-2. Hold every principle a [semantics.decisions.module tree] keeps as [information hiding] read on one of its relations, each a rule whose breach is a fact or a judgement naming its [sign].**
*Stated by* [information hiding], [sign], [single responsibility], [open closed], [substitution], [interface segregation], [dependency inversion], [no cycle], [link locality] and [needed pairs].
*Because* one root makes the list derived rather than learnt by heart: each reading is the root on one relation, what changes together, how change arrives, what implements what, what users rely on, which way resting points, where cycles form and how [item]s refer.
*Because* a principle belongs here where it bounds how far a change reaches in a [semantics.decisions.module tree], and reads on [module]s without the baggage it carries for classes.
*Because* the five letters engineers think in coincide at this level with the rules of common closure, common reuse, acyclic dependencies, stable dependencies and stable abstractions: one reason to change with common closure, segregation with common reuse, inversion with stable dependencies and stable abstractions, so one list under the familiar names keeps both vocabularies.
*Because* an agent applies a rule whose breach is a fact, but needs a [sign] to point it at candidates where a breach is an opinion; naming each one's class lets whoever checks and whoever reviews each keep their own part, rather than both reading for everything.
*Because* [link locality] is the one set of these written for statements rather than code, grown against the very erosion this language bounds, and [semantics.design.independent] keeps an [interface] from resting on implementations or users while [semantics.design.sight] bounds what each context may name, leaving which way [interface]s rest on one another to inversion.
*Because* a judgement is a rule its writers keep, so it is written as one, with its class in its own statement, `a judgement` ending the statement or followed by its [sign] being the one mark of it, and its [sign] where one is ratified, where a reader of the rule meets them.
*Because* a judgement no verdict gave a [sign] names none, since a [sign] designed ahead of its verdict would be a choice nobody took.
*Accepting* that a principle stated here is not thereby held: judgements are review's, and a [sign] read off history shows nothing for a [semantics.decisions.module tree] with none, which runs on review alone; and judgements review must judge with nothing pointing it at a candidate.
*Revisit* the way resting points from what implements an [interface] toward it, as a rule beyond [semantics.design.independent], should [item]s gain kinds beside their [semantics.rich.view]s; and the line between what is required and what is recommended, which these rules and judgements mix.
*Rejected* the five letters alone, which say nothing of cycles or of resting toward what changes least, what matters most between [module]s; the rules of closure, reuse, acyclicity and stability alone, which drop the letters engineers think in for rules that coincide with them; [information hiding] alone, its readings derived anew by each reviewer for each task, so that whatever no rule names slips through; none in the language, while applying them to a [semantics.decisions.module tree] is what the language is for; reuse and [semantics.graph.release], what is published together being versioned together, which would collapse the independent [semantics.graph.release] cadences of [package]s reused or maintained together; a judgement marked by a [semantics.rich.label], which binds nothing, or set apart by a mark or a list of its own, syntax no rule needs and a class read away from the rule; a [sign] given now to every judgement, ahead of its verdict; an unsigned restraint kept as a reason in its [decision] alone, which no reader of the rules meets.

**PRINC-3. Read [no cycle] on [interface]s, through what each includes and what its [semantics.reference.reference]s land on.**
*Stated by* [no cycle].
*Because* an edit's reach runs through [interface]s alone where [semantics.design.independent] bars [semantics.reference.reference]s to implementations and users, so a cycle that carries change is one among [interface]s.
*Because* a parent supplying an [interface] to its parts while its [semantics.design.body] rests on theirs is a relation [semantics.design.sight] may admit, which a cycle read among [module]s would forbid.
*Revisit* if review meets a cycle among [module]s that carries change and this misses; and for [package]s resting on one another at head within a [workspace].
*Rejected* a cycle read among [module]s, each resting on whatever provides an [interface] it [uses], which forbids a parent that lends inward and composes its parts.

**PRINC-4. Recommend that a [module] fit one agent's session, a judgement, never part of what a [module] is.**
*Stated by* [session fit] and [information hiding].
*Because* a session can bound a recommendation alone, never what a [module] is.
*Because* fitting is defined by work rather than by a count, so the bound is the same for the root as for a leaf.
*Because* an agent's edit erodes where its reach is not among what it holds.
*Accepting* that a [module] too large for some agent draws a judgement rather than a breach, so a [semantics.decisions.module tree] may hold [module]s some agents cannot work on whole.

**PRINC-5. Recommend that a [module] providing several [interface]s provide no [semantics.design.default interface] among them, a judgement.**
*Stated by* [several faces].
*Because* a name following such a [module]'s name in a local [semantics.reference.reference] then names one of the [interface]s it provides, never calling for a search between an [interface] and an [item] of its [semantics.design.default interface]; a public path instead follows explicit [semantics.graph.exposure]s to a whole-[interface] [profile_base.foundation.target], never a [module] or [item] [profile_base.foundation.target], with no module-first precedence.
*Accepting* that a [module] may gain an [interface] after it has a [semantics.design.default interface], so this recommends and never enforces: one designed from the start with several has none.

**PRINC-6.** *Superseded by* PRINC-25

**PRINC-7. Define [item]s acyclically, each relation between two stated by one of them.**
*Stated by* [acyclic definitions].
*Because* an order of reading then exists in which every term comes before its use, none defined through another defined back through it.
*Because* the reference [semantics.reference.resolved] rule and acyclicity read what [item]s rest on, not the order in which a [semantics.rich.view] writes them, so conceptual reading groups need not put each definition before its uses.
*Because* a shared failure may read best after the normal operations using it, and blank lines may separate such groups for the eye without adding grouping or a relation.
*Because* a relation stated from both sides is stated twice, and the two drift, while an [item] changed touches only those resting on it.
*Because* it binds every part of every [semantics.decisions.module tree] alike, so it stands among the rules every [semantics.decisions.module tree] keeps rather than in one part's.
*Accepting* a family read after its members; a reader meeting a use before its definition; and writer and reviewer discretion over written order and blank-line grouping.
*Rejected* requiring written dependency order, which makes presentation show acyclicity at the cost of conceptual reading groups; semantic subgroups, which add a model entity and relation where blank lines already separate visually; a relation stated from both sides, which leaves two statements to keep equal; the rule stated for one part's [item]s alone, which every other part would state again.

**PRINC-8. Let no statement but a [decision]'s own restate what an [item] states, referencing the [item], and let a [decision] [semantics.reference.reference] the [item]s it decided, what holds of a [semantics.decisions.module tree] being an [item]'s to state.**
*Stated by* [no restating].
*Because* an [item] then states what holds, and a [decision] which [item]s it decided and what no [item] holds, so nothing is said twice and nothing drifts.
*Because* people read the [interface]s and the headings of [decision]s most, and whatever shows a [semantics.decisions.module tree] can show a referenced [item] on demand, so a [decision] read through its heading and the [item]s it names needs nothing restated.
*Because* the language's statements are structured, so a [semantics.reference.reference] serves wherever a statement would be restated, above all word for word, while a restated one drifts unseen from what it copied.
*Because* a [decision] is found and read by its heading, which says what it decided or says nothing.
*Accepting* [decision]s harder to read plain and easier to edit.
*Rejected* a [decision] stating alone what holds of a [semantics.decisions.module tree], which whoever reads its [item]s never meets; one choice stated in part by each of two [decision]s, which leaves whoever takes it again to find both; a claim restated in several [item]s where its readers need it, as the rule first had it for prose, a copy every change to it must find; and two rules of restating, one for [decision]s and one for [item]s, one choice stated by two.

**PRINC-9. Judge every [item] that no [decision] names under Stated by.**
*Stated by* [stated items].
*Because* such an [item] is either a plain definition, needing no [decision], or a choice taken with its reasons kept nowhere, and only a reader tells the two apart.
*Rejected* every [item] named under some Stated by as a rule, which forces [decision]s with nothing to say for plain definitions.

**PRINC-10. Fix a [decision]'s ID when it is first written and never reuse it, letting it be withdrawn only before it is committed, superseded after with only its ID and successor pointer retained, and moved under its successor's Formerly.**
*Stated by* [lifetime].
*Because* a [decision] is cited by records written before it is committed, some of which outlive the work that wrote them, so its ID keeps landing from its first writing on.
*Because* one rule then holds from the first writing on, an ID never reused, the commit adding only that the [decision] may no longer leave.
*Because* a gap in the numbers costs a number and says only that one was used, while what stands holds only what was decided.
*Because* a moved [decision] then binds only the [module] it moved to, while every citation of its former ID still finds it in its successor, and nothing in the [module] it left points an implementer to it.
*Because* Git history retains a superseded [decision]'s former prose, while its successor's Rejected [semantics.decisions.field] preserves the withdrawn choice, so active entries need not mix withdrawn and current statements.
*Accepting* gaps in the numbers, with the trace they leave of [decision]s withdrawn before their commit; a committed [decision] leaving its [module] when it moves, its ID living on in its successor's Formerly; and a small pointer stub for each superseded ID.
*Rejected* IDs renumbered at each commit to close the gaps, which loses every citation a sweep misses; draft IDs taking their numbers at commit, the same sweep under a mark of its own; a withdrawn [decision] kept as a stub, which holds what decided nothing; a moved one leaving a pointer behind, which an implementer of the [module] it left would follow; retaining a superseded [decision]'s full prose beside its pointer, which mixes withdrawn and current choices; and deleting a superseded ID or rewriting its citations, which breaks stable [semantics.reference.reference]s.

**PRINC-11. Let an agent keep the [semantics.rich.label]s people gave and give none of its own.**
*Stated by* [labels kept].
*Because* a [semantics.rich.label] is for people finding what they look for with one search, so it stays where they put it, and its words stay theirs.
*Because* an agent acts on what the language defines, which a [semantics.rich.label] is not, so it has nothing of its own to mark with one.

**PRINC-12. Leave what is unstated to its writer, each choice taken alone recorded under Taken by, and take no choice an answer to a [semantics.rich.open question] would force undone.**
*Stated by* [unstated choices] and [answerable].
*Because* every choice is then visible to review, whoever took it, which tells delegation from drift, while people spend their attention on what they choose to decide.
*Because* what a writer does with a question kept open is then fixed by rule, rather than left to how an agent reads it.
*Because* a question stated marks what people keep for themselves, implying nothing of the rest but that it is the writer's.
*Accepting* more [decision]s, each one reviewable; and a rule that turns, at its edges, on a judgement.
*Rejected* a stop at every gap, where a writer works within what is stated; a choice taken alone left unrecorded, which nobody sees, the drift this keeps out.

**PRINC-13.** *Superseded by* PRINC-23

**PRINC-14.** *Superseded by* PRINC-24

**PRINC-15. Keep a future as a present [item], its reason the future, written only where its arrival would change or remove what stands.**
*Stated by* [present futures] and [futures restrained].
*Because* an agent acts on what holds, so what a future needs is a property required now, the prediction only its reason, held in a [decision] as any reason is.
*Because* the effect then binds where it lands and is checked as every rule is, with nothing to interpret.
*Because* a future that would only add needs nothing written, which keeps them rare.
*Because* whether an arrival would change what stands is a forecast, so the restraint is a judgement, while a future kept as a present [item] is a fact of the [semantics.decisions.module tree].
*Accepting* that a future shows only to whoever reads [decision]s, and that a rule kept for one looks like any other in its [interface], a [semantics.rich.label] marking it for people where they wish.
*Rejected* a section or a list of what may come, away from what each binds; nothing written for any, every one arriving as a change, which is paid for by a rewrite where its arrival would change or remove what stands.

**PRINC-16. Recommend English for every [semantics.decisions.module tree], while letting one be stated in any natural language, or several, a judgement with no [sign].**
*Stated by* [english].
*Because* the language's own words are English, so a [semantics.decisions.module tree] stated in English reads as one text with them.
*Because* English is concise and unambiguous.
*Accepting* [semantics.decisions.module tree]s written in other natural languages, or in several at once.
*Rejected* a rule of one natural language per [semantics.decisions.module tree], which nothing in the language reads or checks.

**PRINC-17.** *Superseded by* PRINC-21

**PRINC-18. Apply one set of shared principle statements by semantic [workflow.profile.layer] and workflow, declare each applicable guarantee, and keep [applicability] distinct from requirement, recommendation and mechanical checkability.**
*Stated by* [applicability].
*Because* these principles speak in consumer semantic terms, so a [workflow.profile.semantic profile]'s selected [workflow.profile.layer]s give their natural scope from the semantics and workflows supplying those terms rather than from an artifact's representation.
*Because* a principle using terms from several [workflow.profile.layer]s applies to their composition, so a statement with terms from one [workflow.profile.layer] carries no obligation from another.
*Because* [workflow.profile.profile fidelity] makes what a [workflow.profile.semantic profile] can discover or enforce visible, keeping an unsupported obligation from becoming a silent pass or a claim of full [workflow.profile.profile fidelity].
*Because* additional principles belong to the [workflow.profile.representation profile] that owns them, leaving the shared statements singular and unweakened while allowing target-specific styles and obligations.
*Accepting* explicit [applicability] and guarantee declarations; partial profiles and review findings; and later organization of required and recommended principles without predetermining it here.
*Rejected* every principle applied to concepts and workflows a profile does not have; independent principle ontologies for different representations; [applicability] inferred from mechanical checkability; and an unsupported obligation ignored or counted as full [workflow.profile.profile fidelity].

**PRINC-19. Bound each generating or reviewing task's reading by need within legal [semantics.design.sight], and declare rather than overstate native [information hiding] enforcement.**
*Stated by* [bounded reading].
*Because* native visibility can constrain compiled dependents but not an agent able to read beyond it, so [information hiding] must govern what enters the writer's work as well as what an [interface] reveals.
*Because* [workflow.profile.bounded inputs] makes legal [semantics.design.sight] an upper bound rather than the required task input, including the exceptional task that needs all of it, without changing any representation's visibility policy.
*Because* [workflow.profile.profile fidelity] lets a basic [workflow.profile.semantic profile] rely on native visibility and review with declared limits, instead of presenting partial enforcement as complete.
*Accepting* bounded extraction and reassembly as advanced, optional [workflow.profile.representation profile] or [workflow.profile.profile adapter] capabilities; procedural enforcement whose limits are explicit, including native visibility and review supplying only declared partial enforcement without those capabilities; different guarantee classes for the same shared principle; and input covering all legal [semantics.design.sight] where the task needs it.
*Rejected* native compiler visibility treated as a complete bound on agent reading; mandatory bounded extraction and reassembly for every profile; unbounded reading presented as full [information hiding] enforcement; and a redesign of [semantics.design.sight] without evidence that its current policy fails.

**PRINC-20. Where a [package] names a [semantics.graph.edition], let no statement restate what that [semantics.graph.edition] states, writing in its terms.**
*Stated by* [edition terms].
*Because* a [package] uses the language to say what it states, the [semantics.graph.edition] it names fixing what its terms mean, so a restatement of what the language defines is a copy of the [semantics.graph.edition] that drifts from it.
*Because* the obligation exists only where a [package] names a [semantics.graph.edition], keeping this graph extension distinct from the general [item] and [decision] rule and letting a standalone [semantics.decisions.module tree] satisfy [no restating] without one.
*Accepting* a graph-scoped rule beside general [no restating], with no [semantics.graph.edition] required of a standalone [semantics.decisions.module tree].
*Rejected* a conditional edition clause inside [no restating], which hides the [semantics.graph.dependency] and makes attachment unclear; and dropping the edition anti-copying obligation, which lets copies of the definition drift.

**PRINC-21. Revisit, on changing what an [item] states or a [semantics.design.unit]'s own statement or structure, all that rests on it through a [semantics.reference.reference], a [semantics.design.pair], an [interface] implemented or [workflow.generation.provenance], across representations and in turn all that rests on what that amends, requiring writer/reviewer review of agentic discovery and making partial, unknown or unsupported coverage an explicit review obligation and a finding of uncertainty, with unsupported discovery permitting no claim of mechanical or complete closure.**
*Stated by* [closed change].
*Because* a statement resting on an [item], through a [semantics.reference.reference] to it, a [semantics.design.pair] whose half it is, a promise its [module] or consumer [interface] keeps or a [workflow.generation.target]'s derivation from its [workflow.generation.source] [semantics.design.unit], relied on what the [item] stated before, so it may be wrong under the new statement.
*Because* [semantics.reference.reference]s land on [semantics.design.unit]s as well as [item]s, and a [semantics.design.unit]'s own statement, identity, ownership, provided or attached structure, [semantics.design.implementation] or [semantics.graph.exposure], or the addition, removal or movement of its [item]s or sub-units, can change what those [semantics.reference.reference]s rely on without an existing [item]'s statement carrying the change.
*Because* an existing [item]'s statement changing does not necessarily change its [semantics.design.unit]'s own contract or structure, so it enters unit-level review only where it does, preserving item-level precision without overlooking an actual [semantics.design.unit] change.
*Because* one closure over these relations finds dependents wherever they stand, so a change of a given size reaches the union of its Quoll-authoritative, native-authoritative and derived dependents in every representation rather than stopping at a representation boundary.
*Because* a [workflow.generation.derived view] can add relations needed to close its proposal without becoming another current implementation graph whose dependents every later change must maintain.
*Because* mechanical mappings let a tool find every dependent, while agentic establishment inherently requires writer/reviewer review without making coverage uncertain by method alone; partial or unknown coverage leaves review to judge the dependents supplied or omitted, and unsupported discovery of a [semantics.reference.reference], [semantics.design.pair], implementing relation or [workflow.generation.provenance] leaves its scope uncertain and subject to review, so calling that closure mechanical or complete would hide exactly the gap a [workflow.profile.semantic profile] must expose.
*Accepting* a cascade of revisits, perhaps long; consumer-[interface] [semantics.design.implementation]s and public [semantics.design.pair]s entering the same closure as [module] [semantics.design.implementation]s and [semantics.design.body] [semantics.design.pair]s; every [semantics.reference.reference] to a changed [semantics.design.unit] becoming a review candidate whose amendment review decides; unit-level review of an [item] edit only where the [semantics.design.unit]'s own contract or structure changes; writer/reviewer review for agentic establishment; review-heavy closure and over-approximation where coverage is partial, unknown or unsupported; and findings of uncertainty and review obligations that count as neither mechanical success nor complete closure.
*Rejected* revisiting only the places that restated the [item], while one merely relying on it may be wrong as well; revisiting only where [semantics.reference.reference]s land, which leaves every [semantics.design.body] keeping a changed promise and every derived [workflow.generation.target] unrevisited; detecting [item] statement changes alone, which leaves [semantics.reference.reference]s to changed [semantics.design.unit]s outside systematic review; treating every [item] or sub-unit edit as a [semantics.design.unit] change, which creates unit-level churn without a change to the [semantics.design.unit]'s own contract or structure; representation-local closure, which strands dependents across representation boundaries; complete mechanical discovery as the price of any participation, which excludes useful partial [workflow.profile.semantic profile]s by pretending inference cannot be reviewed; unconditional mechanical dependent discovery, which claims every dependent can be found mechanically even where a [workflow.profile.semantic profile] supplies agentic, partial or no mappings; the rule left to the toolchain alone, the language saying nothing, under which no writer keeps it whatever finds the places; and a step of a writer's round stated in a doctrine, while the rule holds whatever rounds a writer works in.

**PRINC-22. Keep each lead, [item] statement and [decision] statement to its own subject, stated positively with its essential relationships and meaningful prohibitions, rather than inventories of its current environment or concerns owned elsewhere.**
*Stated by* [own scope].
*Because* a statement serves its readers by saying what its subject is, promises or requires, while an inventory of neighboring owners changes with their designs and says nothing of the subject itself.
*Because* [semantics.rich.stated effects] closes an action's behavior, and [no restating] prevents duplication; neither assigns every definitional statement its own subject.
*Rejected* extending [semantics.rich.stated effects] beyond actions, which conflates behavior with statement ownership; and repairing isolated leads without the general rule, which leaves recurring environmental inventories acceptable.

**PRINC-23. Say in a [semantics.design.body] all later [workflow.generation.generation activity] of its implementation must not change, leaving unnoticed incidental choices to the implementation and every maintained fact to its [profile_full.composition.fact authority].**
*Stated by* [body depth].
*Because* one question then tells the two apart, which an agent asks of each choice: were the implementation generated again and this came out otherwise, would anyone outside the [module] notice?
*Because* [workflow.generation.generation activity] covers changes to authoritative and derived [semantics.design.unit]s, while [profile_full.composition.fact authority] keeps their authority distinct, so the same depth rule serves direct native work and derived [workflow.generation.target]s without delegating maintained facts to them.
*Because* it is the line a [semantics.rich.full interface] keeps one level up: what users notice through it the [semantics.rich.full interface] states, and the [semantics.design.body] says how it is kept, deep enough that its implementation guesses nothing.
*Accepting* a rule that turns, at its edges, on a judgement, as speed does, which is the [semantics.design.body]'s only where its [module] promises it; and incidental [workflow.generation.target] choices that determine no maintained fact.
*Rejected* everything that would hold in any programming language decided in the [semantics.design.body], which grows it to the implementation's size; the [semantics.design.pair]s alone carried to whatever depth, the implementation deciding the rest unreported, under which what users observe is settled silently; the [semantics.design.body] designing the implementation whole, the implementation written twice; and delegated [workflow.generation.target] authority for implementation choices that must be maintained.
*Formerly* PRINC-13

**PRINC-24. Report a question others would notice against what left it open, settling it provisionally until that answers it, with no derived [workflow.generation.target] settling a maintained [workflow.generation.source] fact.**
*Stated by* [reported questions].
*Because* it is one mechanism at both levels: a writer of an implementation reports against a [semantics.design.body] what the [semantics.design.body] should have settled, and a [semantics.design.body]'s writer against a [semantics.rich.full interface] what the [semantics.rich.full interface] should have.
*Because* what users notice is then decided where [semantics.rich.full interface]s are kept, so an implementation is generated, or patched, within its [semantics.rich.full interface]s.
*Because* a question left open then returns rather than being filled silently, and its answer lands where the next writing reads it.
*Because* only a choice visible outside its [module] then returns to the [workflow.generation.source] holding [profile_full.composition.fact authority] for it, while a derived [workflow.generation.target] holds no such authority.
*Accepting* more reports, each waiting on whoever keeps what it is against; a loop in which a writer answers what one below it reports; and a rule that turns, at its edges, on a judgement.
*Rejected* a [semantics.design.body]'s writer settling such a question under Taken by alone, unreported, which leaves the [semantics.rich.full interface] silent on what its users notice; and a derived [workflow.generation.target] keeping delegated choices as a second authority.
*Formerly* PRINC-14

**PRINC-25. Require the implementation account [semantics.design.paired] states for every [item] it governs, and find a promise unkept over the whole [semantics.design.body] or implementing consumer [interface].**
*Stated by* [needed pairs] and [substitution].
*Because* an [item] with a [semantics.design.pair] may still break its promise, so conformance is judged over the whole [semantics.design.body] or implementing consumer [interface], not proved by that [semantics.design.pair].
*Because* requiring the account wherever an implementation supplies the [item] makes each supplier's responsibility explicit, rather than leaving an implementation-required promise without an implementation account.
*Accepting* repeated [semantics.design.pair] declarations across implementations, and review of the whole [semantics.design.body] or implementing consumer [interface] even where every required [semantics.design.pair] is present.
*Rejected* pairing an [item] only where how it is kept needs saying beyond the [semantics.design.body]'s other [item]s, which leaves implementation-required promises without a required account; one [semantics.design.pair] shared among implementations, or pairing required selectively by [interface] kind, which leaves other suppliers unaccounted for; and a mark for whether every [item] without a [semantics.design.pair] needs one, which proves nothing and alarms whoever reads it.
