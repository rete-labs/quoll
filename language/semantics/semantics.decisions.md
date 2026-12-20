+++
prelude = ["workspace", "package", "module", "interface", "item", "decision", "uses"]
+++
**MODEL-52. State design and publication in the language's terms alone, holding their meaning apart from concrete notation.**
*Stated by* [semantics.design.meaning alone] and [semantics.graph.abstract publication].
*Because* common structural, publication and contract meanings can serve different sources without imposing files, rich [semantics.rich.view]s or publication on every one.
*Because* publication [profile_base.foundation.identity], exact state and source integrity are meanings a consumer relies on rather than file syntax.
*Accepting* every design rule standing abstract, with breaches placed by whatever reads a concrete form.
*Rejected* a second native ontology; and publication terms reduced to one manifest or [semantics.graph.lock] syntax.
*Formerly* MODEL-1

**MODEL-53. Keep the representation-neutral [package], [module], [interface], [item] and [decision] ontology distinct, and let a [package] play a [semantics.graph.role].**
*Stated by* [package], [module], [interface], [item], [semantics.design.implementation], [semantics.design.provider implementation], [decision] and [semantics.graph.role].
*Because* each answers a different question: what is published and trusted, what boundary a design owns, what may be relied on, what is stated, and why it is so.
*Because* an [interface] shows what may be relied on apart from any [semantics.design.body]; a self consumer [interface] explicitly includes its [semantics.design.implementation] and publishes both what and how, an ordinary consumer [interface] with implementation-required behavior has exactly one explicit owning-body [semantics.design.implementation], an ordinary action-free consumer [interface] whose [item]s all carry [profile_full.design.defining] responsibility needs no [semantics.design.body], and several [semantics.design.provider implementation]s may stand behind one provider capability, each checked against what none of them wrote.
*Because* a [package]'s publication and trust bounds differ from a [module]'s design boundary, while [module]s compose within one design and see one another by [semantics.design.sight].
*Because* [decision]s kept apart from [item]s keep stable history IDs out of every [interface]'s named [item] space, while citations from outside a [package] keep landing on the same [decision].
*Because* library, framework and system are each a [semantics.graph.role], needing no material type of their own.
*Accepting* five familiar ontology words and [semantics.reference.reference]s changing with what they rename.
*Rejected* one undifferentiated type; omitting [package]s or putting [decision]s among [interface] [item]s; a programming language's construct inventory as the common ontology; connectors and ports as core types; and durable readable names plus history IDs for every [item].
*Formerly* MODEL-2, in part

**MODEL-3.** *Superseded by* MODEL-44

**MODEL-54. State a [semantics.rich.full interface] apart from every [semantics.design.body], declare each [interface] as consumer or provider, permit consumer-to-provider implementing and same-kind inclusion, and bound both by declared [semantics.design.sight].**
*Stated by* [semantics.rich.full interface], [interface], [module], [semantics.design.body], [semantics.design.implementation], [semantics.design.provider implementation], [semantics.design.implementable], [semantics.design.includable] and [semantics.design.sight].
*Because* users then read what they may rely on alone, while a self consumer [interface] explicitly includes its public [semantics.design.implementation] and an ordinary consumer [interface]'s explicit owning-body [semantics.design.implementation] is checked against what it states where implementation-required behavior needs one; several [semantics.design.provider implementation]s remain available to provider capabilities.
*Because* promises and freedoms keep an implementation's unnoticed choices from becoming public commitments, and a consumer [interface]'s required intrinsic [semantics.design.implementation] is explicit rather than incidental.
*Because* naming the intended consumer or provider relationship makes legal [semantics.design.implementation] explicit without treating an [interface]'s incidental lack of an [semantics.design.implementation] as abstraction.
*Because* unchanged whole-interface composition and [semantics.design.implementation] mappings answer different needs, so inclusion remains within one kind while a consumer [interface] implements provider contracts.
*Because* inclusion cannot hand users what the providing [module]'s [semantics.design.sight] withholds.
*Accepting* contract and [semantics.design.body] statements serving different purposes, larger [interface]s with smaller [semantics.design.body]s, mapping evidence of explicitly varying quality while every required provider obligation remains implemented in full, explicit kind migration of every existing [interface], and an existing semantic [semantics.design.implementation] without native [profile_full.composition.realization] counted as `unrealized` rather than abstract.
*Rejected* public [item]s marked within a [semantics.design.body]; native symbols treated as the whole contract; a permanent duplicate header for every native [interface]; abstract/concrete declarations describing implementation state rather than intended relationship; provider-to-provider implementing; and cross-kind inclusion.
*Formerly* MODEL-5

**MODEL-7.** *Superseded by* MODEL-65

**MODEL-55. Name no kind of material beside the core ontology, a [semantics.rich.full interface] being what is required of whatever implements it.**
*Stated by* [semantics.rich.full interface] and [semantics.design.body].
*Because* position already says what another kind would: an [interface] faces its users, so root [interface]s state what is required of the whole system, and a [semantics.design.body] is a design; another kind would classify the same statements twice.
*Because* the core then names no domain and stays small.
*Accepting* that nothing says requirement, so a reader learns that root [interface]s are the system's requirements and that an unowned requirement belongs in a root [interface] or its private one.
*Rejected* distinct requirement, specification, design and guide material kinds where position tells them apart; requirements stated apart from root [interface]s, which restate them; and a guide people write taken as generation input, resting code on generated prose.
*Formerly* MODEL-8

**MODEL-56. Read actual [uses] from [semantics.reference.reference]s within [semantics.design.sight], and keep an [interface] independent of whatever implements or [uses] it and of [decision]s.**
*Stated by* [uses], [semantics.reference.resolved], [semantics.design.independent] and [semantics.decisions.decision authority].
*Because* a list of [uses] beside [semantics.reference.reference]s would state twice what they say, two copies needing a check to stay equal.
*Because* an [interface] stands apart from what implements it, so speaking of an implementation ties it to one and speaking of a user ties it to one user, while its own items say what its rules need.
*Because* an [interface] also stands apart from [decision]s explaining it, so a public contract cannot depend on private rationale or form a mutual reliance with the [decision] that names it.
*Because* a module-owned [decision]'s reasons name what its [module] sees, so a choice argued from a parent's perspective is the parent's.
*Accepting* that a [decision]'s reasons cannot name its [module]'s users, even where they are why, and speak of what it provides instead.
*Revisit* a term for whatever implements an [interface] when a rule must speak of that as a whole.
*Rejected* words left free while [semantics.design.sight] binds [semantics.reference.reference]s alone; a separately declared [uses] list duplicating [semantics.reference.reference]s; and binding at design time what serves each used [interface], which operational [semantics.design.provider implementation] owns.
*Formerly* MODEL-10

**MODEL-57. Resolve every [semantics.reference.reference] by one rule for internal and external readers, with context-scoped bare [item] designations, retained qualified paths, contextual shortest-unambiguous forms and explicit public [semantics.graph.exposure] paths across [package] bounds.**
*Stated by* [semantics.reference.reference], [semantics.graph.exposure], [semantics.graph.public reference], [semantics.reference.resolved], [semantics.design.item scope], [semantics.decisions.decision scope], [semantics.graph.workspace decision scope], [semantics.graph.dependency] and [semantics.graph.package names].
*Because* what a designation denotes stays fixed wherever it is read, while [semantics.design.sight] separately determines what an author may write.
*Because* shortest unambiguous designations remain contextual, so shared [semantics.reference.resolved] requires neither universally longest paths nor facade precedence; ambiguity fails instead.
*Because* scoping ordinary bare [item] candidates by an [interface], [semantics.design.body] [semantics.design.pair] or [decision] context changes designation alone, leaving [semantics.design.sight] and qualified reliance unchanged while excluding unrelated same-module names.
*Because* a [semantics.design.pair]'s two halves are one logical [profile_base.foundation.target] seen as promise and [profile_base.foundation.item implementation], so a designation may rest on both jointly while an [interface] path names the promise alone.
*Because* an explicit public [semantics.graph.exposure] alias and its [profile_base.foundation.target]'s internal [profile_base.foundation.identity] denote one [interface] through distinct [semantics.reference.reference]s without exposing private structure or traversing a [semantics.graph.dependency]'s private [semantics.decisions.module tree]; a [package] name is not a removable prefix.
*Because* an exact published address preserves a [profile_base.foundation.target]'s meaning while coordinated [workspace] members can revise at-head [semantics.reference.reference]s together, and independent renames supply no basis for inferring logical [profile_base.foundation.identity].
*Accepting* qualification or distinguishing names where public names collide, qualification of existing [semantics.reference.reference]s whose targets leave their context's bare scope, explicit errors for ambiguous short forms, and upgrades revisiting broken or redirected [semantics.reference.reference]s.
*Rejected* context-dependent [profile_base.foundation.target] selection, module-wide bare [item] namespaces, public-[semantics.design.pair] implementation adding provider [item]s bare, [workspace] [decision]s acquiring member-module sight, separate internal and external [semantics.reference.reference] meanings, facade, module-first or current-interface precedence, removable [package] qualification, inferred public paths through private [module]s, durable IDs for every [item], inferred [profile_base.foundation.identity] across independent renames, storage paths or symbols as the universal public address, and mandatory full global designations at every use.
*Formerly* MODEL-11, in part

**MODEL-58. Let a [module], the root among them, provide one [semantics.design.default interface], explicitly self- or owning-body-implemented through [profile_full.design.implementation evidence].**
*Stated by* [semantics.design.default interface], [semantics.design.implementation], [semantics.design.implemented] and [semantics.design.defaults].
*Because* a [module]'s main [interface] is then named briefly where it is used, while the [module] stays the namespace.
*Because* a distinct designation for that face gives it one invariant semantic role without making the [module] and its [interface] one thing, while [profile_full.design.default interface evidence] carries the relation independently of its concrete spelling.
*Because* a self consumer default deliberately publishes its complete [semantics.design.implementation], including any Flow algorithm, so its [item]s answer both what and how and [profile_full.composition.realization]s need no privileged access to a private [semantics.design.body].
*Because* an ordinary consumer default keeps what in its [interface] and how in an explicit owning [semantics.design.body], while an ordinary action-free default whose [item]s all carry [profile_full.design.defining] responsibility needs no [semantics.design.body].
*Because* an owning [module] may keep its ordinary consumer default through an explicit [semantics.design.body] relation without inventing an external [semantics.design.implementation] or nonempty implementation statements.
*Accepting* [profile_full.design.default interface evidence] for the relation, self [semantics.design.implementation] whose declared owner is the declaring [interface] itself, and explicit owning-body [profile_full.design.implementation evidence] wherever an owning [semantics.design.body] implements its ordinary consumer default.
*Rejected* a separate owning [semantics.design.body] for a self default, which conflicts with its included [semantics.design.implementation]; a realization-only sight class or privileged consumer, which invents special access instead of deliberate public [semantics.design.implementation]; no [interface] named for its [module]; a [module]'s name standing for both [module] and [semantics.design.default interface]; a mark only one of them needs; a root with no default whose main [interface] would repeat the [package] name; and forbidding an owning [module]'s [semantics.design.implementation] of its ordinary consumer default.
*Formerly* MODEL-12

**MODEL-59.** *Superseded by* MODEL-111

**MODEL-111. Require an explicit [semantics.design.pair] for every [item] carrying [profile_full.design.implementing] in each implementing [package] that supplies it, except where the [interface] implements itself.**
*Stated by* [semantics.design.pair], [semantics.design.body] and [semantics.design.paired].
*Because* an ordinary [interface] says what and its private [semantics.design.body] says how, read side by side with nothing restated that could drift, while a self [interface] deliberately states both what and how in its public [item]s.
*Because* public semantic implementations need direct mappings consumers can read, while ordinary software implementation keeps its private choices in a [semantics.design.body].
*Because* a [semantics.design.pair] is stated rather than a coincidence of names or locations, so a missing or mistaken relation is found instead of silently leaving an implementation-required promise unaccounted for.
*Because* each implementing [package] must account for every [item] carrying [profile_full.design.implementing] that it supplies, while a [profile_full.design.defining] declaration and a [profile_full.design.requiring] consumer obligation are not carried out by an implementation and an [item] carrying [profile_full.design.open] remains unsettled.
*Accepting* one same-named [semantics.design.pair] per [item] carrying [profile_full.design.implementing] in each implementing [package] that supplies it, no [semantics.design.pair] for an [item] carrying [profile_full.design.defining] or [profile_full.design.requiring], an [item] carrying [profile_full.design.open] neither required nor forbidden to have one, [profile_full.design.pair evidence] matching no pairable [item] of its named [interface] failing, included self-implemented [item]s carrying their [profile_base.foundation.item implementation] without imposing one on the includer, and public [semantics.design.pair]s stating semantic mappings rather than executable implementation [semantics.design.body]s or derived output.
*Rejected* optional implementation-required pairs, which leave a supplied promise without an implementation account; one pair shared among implementing packages, which leaves the other suppliers unaccounted for; a provider-interface exception; pairing by name alone; pairs for [profile_full.design.defining] or [profile_full.design.requiring] items; every item paired indiscriminately; prose beside items that nobody maintains; a list of deliberately unpaired implementation-required items; private-only implementation mappings; and unrestricted interface implementation as ordinary software production.
*Formerly* MODEL-13, in part

**MODEL-60. Keep a question open as a [semantics.rich.open question] promising only what it states as settled until a [decision] of its [module] answers it.**
*Stated by* [semantics.rich.open question].
*Because* a question shapes work before it is answered, letting a writer preserve the open future rather than commit to whatever is simplest.
*Because* the question reaches exactly its readers by [semantics.design.sight], as any [item] does, and its answer is a [decision] like any other.
*Because* a concrete form designed before its first use is designed blind, while a [package] silent on what it has settled would be inconsistent with the question.
*Accepting* an [item] that promises nothing of what it keeps open until answered.
*Rejected* no way to keep a question; questions marked as undecided or delegated by another mechanism; a question that stops work rather than shaping it; and writer procedure stated as [package] meaning.
*Formerly* MODEL-15

**MODEL-61. Let a [semantics.rich.label] bind nothing, any reader taking it as context.**
*Stated by* [semantics.rich.label].
*Because* the language's rules stand in [item]s, so a [semantics.rich.label] obliges nothing its [item] does not already say.
*Because* a [semantics.rich.label] cannot be kept from agents, which read it as any reader does, so it binds nothing while anyone may take it as context.
*Accepting* that an agent treating a [semantics.rich.label] as an instruction errs.
*Rejected* marks with meanings the language gives, kinds by another name; and [semantics.rich.label]s for people alone, which agents read anyway.
*Formerly* MODEL-16

**MODEL-62.** *Superseded by* MODEL-113

**MODEL-113. Interpret every [decision] as one [profile_full.intent.decision entry] in an owner-scoped [profile_full.intent.decision collection] attached to exactly one [module] or [workspace], with collection-local [profile_full.intent.entry reference]s and current [semantics.decisions.field]s preserving its history.**
*Stated by* [decision], [semantics.decisions.field] and [semantics.decisions.decision authority].
*Because* one recorded-entry grain serves [module] and [workspace] owners without repeating owner context in every entry, while a [profile_full.intent.decision collection] needs no identity inferred from a [workspace], which has none.
*Because* named enacting [item]s or [profile_base.foundation.unit]s preserve traceability without artificial inventories, while a native [profile_base.foundation.unit]'s own structure or a [workspace] declaration can enact a choice with no separate [item] to cite.
*Because* an [profile_full.intent.entry reference] is a specialized [profile_base.foundation.reference] designating an [profile_full.intent.entry identity] under collection-local visibility, so a successor pointer designates another [profile_full.intent.decision entry] while Formerly records an [profile_full.intent.entry identity] the same [profile_full.intent.decision entry] bore.
*Because* a [decision] a writer took alone is marked by the writer's role.
*Accepting* Stated by, Because, Accepting, Revisit, Rejected, Superseded by, Formerly and Taken by under their current evidence, pointer-only superseded [profile_full.intent.decision entry]s, one composed history without a parallel [profile_full.intent.decision collection], and direct [workspace] ownership without a [profile_base.foundation.identity] for the [workspace].
*Rejected* separate decision and entry occurrence kinds split only by owner; an identity-bearing workspace or workspace-as-unit enactment; wrapping every ordinary [semantics.reference.reference] as an [profile_full.intent.entry reference]; and treating Formerly as a pointer to another current [profile_full.intent.decision entry].
*Formerly* MODEL-17

**MODEL-63. Let an action do only what its statement and the rules on it state.**
*Stated by* [semantics.rich.stated effects].
*Because* a [semantics.rich.full interface] states everything its users notice through it, so an effect its statements omit is one the action does not have, said once for every [package].
*Rejected* each [interface] listing what its actions leave alone, a list without end; and an effect left for a [semantics.design.body] to decide, which its users would notice unstated.
*Formerly* MODEL-18

**MODEL-47. Name in each [workflow.generation.source] [package] the [semantics.graph.edition] fixing its language terms and authoritative [semantics.graph.prelude binding] inventory, the definition's own [semantics.graph.edition] being its own [semantics.graph.version].**
*Stated by* [semantics.graph.edition] and [semantics.graph.prelude binding].
*Because* a reader then finds what the language's terms mean one step away, with the definition kept in one place.
*Because* an [semantics.graph.edition] is needed once the language changes under [package]s written in it.
*Because* the definition is the first [package] to use each term it adds, and an [semantics.graph.edition] has one meaning.
*Accepting* that a newcomer meets terms defined in their own terms, that a reader for one edition is generated again for one that changes how [package]s are written, and that changing an authoritative binding's spelling or [profile_base.foundation.target] requires an [semantics.graph.edition] change.
*Rejected* a glossary in every [package], a copy that drifts; terms on a rendered page alone while engineers read files; the definition written in the [semantics.graph.edition] before its own; and the [semantics.graph.edition] as one more [semantics.graph.dependency] while it decides how the rest is read.
*Formerly* MODEL-19, in part

**MODEL-89. Give the language [semantics.graph.edition] authority for exactly seven [semantics.graph.prelude binding]s, targeting [module], [interface], [item] and [uses], [workspace] and [package], and [decision].**
*Stated by* [semantics.graph.edition] and [semantics.graph.prelude binding].
*Because* the [semantics.graph.edition] fixes what source terms mean, so it owns their terminal semantic [profile_base.foundation.target]s while a representation applies neutral binding evidence mechanically without learning what those [profile_base.foundation.target]s mean.
*Accepting* the seven terminal spellings and exact [profile_base.foundation.target]s stated by [semantics.graph.prelude binding], explicit [semantics.graph.edition] change for every spelling or [profile_base.foundation.target] change, and no ordinary [semantics.graph.dependency], [semantics.design.sight], [semantics.graph.exposure] or closure edge created by binding authority.
*Rejected* implementation- or foundation-owned semantic [profile_base.foundation.target] inventories, which move consumer meaning into an implementation or the deliberately smaller provider-facing core; and removal of the prelude, which adds repetitive qualification without improving authority or [semantics.reference.resolved].
*Formerly* SOURCE-41, in part

**MODEL-116. Interpret whole [semantics.graph.use] declarations and explicit or derived [semantics.graph.alias] [profile_full.naming.alias resolution]s as artifact-local naming, and draw each artifact's [semantics.graph.prelude binding]s from its [semantics.graph.edition] without creating graph authority.**
*Stated by* [semantics.graph.use], [semantics.graph.alias], [semantics.graph.prelude binding] and [semantics.graph.edition].
*Because* a [semantics.graph.use] declaration is one whole prefix-and-continuations mapping rather than a set of independent [semantics.graph.alias] declarations, while each explicit or derived [semantics.graph.alias] still needs one complete [profile_full.naming.alias resolution] with its source declaration and [profile_base.integration.references.target identity].
*Because* [profile_full.naming.prelude names] carries omitted, empty and explicit-subset selections and opaque terminal [profile_base.foundation.target]s, letting the language [semantics.graph.edition] retain semantic authority without an ordinary [semantics.graph.dependency] or [semantics.graph.public closure] edge.
*Accepting* empty [semantics.graph.use] results and explicit uncertainty for unsupported, ambiguous, duplicate, cyclic or unresolved naming; omitted [profile_full.naming.prelude names] selections yielding the authoritative inventory, empty selections none and subsets only their selections; and no new [profile_base.foundation.target], [semantics.graph.dependency] or [semantics.graph.exposure] from a [semantics.graph.use] declaration.
*Rejected* splitting one whole [semantics.graph.use] mapping into unrelated declarations; separate semantics for explicit and derived [semantics.graph.alias] declarations; [semantics.graph.edition] inheritance between independent [package] or [workspace] declarations; and choosing a [profile_base.foundation.target] by spelling, storage or precedence where evidence is uncertain.

**MODEL-20.** *Superseded by* MODEL-64

**MODEL-64.** *Superseded by* MODEL-114

**MODEL-114. Keep a [workspace] as a foundation gathering of [package]s rather than a [profile_base.foundation.unit], [package] or [profile_base.foundation.identity] bearer, with independent member and [workspace] [semantics.graph.edition]s and direct [workspace]-owned [decision]s limited to membership and shared-version or ordered [semantics.graph.release]s.**
*Stated by* [workspace], [semantics.graph.dependency], [semantics.graph.self-contained], [semantics.graph.edition] and [semantics.decisions.decision authority].
*Because* a fetched [package] must remain independently readable and publishable without its originating [workspace], so no recorded [workspace] choice, inherited [semantics.graph.version] or [semantics.graph.edition], hidden location rewrite or [workspace]-only [semantics.graph.dependency] [profile_base.foundation.identity] may become part of its meaning.
*Because* positive membership gathers [package]s maintained together without giving the [workspace] a [package]'s [profile_base.foundation.identity] or publication result, while limiting its [decision]s to that membership and shared-version or ordered [semantics.graph.release]s keeps [workspace] rationale out of member design and direct owner attachment keeps it out of [semantics.graph.package sight].
*Because* one ecosystem-owned declaration serves both an outside consumer and local development when explicit membership lets supported tooling resolve the same [profile_base.foundation.identity] to a working tree at head.
*Accepting* independent member and [workspace] [semantics.graph.edition] declarations, direct [workspace]-owned [profile_full.intent.decision collection]s limited to membership and shared-version or ordered [semantics.graph.release]s, ordinary [profile_full.publication.release evidence] and [profile_full.publication.membership evidence] supplying those facts, at-head checks distinct from declared-[semantics.graph.release] checks, local substitution without a member-content [semantics.graph.lock] entry, and no [workspace] authority over coding rules inside members.
*Rejected* an identity-bearing workspace unit or package; coordinated-publication, workspace-edition-inheritance or workspace-entries results; arbitrary [workspace] choices or fixed policy [interface]s in [semantics.graph.package sight]; a [workspace]'s choices binding member meaning; hidden or workspace-internal location [semantics.graph.dependency]s; and requiring a [semantics.graph.release] before every cross-package development change.
*Formerly* MODEL-27

**MODEL-48.** *Superseded by* MODEL-99

**MODEL-99. Give each semantic [package] a stable `pkg:quoll` [semantics.graph.package id] apart from every [semantics.graph.source locator] and native [profile_full.composition.realization] identity, and retain semantic ecosystem authority over metadata, [semantics.graph.distribution] and exact content integrity.**
*Stated by* [semantics.graph.package id], [semantics.graph.source locator], [semantics.graph.distribution] and [semantics.graph.dependency].
*Because* one globally namespaced `pkg:quoll` semantic identity is stable across hosting moves, and a semantic [package] needs no second semantic [profile_base.foundation.identity] from a native ecosystem.
*Because* [profile_base.foundation.identity] independent of location permits the same declarations to serve direct location-based acquisition, later identity-based [semantics.graph.resolution] and mirrors without migration.
*Because* semantic declarations and requirements own their metadata, while exact content evidence provides consumer integrity without being mistaken for publisher authentication, global first-seen consistency or availability.
*Because* heterogeneous native ecosystem identities remain [profile_base.integration.packages.identity]s of [profile_full.composition.realization member]s, not alternative semantic [semantics.graph.package id] forms.
*Accepting* validation that delivered content has the expected [profile_base.foundation.identity], no mandatory built-in [profile_base.foundation.identity] resolver, later signatures or transparency infrastructure binding the same [profile_base.foundation.identity], location and exact state, and diverse native identity forms under the [profile_full.composition.realization] contract.
*Rejected* heterogeneous ecosystem identity forms for semantic [semantics.graph.package id]s; metadata mirrors for native realizations; a hosting path as [profile_base.foundation.identity]; a mandatory registry or transparency service before its guarantees are operated; mandatory publisher signatures before key management is designed; and publication transformation that makes delivered content differ from the published [package].
*Formerly* MODEL-23, in part

**MODEL-49. Keep [semantics.graph.version] and [semantics.graph.release] representation-neutral, permitting coordinated shared-version publication while each ecosystem retains its own version and [semantics.graph.release] mechanics.**
*Stated by* [semantics.graph.version] and [semantics.graph.release].
*Because* a [semantics.graph.version] identifies the published state others select, while a [semantics.graph.release] is the publication event under the owning ecosystem's authority.
*Because* coordinated [semantics.graph.release]s can share one version as an outcome without prescribing the tags, derivation, ordering or recovery algorithm by which an ecosystem publishes them.
*Accepting* independent native [semantics.graph.version] and [semantics.graph.release] autonomy, untagged coordinated checks before publication, shared [semantics.graph.version]s or ordering through ordinary [profile_full.publication.release evidence] and [profile_full.publication.membership evidence] with no special coordination result, and exact states without a [semantics.graph.version] where an ecosystem identifies content another way.
*Rejected* one ecosystem's [semantics.graph.version] spelling or [semantics.graph.release] algorithm imposed on every other; duplicating selected [semantics.graph.version] authority in unrelated metadata; and mandatory atomic publication across a coordinated set.
*Formerly* MODEL-24, in part

**MODEL-50. Keep [semantics.graph.dependency] [semantics.graph.selector]s ecosystem-owned and [semantics.graph.resolution] an exact-state outcome, with incompatible states able to coexist and every state change explicit.**
*Stated by* [semantics.graph.selector], [semantics.graph.dependency] and [semantics.graph.resolution].
*Because* requirements express what an ecosystem must interpret, while selected [profile_base.foundation.identity] and exact content are outcomes rather than requirement spellings.
*Because* ecosystem resolvers reconcile their own requirements and remain authoritative, allowing incompatible states to coexist without imposing a common range language or selection algorithm.
*Because* reproducible consumer state requires that ordinary reading never silently replace a selected exact state and that explicit updates name the state being changed.
*Accepting* profile-specific requirement and selection forms, [semantics.graph.selector]-based authorization through [profile_base.integration.packages.select package] followed by [profile_base.integration.packages.map package] and direct [profile_base.integration.packages.map package] reading of an already exact designation, conflict diagnostics, potentially breaking explicit updates, and exact development or immutable content states remaining unchanged until explicitly updated.
*Rejected* exact-version-only requirements as a universal rule; one common comparator language or newest/minimal selection preference; silent development-state replacement; source locations required in every declaration; and one ecosystem's [semantics.graph.selector] or [semantics.graph.resolution] algorithm imposed on another.
*Formerly* MODEL-25, in part

**MODEL-51. Preserve exact reproducible consumer state and content integrity, treating a [semantics.graph.lock] as optional ecosystem evidence rather than a universal requirement or competing resolver.**
*Stated by* [semantics.graph.lock] and [semantics.graph.resolution].
*Because* exact direct-and-transitive state makes ordinary checks reproducible independently of later publication, while explicit changes alone replace reviewed content.
*Because* immutable revisions, vendored state or content digests can supply exactness in ecosystems without [semantics.graph.lock]s, and one ecosystem's evidence remains nonauthoritative for another's selection.
*Because* content integrity detects moved, corrupted or substituted delivery without thereby proving publisher authenticity.
*Accepting* lockfile merge conflicts and repeated transitive evidence across independent roots where [semantics.graph.lock]s exist, other exact-state evidence where they do not, and checking that fails rather than updating implicitly.
*Rejected* one universal [workspace] [semantics.graph.lock] or resolver; recursive authority of a [semantics.graph.dependency]'s [semantics.graph.lock] over its consumer; location alone as exact content evidence; content digest as a replacement for every meaningful [semantics.graph.version] ordering; and one ecosystem's [semantics.graph.lock] replacing another's authority.
*Formerly* MODEL-26, in part

**MODEL-65.** *Superseded by* MODEL-115

**MODEL-115. Keep rich [semantics.rich.view]s separate from structural meaning, retain Structure, Flow and Rules as the standard [semantics.rich.standard view]s, and establish every unrecognized [semantics.rich.view] as [profile_full.design.opaque view] with preserved statements and [profile_full.design.view membership] evidence.**
*Stated by* [semantics.rich.view], [item], [semantics.rich.standard view] and [semantics.rich.direction].
*Because* [semantics.reference.reference] and structural change semantics do not depend on the [semantics.rich.standard view]s, while rich domain statements need explicit kinds and shared semantics.
*Because* a structural-only representation can supply [item]s without rich classifications, and a rich interpretation can classify them without changing their structural [profile_base.foundation.identity].
*Because* an unrecognized [semantics.rich.view] still has discoverable spelling, statements and [profile_full.design.view membership] attachments, which [profile_full.design.view occurrence] and [profile_full.design.view membership] evidence preserves without pretending to know its rich interpretation.
*Because* [profile_full.design.view occurrence], [profile_full.design.view membership], [profile_full.design.item qualifier] and [profile_full.design.label occurrence] supply neutral rich-source evidence, while [semantics.rich] alone interprets [semantics.rich.view] membership and rich meaning.
*Accepting* [profile_full.design.opaque view] for every unrecognized [semantics.rich.view], no standard [profile_full.design.item qualifier] and no uncertainty arising from opacity alone, interpretation-specific rich checks, statements that fit more than one [semantics.rich.view] placed by judgement, and no additional [semantics.rich.standard view] designed without consumers.
*Revisit* a new [semantics.rich.standard view] only after deliberate evaluation against real consumers.
*Rejected* leaving an unrecognized [semantics.rich.view] merely to generic tooling without an established [profile_full.design.view occurrence] of [profile_full.design.opaque view]; standard interpretation, [profile_full.design.item qualifier]s or automatic uncertainty for opaque [item]s; the three [semantics.rich.standard view]s imposed on every representation; anonymous rich statements; unversioned per-package [semantics.rich.view] inventions; [decision]s as a fourth [semantics.rich.view]; and a native [semantics.rich.view] obligation for structural-only providers.
*Formerly* MODEL-29

**MODEL-110.** *Superseded by* MODEL-112

**MODEL-112. Make [profile_full.design.implementing] the ordinary closed responsibility in every [semantics.rich.standard view], retain [profile_full.design.defining], [profile_full.design.requiring] and [profile_full.design.open] as the qualified exceptions, and state self [semantics.design.implementation] and each [semantics.design.pair] through explicit [profile_full.design.implementation evidence] and [profile_full.design.pair evidence].**
*Stated by* [semantics.rich.direction], [semantics.design.implementation], [semantics.design.implemented] and [semantics.design.paired].
*Because* one default across Structure, Flow and Rules makes a forgotten qualifier demand an implementation account rather than hide a missing one, while the qualified exceptions say who bears each responsibility.
*Because* self [semantics.design.implementation] is the reflexive case of the same relation as [semantics.design.implementation] by another [interface] or a [semantics.design.body], so declaring the [interface] itself as supplier needs no reserved self value or parallel declaration.
*Because* [profile_full.design.pair evidence] states the item-level form of that relation in every [semantics.rich.standard view] without repeating the view's responsibility.
*Accepting* [profile_full.design.defining] only in Structure, [profile_full.design.requiring] only in Rules, [profile_full.design.open] in any [semantics.rich.standard view], Flow actions carrying [profile_full.design.implementing] like closed Structure and Rules [item]s, self [semantics.design.implementation] declared with the declaring [interface] itself as supplier, and explicit [profile_full.design.pair evidence] without a second responsibility declaration.
*Rejected* separate supply and obligation vocabularies with no ordinary closed default, which duplicate one responsibility and collide with the pair relation; a stacked pair and responsibility declaration; a separate self-implementation key beside [profile_full.design.implementation evidence]; a reserved self value; context-dependent [profile_full.design.requiring]; [profile_full.design.defining] in Flow; further responsibility vocabularies; and a Structure default of [profile_full.design.defining] responsibility.

**MODEL-66. Reuse implementing for [module] and consumer-[interface] [semantics.design.implementation], keep [semantics.graph.dependency] distinct from derived-from, binding, tracing and [workflow.generation.provenance], require selected operational backing for provider capabilities, and require target-appropriate [semantics.rich.conformance evidence] rather than inferring it from a relation.**
*Stated by* [interface], [semantics.design.provider implementation], [semantics.design.provider backed], [semantics.design.pair], [semantics.rich.conformance evidence] and [semantics.graph.dependency alone].
*Because* implementing already states that a [module] or consumer [interface] keeps an [interface]'s promises, while [semantics.graph.dependency] grants [semantics.design.sight] and other relations retain their own roles.
*Because* one promise-keeping relation serves private [module] [semantics.design.implementation] and public semantic [semantics.design.implementation], whose provider-contract context distinguishes it without a synonymous provider-fulfillment relation.
*Because* referring to a provider contract selects no [semantics.design.provider implementation], while actual artifact-capability invocation requires one selected [semantics.design.provider implementation] supplying that capability, selected through [profile_full.composition.profile declaration]s, implemented capabilities and [profile_base.integration.packages.profile version] with exact [profile_base.integration.packages.state] evidence, rather than runtime dispatch.
*Accepting* representation-specific [semantics.design.implementation] mappings and evidence, public [semantics.design.pair]s mapping provider obligations to consumer semantics, explicit provider selection rather than runtime dispatch, and no uniform evidence format or universal durable [item] [profile_base.foundation.identity].
*Revisit* durable IDs or rename metadata only for selected externally cited anchors where versioned public addresses and at-head updates cannot preserve a required citation.
*Rejected* new provider-capability fulfillment relations beside implementing; a separate interface-implementation relation beside implementing; [profile_full.composition.realization], derived-from, binding, tracing or conformance inferred from [semantics.graph.dependency], [workflow.generation.provenance], derivation or link presence; specification-owned provider-capability implementation lists; and traceability by naming or duplicated text.
*Formerly* MODEL-32, in part

**MODEL-67.** *Superseded by* MODEL-100

**MODEL-68. Make a [semantics.decisions.module tree] the composition and history holder for one [module] and all its parts, and let a [package] contain exactly one without a second history or decision-ID space.**
*Stated by* [semantics.decisions.module tree] and [package].
*Because* a tree's [module]s and [decision]s need one design and history holder without publication, while a [package] adds publication, [semantics.graph.version]s, trust and [semantics.graph.dependency]s to that same tree.
*Because* one holder prevents publication semantics from duplicating design composition or fragmenting stable [decision] [profile_base.foundation.identity].
*Accepting* a composition holder that adds no material type or parallel collection, with [package]s extending rather than duplicating it.
*Rejected* each [module] as the whole tree's holder; mandatory [package]s for standalone trees; a second tree, history or decision-ID space in a [package]; and universal [package] non-nesting as part of composition [profile_base.foundation.identity].
*Formerly* MODEL-43

**MODEL-69. Make the root the [package] itself, publish only explicit root-reachable [semantics.graph.exposure]s of whole [interface]s, and close ordinary supplied [semantics.graph.public reference]s through exposed [item]s or public [semantics.graph.dependency]s.**
*Stated by* [package], [semantics.graph.exposure], [interface], [semantics.graph.public reference], [semantics.graph.public closure], [semantics.graph.package names] and [semantics.graph.public unit].
*Because* internal [profile_base.foundation.identity] and public accessibility answer different questions, and an explicit [semantics.graph.exposure] alias keeps a public contract stable while private hierarchy changes without copying the [profile_base.foundation.target].
*Because* an [interface] is already the public contract boundary, so exposing it exposes all its [item]s coherently and admits no module-target, individual-item-target, same-unit-private or declaration-only exception for an ordinary [semantics.reference.reference].
*Because* internal and package-qualified public addresses answer different naming needs, and keeping them distinct gives each complete designation one [profile_base.foundation.target] for every reader without a removable [package] prefix or module-first precedence.
*Because* root reachability distinguishes an intermediate re-export needed for [semantics.design.sight] from a deliberately published path, while one exposed [interface] may have several unique [semantics.graph.exposure] aliases and a [semantics.design.default interface]'s [item]s remain continuable through every legal [semantics.graph.exposure] alias.
*Because* inclusion states unchanged whole-interface composition, whose included [item]s are direct [item]s of the including [interface] with no nested path or public [semantics.graph.exposure] alias.
*Accepting* explicit [semantics.graph.exposure] declarations and intermediate re-exports, unique paths including every legal [item] continuation, explicit [semantics.graph.exposure] of a root default where its contracts require it, closure over declaration [profile_base.foundation.unit]s as well as contracts, implementing declarations excluded from ordinary [uses] and closure while public [semantics.design.pair]s' ordinary [semantics.reference.reference]s remain in closure, and migration away from flat facades.
*Rejected* [module] or individual-item [semantics.graph.exposure]; same-unit-private and declaration-only closure exceptions; [package] qualification as a removable prefix; public internal paths by default; a central [semantics.graph.exposure] manifest apart from visibility declarations; one facade header per [semantics.graph.exposure]; facade or module-first precedence; and renaming includes to extends or composes.
*Formerly* MODEL-45, in part

**MODEL-44.** *Superseded by* MODEL-69

**MODEL-28.** *Superseded by* QUOLL-13

**MODEL-35.** *Superseded by* QUOLL-13

**MODEL-100. Keep one [profile_full.intent.decision collection] per composed [module] across representations, with Stated by and [profile_full.composition.fact authority] distinguishing authoritative contract and implementation choices and derivation granting no authority to a derived [package].**
*Stated by* [decision], [semantics.decisions.field], [semantics.decisions.decision authority] and [semantics.decisions.decision separation].
*Because* [module] locality keeps reasons beside what changes without parallel documentation trees or a [package]-wide [decision] corpus, while derived outputs cannot own a second maintained history for the facts of their [workflow.generation.source]s.
*Accepting* representation-specific [decision] notation, [semantics.reference.reference] retargeting and moves with preserved IDs and history, later [module] splits where ownership or lifecycles genuinely differ, and old [semantics.design.unit]s or text remaining after authority transfer without retaining authority.
*Rejected* parallel collections by representation or level; one package-wide collection; delegated implementation choices or an authoritative [decision] collection in a derived target; and native code retained without its accepted rationale or [semantics.rich.open question]s.
*Formerly* MODEL-67

**MODEL-109.** *Superseded by* MODEL-126

**MODEL-126. Use [profile_full.design.structural locator] for neutral structural designation, with language retaining only its downstream visibility and [semantics.graph.public closure] consequences.**
*Stated by* [semantics.graph.public closure], [workflow.composition.realization attachment] and [workflow.generation.target map].
*Because* [workflow.generation.target map]s, [workflow.composition.realization attachment]s and [principles.closed change] need selected [profile_base.foundation.target]s for [profile_base.foundation.unit]s or [profile_base.foundation.item]s and their roles through one provider contract, without duplicating that contract in language or giving native providers ownership of its neutral meaning.
*Accepting* uniform structural evidence across public and private, whole-[profile_base.foundation.unit] and [profile_base.foundation.item], context-default and explicit-selection cases; context supplying defaults and explicit selection refining them without omitting the result; explicit uncertainty where [profile_base.integration.references.target identity] or role is not established; and no full-provider obligation for a [workflow.profile.native profile].
*Rejected* the former language-owned structural-locator definition and representation-owned neutral selector semantics; native-provider ownership of that neutral meaning; ordinary [semantics.graph.public reference]s extended to bodies; physical filenames as structural identities; and separate semantic and native structural-selector concepts.
*Formerly* INTEGRATION-5, in part
