+++
prelude = []
+++
**GRAM-1.** *Superseded by* GRAM-39

**GRAM-39. Write the public [manifest] as structured [profile_base.integration.packages.identity], edition, description and dependency [selector]s.**
*Stated by* [manifest], [package id] and [selector].
*Because* every fact a tool reads or edits then has one exact structured representation, while a renderer can derive the [layout.package] title and edition link instead of maintaining a second reading face.
*Because* a Package URL already has an optional version position, so one [selector] carries the canonical [profile_base.integration.packages.identity] and requirement without separate [profile_base.integration.packages.identity] and version fields, while the final segment supplies the default local name.
*Because* the three canonical pseudo-version forms preserve semantic-version ordering with no base, a prerelease base or a stable release base, using one UTC timestamp and 12 lowercase hexadecimal revision characters across tools; exact [selector]s also admit other prereleases, while generalized major and major.minor partial [selector]s remain stable-only.
*Because* release authority belongs to the release rather than a self-declared [manifest] version, and source locations and resolved content belong to the [lock], so a hosting move or mirror does not rewrite the [layout.package]'s public [profile_base.integration.packages.identity].
*Accepting* the full three-form pseudo-version grammar and exact prerelease admission, with no comparator or range grammar added for partial [selector]s; a structured [manifest] with no Markdown title or [lead], dependency-list uniqueness by unversioned [package id] within one major compatibility series, permitting distinct major series of one [package id], and no inline [profile_full.naming.alias] field.
*Rejected* a Markdown [manifest] or front-matter shell, which leaves tool-read facts in presentation markup; a separate [layout.package] name or self-version, which duplicates another authority; a vanity [package id] with no trust domain, which loses global namespacing; a mapping from local names or object entries with separate [profile_base.integration.packages.identity] and version, which repeats defaults without adding meaning; [source locator]s in the [manifest], which couple [profile_base.integration.packages.identity] to hosting; a public-face list, which duplicates the root [layout.header]s; a membership list, which publishes internal structure and duplicates [modules]; and comparator or range [selector]s, which add grammar before a consumer needs it.
*Formerly* GRAM-30

**GRAM-40.** *Superseded by* GRAM-72

**GRAM-72. Declare optional named [profile_full.composition.realization]s in one `[realizations]` table of the [profile_full.composition.semantic] [manifest], each with an optional unversioned [profile_full.composition.native] root and a nonempty inline array of cooperating [profile_full.composition.realization member]s carrying exactly unversioned native [profile_base.integration.packages.identity], opaque profile and package-relative path.**
*Stated by* [realization member], [realization declaration] and [manifest].
*Because* one package-local [profile_full.composition.realization alias] names a whole cooperating [profile_full.composition.realization], so alternative and deliberately polyglot [profile_full.composition.realization]s remain distinct without treating each native [profile_full.composition.realization member] as an independent [profile_full.composition.realization] or duplicating either ecosystem's resolver.
*Because* unversioned native Package URLs, profile designations and paths state the [profile_full.composition.semantic] attachment while native versions, exact [profile_base.integration.packages.state]s, dependencies, locks, digests and capabilities remain native or operation-local evidence.
*Accepting* the exercised co-located inline-table form, `.` for a package-root [profile_full.composition.realization member], separate [profile_full.composition.realization alias]es for alternatives, no required native metadata addition, and explicit open forms for external source selection, rootless state locators and capability requirements.
*Rejected* the former source-side assembly written as [view]s, a monolithic or one-[profile_full.composition.realization alias]-per-[profile_full.composition.realization member] [profile_full.composition.realization], nested per-[profile_full.composition.realization alias] tables where the inline composition value already serves, exact native revisions or dependency inventories in the [profile_full.composition.semantic] [manifest], and designing unexercised external, rootless or capability fields before their consumers settle them.
*Formerly* GRAM-2

**GRAM-41.** *Superseded by* GRAM-68

**GRAM-68.** *Superseded by* GRAM-71

**GRAM-71. Open each group with one unstacked `defines:`, `requires:`, `open:` or `implements [interface]:` [opener], and make an unmarked closed [item] implementation-required in every standard Structure, Flow or Rules [view].**
*Stated by* [opener], [view block], [grouped] and [colon].
*Because* one full implementation word serves the [front] matter and the [profile_base.foundation.pair] group, while the unmarked default gives Structure, Flow and Rules one responsibility rule and leaves explicit markers for the exceptions.
*Because* an unrecognized [view] preserves its statements and [item]s without acquiring standard responsibility from their markers or lack of one.
*Because* an [opener] stays a word and a [colon], so these words read as syntax rather than as part of a statement's prose, and nothing is learned but where they stand.
*Because* an `implements` line shows, in a [layout.body]'s or public [layout.header]'s [view block], which [item]s stand under what its [reference] names, with no [view block] or name more for them.
*Because* what an `implements` line's [reference] names rests on more than its [layout.source file]'s text, so the line is an [opener] wherever it is written as one (GRAM-56).
*Because* a missed `:` then costs its own line, the group under it standing as written, where taken as an [item] the line would take the whole group as its statement (GRAM-46).
*Accepting* a level of indentation more in grouped [view block]s, `defines:` only in an ordinary [profile_full.design.interface]'s Structure, `requires:` only in Rules, `open:` in any [view], no `defines:` or [profile_base.foundation.pair] group for a self [profile_full.design.interface]'s own items, no `defines:` in a [layout.body], no marker [item] within a [profile_base.foundation.pair] group, and an [opener] that is no [item]; a line missing its [colon] remains an [opener], so an [item] named `defines`, `requires`, `open` or `implements` cannot stand with its name alone over its statement; an unrecognized [view]'s [item]s bear no standard responsibility.
*Rejected* the former implementation-required default in every [view], including an unrecognized one, which gives opaque statements standard meaning; the former bare `implements:` and `ensures:` responsibility [opener]s and explicit marker on every closed [item]; the abbreviated `impl` [profile_base.foundation.pair] [opener] and every stacked [opener]; separate [profile_base.foundation.pair] words by [view]; a [profile_base.foundation.pair] group repeating a self [profile_full.design.interface]'s own what-and-how statements; and `defines:` in a self [profile_full.design.interface] or [layout.body], which gives one responsibility two spellings.
*Formerly* GRAM-3

**GRAM-42. Mark every [reference] with brackets, and nothing else with them.**
*Stated by* [reference], [used] and [no definitions].
*Because* [markdown]'s own forms then mean what they say: a bracketed name is [markdown]'s form of a link waiting for its target, and a code span is code, [literal] text, as engineers already write file names and commands.
*Because* every bracket in Markdown prose is a [reference], so a misspelt one is found, and nothing in [literal] text is ever taken for one.
*Because* brackets delimit a name with spaces, where a sigil would not know where it ends.
*Because* a name that is a verb is used as one, as `[foo]s each`, while the name within the brackets stays as defined, so no [reference] needs English's endings to be resolved.
*Because* a link definition would make [markdown] render each bracketed span of its name as a link.
*Accepting* a [reference] shown as bracketed text wherever [markdown] is rendered as it stands; a form of [markdown] no [layout.source file] may write, as [no definitions] has it; endings read as English and checked by nobody; and unbracketed names in structured values whose own [construct] defines them.
*Rejected* backticks for [reference]s and [literal]s alike, told apart by scope, which lets a misspelt [reference] pass as a [literal]; [literal]s marked by double backticks or a letter, which show as single backticks or a stray letter wherever [markdown] is rendered; a call form, formal punctuation; plurals and possessives alone after the bracket, which bends a sentence around a verb; and the inflected form within the brackets, which asks every resolution for English's endings.
*Formerly* GRAM-4

**GRAM-43. Open each [layout.header], [layout.private header] and [layout.body] with a [lead], a whole paragraph however many lines it runs over.**
*Stated by* [lead].
*Because* a [layout.source file]'s opening paragraph is what a reader meets first, in an editor as on a site, and it is [markdown] with [reference]s, as the rest of the [layout.source file] is.
*Because* a [front] keeps to relations, consumer/provider classifications, [profile_full.naming.alias]es, edition-prelude selection and the module-lead declaration, outside the prose they serve.
*Because* every [layout.body] is then read alike, its [lead] read off its [own text] wherever the [layout.body] stands (GRAM-56).
*Because* a [lead] an editor wraps is still the paragraph the language means.
*Accepting* a paragraph the language places between the [front] and the first [view].
*Rejected* descriptions in a membership file alone, which leaves every [layout.header] undescribed; a description in a [front]; a heading of its own over it; an [item] named as the [layout.source file] it opens, which repeats a name in every [reference] to it; and the [layout.body] at the [layout.package]'s top written with no [lead], which its text alone cannot show.
*Formerly* GRAM-5

**GRAM-6.** *Superseded by* GRAM-44

**GRAM-44. Write every Markdown design file as [view]s over [item] lines within [markdown], with plain ATX headings alone and wholly structured metadata in [toml] instead.**
*Stated by* [markdown], [construct], [section], [view], [view block], [written] and [no empty view].
*Because* a Markdown design file then reads as written wherever that flavour is shown, its tables, task boxes and links among it, and the language's [construct]s stand apart from [markdown]'s own forms, each defined beside it.
*Because* one plain ATX heading form gives prose and [section] boundaries the same syntax, and treating every other form as ordinary text keeps reading within that one grammar.
*Because* the language extends Markdown already, by its [reference]s, and grows by an [item].
*Because* [item]s then read as code does, one level above a programming language, in the fenced block engineers like to read: names in a [column] the eye runs down, a statement starting where the eye lands, with no markup on the line, and a long statement one visual unit.
*Because* headings give the [view block]s what bulk text lacks, a way to navigate, while the [layout.source file] renders in an editor, on a code host and in review tools alike.
*Because* a [view block] is still written by rule, as formal as any list.
*Because* a [layout.header] and a [layout.body] then share one outline, so a reader of one knows where to look in the other.
*Because* a [view] with nothing to hold states nothing, so none is written to keep an outline full.
*Accepting* [column]s kept aligned on every edit, which agents do readily and a formatter can restore; links not clickable within a [view block]; a [view block] shown in monospace on a code host; [markdown] narrower than unrestricted GFM, with a Markdown host allowed to render Setext or another noncanonical ATX form as a heading while Quoll treats the same lines as ordinary text; and pure structured files outside this Markdown form.
*Revisit* the concrete syntax in a dedicated design pass informed by native and document profiles, with Markdown retained meanwhile and no migration scheduled.
*Rejected* CommonMark alone, which reads a table as a paragraph; the complete GFM ATX form, which retains compatibility spellings with no use here; the language's [construct]s found line by line over the whole text, which reads a heading or a bracket within a fenced block otherwise than every renderer does; a [markdown] list, a bold name and its statement on each line, which reads as a document's prose where engineers read code; columns of text alone, with no headings to navigate; a programming language's syntax, statements quoted within braces, formal punctuation that reads as code with strings in it; prose within structured data for design [view]s, the least readable of all; a [markdown] shell for wholly structured metadata, which misstates the file's format; an Illustrations [section] beside the [view]s, which nothing used; and an empty [view] written over an empty fenced block.
*Formerly* GRAM-31

**GRAM-45. Write no [reference] in [literal] text, and let one run over the lines of an [item] or a paragraph.**
*Stated by* [literal] and [reference].
*Because* backticks mark [literal]s, as the `implements [bar]:` that shows how an [opener] is written, and a diagram's notation, a node in brackets, names nothing in scope; as [reference]s, both would be names nobody wrote.
*Because* a [view block] is fenced but is the language's own, so its brackets stay [reference]s, while another fenced block is another language's text.
*Because* a [reference] an editor wraps over two lines is still one.
*Accepting* that a misspelt [reference] within a code span passes as text.
*Rejected* every bracketed span a [reference], code included, which forbids the language's [layout.source file]s to show their own syntax; an escape, `\[`, for a [literal] bracket, which every writer must remember in prose and code alike.
*Formerly* GRAM-7

**GRAM-46. Tell a [view block]'s lines apart by indentation, a group's first line setting where its [item]s start.**
*Stated by* [view block] and [item].
*Because* indentation already says which [item]s a group holds, so it says where the group ends as well: one rule, the one [markdown]'s lists and Python's blocks follow.
*Because* the [item]s outside every group can then stand where they read best, beside the ones they serve.
*Because* one step more indented then has one meaning however wide a writer makes the step, and a [view block] whose names stand alone over their statements reads as written.
*Because* a tab has no [width] the language fixes, so a line opening with one has no indentation to compare.
*Accepting* an [item]'s group resting on its indentation alone.
*Rejected* a group ending only at the next [opener] line or at the [view block]'s end, which pushes the [item]s outside every group before the first; an [opener] for those [item]s, a word which needs none, as one of the others; a blank line ending a group, a meaning a reader cannot see in a long [view]; and a step fixed at two spaces, which turns a group indented by four into lines part of no [construct].
*Formerly* GRAM-8

**GRAM-9.** *Superseded by* GRAM-47

**GRAM-47.** *Superseded by* GRAM-69

**GRAM-69. Write every Quoll-owned structured file and [front] in [toml], declaring explicit renames in `aliases`, prefix-grouped path stripping in `use`, [profile_full.design.interface] `kind`, and self and other implementation through one `implements` list in [layout.header]s, [layout.private header]s and [layout.body]s.**
*Stated by* [toml], [front], [workspace manifest], [modules] and [canonical toml].
*Because* explicit scalar types and a simple table model give tools an exact edit boundary without implicit conversions, anchors or a custom configuration language, while short [manifest]s and [profile_full.naming.alias]es remain comfortable to read and write.
*Because* one structured syntax serves pure [manifest]s, membership, [lock]s and [front] matter, and `+++` keeps that [front] matter distinct from the Markdown it precedes.
*Because* a [workspace manifest] names an edition for the [layout.workspace]'s own files while member [manifest]s name their own, giving [layout.workspace decisions] deterministic grammar and history without making a member's meaning depend on its originating [layout.workspace].
*Because* one [profile_full.naming.alias] mapping handles explicit PURL and qualified-name renames where [reference]s are used, with Package URL versus qualified-[reference] syntax telling the target kinds apart; an unversioned target follows ordinary version updates, while a [selector] target distinguishes simultaneously visible versions.
*Because* a quoted `use` key states a complete abstract prefix once and its TOML string array states exactly the desired relative continuations, retaining each continuation's final segment as its local name without wildcard or brace-expansion syntax.
*Because* a [layout.decisions] or [layout.workspace decisions] uses the same [reference]s, so its [front] admits the same `prelude`, `aliases` and `use` forms and no implementation, inclusion or module-lead declaration.
*Because* the boolean `"module lead" = true` marks the owning [layout.header] where no [layout.body] or default [layout.header] supplies the [lead], without making that [layout.header] a default or moving its [lead] into membership metadata.
*Because* one closed string-valued `kind` declares the consumer/provider distinction beside each [profile_full.design.interface], while one list-valued `implements` form serves [layout.header]s, [layout.private header]s and [layout.body]s: an entry resolving to the declaring [profile_full.design.interface] declares self implementation, every ordinary body-implemented consumer, `default` included, appears in the [layout.body]'s list, and the public-header form joins provider contracts without another relation spelling.
*Accepting* a TOML parser dependency, arrays of tables in generated [lock]s, explicit quoting, two target grammars in the rename table, quoted prefix keys and relative-continuation validation in grouped declarations, alias-only [front]s apart from edition selection in [layout.decisions] and [layout.workspace decisions], qualified-name targets within the declaring file's sight including same-package internal [profile_base.integration.structure.item mapping]s, whose resolution and public [profile_full.publication.exposure] remain the source join's to check, one front-matter boolean whose cardinality is the source join's to check, and consumer/provider, self-implementation and public-implementation declarations whose semantic legality likewise remains the source join's to check.
*Rejected* the former separate `implementation = "self"` key and the restriction of `implements` to [layout.body]s and public [layout.header]s, which state one relation through two keys and file-specific forms; a reserved `self` entry, which is not an [profile_full.design.interface] name; restricting self implementation to action-free consumers, which excludes deliberately public abstract algorithms; YAML, whose broader grammar and implicit typing need restriction and careful canonicalization; JSON, whose hand-facing forms are more verbose and comment-free; splitting TOML and JSON by file kind, which doubles parsers and serializers; comment-enabled JSON variants, whose implementations vary; separate PURL and qualified-name rename mappings, which add structure without expressive power; a flat `use` string array, which repeats each shared prefix; brace groups inside [reference] strings, which add an expansion parser and escaping diagnostics; package-global [profile_full.naming.alias]es, which turn a local [reference] convenience into global naming policy; and descriptions in [modules], which duplicate the owning [lead]s and drift.
*Formerly* GRAM-32

**GRAM-48. Let an active [layout.decisions] [entry]'s optional `*Stated by*` come first and name enacting [profile_base.integration.structure.item mapping]s or other [profile_base.foundation.unit]s, its absence leaving enactment to the current [profile_base.foundation.unit]'s structure, an active [layout.workspace decisions] [entry] carrying its rationale directly with no `*Stated by*`, and a superseded [entry] holding only its ID and successor pointer.**
*Stated by* [entry] and [stated].
*Because* an active [layout.decisions] [entry] then [reference]s the enacting [profile_base.integration.structure.item mapping]s or [profile_base.foundation.unit]s, so that a reader finds where it is enacted without an inventory of non-enacting [profile_base.integration.structure.item mapping]s.
*Because* a choice enacted only by the current [profile_base.foundation.unit]'s structure, native code included, needs no artificial [profile_base.integration.structure.item mapping] or [reference], while another enacting [profile_base.foundation.unit] can be named directly where one exists.
*Because* the [workspace manifest] holds no [item]s, so an active [layout.workspace decisions] [entry] carries its workspace-level rationale directly and the [profile_full.publication.workspace evidence]'s structure enacts its choice rather than a member [layout.package]'s [item] being named as its own statement.
*Because* a line under a word, `*Taken by*` among them, is found by its opening, whatever lines an active [entry] holds.
*Because* a superseded [entry] states no current [item]s or choice, so its ID and `*Superseded by*` pointer stand alone on one titleless line.
*Accepting* a line under a word wrapped over two lines, its second taken as what was decided; optional `*Stated by*` where unit structure alone enacts a choice; and [profile_full.design.interface] or other unit [reference]s where they identify enactment without [profile_base.integration.structure.item mapping] inventories.
*Rejected* requiring `*Stated by*` of a [layout.workspace decisions] [entry], which gives workspace-level membership and coordinated-publication rationale no valid stating [item] of its own; requiring `*Stated by*` where only unit structure enacts a choice, or limiting it to [profile_base.integration.structure.item mapping]s, which forces artificial [reference]s and loses interface-level ownership; a separate Implemented by field, which duplicates enactment already expressed by unit ownership and `*Stated by*`; and omitting `*Stated by*` where another enacting [profile_base.foundation.unit] should be identified, which loses which unit enacts the choice.
*Formerly* GRAM-10

**GRAM-12.** *Superseded by* GRAM-49

**GRAM-49. Write every example with made-up names, allowing domains reserved for examples.**
*Stated by* [examples].
*Because* a made-up name reads as one wherever programming is written, so an example is never taken for a [reference] to something real, and none goes stale when the [layout.package] renames what it would have shown.
*Because* [literal] text holds no [reference] (GRAM-45), so a real name within it escapes every resolution of [reference]s, while a made-up one stays an example wherever it stands.
*Accepting* a set of made-up names rather than four fixed names, and reserved example domains such as `acme.example` where an example needs a domain.
*Rejected* real names in examples, which go stale unseen when what they name is renamed; names the language reserves, except domains reserved for examples, which would take names from every [layout.package]; and a real [reference] in place of an example, which shows it as its link, never as it is written.
*Formerly* GRAM-33

**GRAM-50. Keep a [view block]'s lines within 100 [column]s.**
*Stated by* [width].
*Because* 100 is the line length common formatters and widely followed style guides keep, so a [view block] reads as the code its readers write.
*Because* a [view block]'s writer wraps each statement at its [column], which no editor's soft wrap keeps, so a [view block] needs a [width] of its own.
*Accepting* [view block]s wrapped at two [width]s, until each is next rewritten.
*Revisit* when the language lets a [layout.package] set its own [width], as a formatter's line length is a repository's own setting.
*Rejected* 92, one [column] more than the widest line in the language's first sketch, a number with no reason; 80, which would rewrap nearly every [view block]; and no limit, under which a long line wraps to the margin in an editor and scrolls sideways on a page.
*Formerly* GRAM-13

**GRAM-51.** *Superseded by* GRAM-65

**GRAM-65. Align statements by adaptive [alignment.alignment class]es selected within [alignment.alignment scope]s, with exact [alignment.required start]-based [column]s and deterministic extreme-name [alignment.placement], and keep a [construct] written against a writer's rule readable as that [construct].**
*Stated by* [alignment.required start], [alignment.alignment scope], [alignment.alignment class], [alignment.class choice], [alignment.placement], [alignment.continuations], [alignment.preserved breaks], [slips] and [alignment.alignment slips].
*Because* bounded classes align similarly sized names without unconstrained per-item starts or excessive padding, while exact longest-member [column]s avoid padding added only for separation.
*Because* selecting contiguous partitions globally makes class count, separation, padding and deterministic tie-breaking independent of source order, with the six-column spread bounding each member's extra separator to eight spaces.
*Because* existing groups and contiguous ungrouped runs give alignment its structural boundaries, while ignoring blank lines keeps presentation-only spacing from changing class membership.
*Because* the smallest-fitting-class fallback and final item-indentation-plus-two fallback avoid preventable [width] breaches without letting extreme names distort class formation.
*Because* preserving compliant line breaks limits rewrapping to statements whose [alignment.placement] or [width] requires it.
*Because* structural checking can recompute the complete [alignment.placement] while [slips] and [alignment.alignment slips] keep a writer's spacing or structural error from changing what the source says.
*Accepting* deterministic class boundaries that can change when membership changes, adjacent classes whose separation can remain below four when the selected class count cannot achieve more within the spread bound, unusually wide scopes with four or more classes, several extreme names sharing a fitting class rather than their own later class, and an extreme name or unbreakable chunk that still overflows every fallback; a formatter and structural checker must agree on class construction, [alignment.placement] and [alignment.continuations].
*Rejected* unconstrained per-item statement starts; one global [column] for a whole [view block] or one unconditional [column] per group, which either admit no readable overflow or force unrelated exceptions; greedy or fixed-band classes, which choose inferior or arbitrary boundaries; spread limits of four, five, eight or twelve, which fragment ordinary layouts or permit excessive padding; whole-view scopes or blank-line-separated scopes; zero or eight-column minimum separation, separation prioritized over class count, or a fixed three-class cap; preserving arbitrary inline or next-line [alignment.placement], requiring every statement inline, checking [alignment.continuations] alone, or making alignment part of [item] recognition.
*Formerly* GRAM-14

**GRAM-66. Expose statement alignment as a named [layout.header] of the grammar [profile_base.foundation.module], independently of its basic grammar.**
*Stated by* [alignment].
*Because* independent [profile_full.design.interface]s let parsing, meaning, [reference] and rendering consumers use basic grammar without class selection, while formatting and alignment checking select the additional contract.
*Because* a named [layout.header] in the existing [profile_base.foundation.module] keeps notation and [profile_full.intent.decision entry]s together without a new membership boundary or a second [profile_full.intent.decision entry] history.
*Accepting* consumers of complete notation selecting both public [profile_full.design.interface]s, no inclusion or aggregate [profile_full.design.interface] joining them implicitly, and alignment [profile_full.intent.decision entry]s remaining beside the other grammar [profile_full.intent.decision entry]s; future tool command and process boundaries remain unsettled.
*Rejected* alignment in the default grammar, which mixes basic parsing with formatting policy; and a separate alignment submodule, which adds membership, [profile_full.publication.exposure] and decision-history joins out of proportion to one notation concern.

**GRAM-52.** *Superseded by* GRAM-70

**GRAM-70. Head each standard [section] as the language names it, once, admit another second-level [section] with a first fenced block as an unrecognized [view], and let every [entry] stand under any heading of an [entry] file.**
*Stated by* [section], [view] and [written].
*Because* the standard [view] kept is the first, which nothing after it changes, and a second would split one [view]'s [item]s over two fenced blocks.
*Because* an unrecognized [section] with a first fenced block supplies the concrete [view] and [view block] whose spelling, statements and [item]s are preserved as opaque.
*Because* a [view]'s [section] then holds its [view block] alone, so no prose, table or second fenced block beside it states what its [item]s do not, while nonstandard prose without a fenced block remains ordinary text and opens no [view].
*Because* a heading in an [entry] file then costs its own line, and leaves every [entry] and [reference] under it as written.
*Accepting* a second Structure, Flow or Rules heading opening no [section] and never being reclassified as opaque; an unrecognized heading with no fenced block opening no [view]; and a line part of no [construct] for each heading a writer groups [entry]s under.
*Revisit* when a [layout.package]'s [layout.decisions] need grouping.
*Rejected* the former rule that every nonstandard second-level heading opens no [section], which leaves an unrecognized declared [view] without concrete [profile_full.design.view occurrence] or [profile_full.design.view membership]; a second standard heading treated as opaque; an explicit opaque-view marker or [front] declaration; a canonical-only mapping around grammar that expressly opens no [section]; every line under an [entry]-file heading part of no [construct], which loses a whole [entry] file's [entry]s to one heading; and a heading grouping [entry]s as a [construct] of its own, which no [entry] file needs, its [entry]s standing in the order taken.
*Formerly* GRAM-15

**GRAM-53. Mark an [item] or an [entry] with free [label]s at the end of its last line, each word running to the next space.**
*Stated by* [label].
*Because* it is what code already gives people, as a task marker in a comment or a [label] on an issue: a free word costs nothing to learn, and one search finds every [item] it marks.
*Because* a [label] at the end of what it marks is found in the [layout.source file], where engineers read, while a `#` within a sentence stays the text it is.
*Because* a [label] is then the word its writer wrote, as `#foo-bar` is, whatever its characters.
*Accepting* that free [label]s drift into a vocabulary of their own, which a team may settle by convention.
*Rejected* none in the [layout.source file]s, marks on a rendered page alone, while engineers read files; [label]s listed in a [manifest], a mark away from what it marks; any `#` word a [label], wherever it stands, which turns a number in a sentence into one; and a word of letters alone, which cuts `#foo-bar` short.
*Formerly* GRAM-16

**GRAM-54. Write an ID as a mnemonic of ASCII letters, digits and hyphens, a hyphen and ASCII digits, and take a bare one of its [entry] file's own mnemonic as a [reference] where nothing joins it to what stands beside it.**
*Stated by* [entry] and [reference].
*Because* an [entry] citing another of its [entry] file is then checked to cite one that exists, a misspelt ID being a [reference] that lands on nothing rather than text.
*Because* an ID is distinct enough to need no brackets, its [entry] file's own mnemonic telling it from text of its shape, as `UTF-8`.
*Because* an ID then holds no space, full stop or asterisk, so where it ends in an [entry]'s first line is never in doubt, and a mnemonic with a segment of its own is still an ID.
*Because* an ID whose number opens a longer one, or which ends or opens a longer ID, is never taken out of it, while one followed by `'s` or a full stop still is a [reference].
*Accepting* that another [entry] file's ID, cited in an [entry], stays text.
*Rejected* IDs as plain text, under which a citation of one that does not exist goes unseen; IDs in brackets, spending them where no name in scope is meant; a mnemonic of capital letters alone, which is narrower than what writers write; and any match of an ID's characters, which takes one out of a longer ID.
*Formerly* GRAM-17

**GRAM-55. Name the language's [construct]s as one family, [construct], below its members.**
*Stated by* [construct].
*Because* this part uses the word itself, so it defines it, its members listed beside their own [item]s and kept in step as one is added.
*Because* a family is then an [item] like any other, a thing that is one of several, as an enum is in a programming language, so the language needs nothing new for it.
*Because* [written] then makes a line outside every member a fault.
*Rejected* the word left plain, read by inference; a name for the family declared in the [front] of each [layout.source file] using it, which leaves it undefined for whoever reads that [layout.source file]'s [layout.header]; the family defined by whatever reads the [construct]s as its own [item] stating it is one of this part's, a second list kept in step by hand; and the members spelt out wherever the family is meant.
*Formerly* GRAM-19

**GRAM-56. Read every [construct] off one [layout.source file]'s [own text], apart from what it means; let only a rule for writers rest on the [layout.package].**
*Stated by* [own text].
*Because* whoever writes a [layout.source file], person or agent, relies on how it is written, so it is stated where writers read it, apart from what a [layout.source file] means, which is another thing, read from many [layout.source file]s at once.
*Because* a [layout.source file]'s form then rests on its text alone, so any tool reads one [layout.source file] by it, and a fault of meaning is found as what it is rather than as a line malformed.
*Because* a rule for writers asks what a writer, who sees the [layout.package], can keep, while what a [layout.source file] holds stays readable without it.
*Because* whatever reads for meaning then uses this part and is never used by it, so the two are stated in order.
*Rejected* how a [layout.source file] is written left to whatever reads it, hidden from those who write; form and meaning in one [layout.header], which whoever needs either must take whole; and a [construct] resting on more than one [layout.source file]'s text, as whether a [layout.body] stands at the [layout.package]'s top, which one [layout.source file]'s text cannot show.
*Formerly* GRAM-20

**GRAM-57. Open each [item] with its name and each [entry] with its ID, the IDs of one [entry] file sharing a mnemonic no other uses.**
*Stated by* [item], [entry] and [unique].
*Because* a bare ID is then read within its own [entry] file alone, its mnemonic showing which that is (GRAM-54).
*Formerly* GRAM-22

**GRAM-25.** *Superseded by* GRAM-37

**GRAM-37.** *Superseded by* GRAM-58

**GRAM-58. Write every use of a name in scope as a [reference], with the optional `prelude` of each [layout.source file] selecting [profile_full.naming.prelude names] under its own [profile_full.publication.edition identity].**
*Stated by* [reference], [front], [used] and [stated].
*Because* one visibly bracketed spelling then serves every intended [reference] to a mapped [profile_base.integration.structure.item mapping], while the same words in another sense remain ordinary English and no separate lexical family or inflection rules acquire hidden model meaning.
*Because* one optional list-valued key expresses the selection preserved by [profile_full.naming.prelude names] in the file where its [reference]s stand, without a second package-level reading input or inheritance chain; grammar recognizes its form but holds no binding targets or fixed name list.
*Because* [layout.package] and [layout.workspace decisions] use the same per-file selection and supplied bindings, removing the former special [layout.workspace] exception; independent [profile_full.publication.workspace evidence] and [profile_full.publication.membership evidence] preserve the [layout.workspace]'s own [profile_full.publication.edition identity] and every member's own without inheritance.
*Accepting* heavier punctuation in prose, per-file default, disabled and selective declarations in [layout.package] and [layout.workspace files] alike, removal of the core-word [construct] and its special capitalization and inflection handling, and no canonical syntax imposed on native representations.
*Rejected* the six bare core words, which give ordinary English hidden model meaning; retaining bare and bracketed canonical spellings together, which preserves a lasting style split; a broader extensible lexical vocabulary, which expands the special namespace before concrete consumers justify it; grammar-owned model targets, which collapse own-text reading into semantic resolution; the former no-edition, no-prelude [layout.workspace] exception, which leaves durable [layout.workspace] notation without an explicit authority and preserves a second rule; using a [layout.workspace] edition as a member default, which contradicts independent [profile_full.publication.edition identity] and [profile_full.publication.membership evidence] declarations; and reinterpreting an existing edition's spelling in place, which makes already written source nondeterministic.
*Formerly* GRAM-38

**GRAM-59. Keep how [layout.tests] are written open until a [layout.package] has some.**
*Stated by* [tests].
*Because* no [layout.package] yet has [layout.tests].
*Rejected* their form designed now; and their form left out of the definition.
*Formerly* GRAM-26

**GRAM-60. Give each [item] of a [layout.source file] a name of its own, but under `implements` lines of a [layout.body] or public [layout.header] whose [reference]s differ.**
*Stated by* [one name].
*Because* a name standing alone then names one [item] of its [layout.source file], wherever it is written there.
*Because* a [layout.body] or consumer [profile_full.design.interface] carrying out two [layout.header]s that each hold an [item] of one name holds an [item] for each, each written bare under its own `implements` line; whether two differing [reference]s name different things is the meaning's (GRAM-56).
*Accepting* that two [item]s of one [layout.body] or public [layout.header] may share a name, told apart by the `implements` line each stands under.
*Rejected* two [item]s of one name under `implements` lines with the same [reference], as in two [view]s, which would make two [item]s carry out one.
*Formerly* GRAM-28

**GRAM-61. Write the root's full direct-and-transitive resolution as exact [lock] entries, with [layout.content hash]es, [release tag]s and one or more resolved Git sources written by [source locator]s.**
*Stated by* [lock], [release tag] and [source locator].
*Because* the exact selected [selector], full commit and [layout.package] hash fix what the root checked, while the [source locator] and matched tag or requested committish explain how to find the same source again.
*Because* the last `@` parts location from request, and the explicit `.git` repository boundary or either GitHub owner-and-repository shorthand, host-qualified or hostless, makes the following [layout.package] path unambiguous; the examples show the same nested [layout.package] path at a branch and at a release, the hostless form equivalent to the host-qualified one.
*Because* a [release tag] gives the selected stable or prerelease semantic version one canonical spelling, alone at the repository root or prefixed by the below-root [layout.package] path; release and development entries share one shape apart from this release-only tag, and mirrors can differ in [source locator] and commit without changing the expected [layout.package] hash.
*Because* `1220` followed by 64 lowercase hexadecimal digits writes the SHA-256 multihash's algorithm and length around the outer dirhash digest, not a replacement for the specified summary serialization.
*Accepting* verbose arrays of tables, transitive entries repeated across independent root [lock]s, and no [lock] entry for a workspace-local working tree substituted at head.
*Rejected* direct entries alone recursively governed by dependency [lock]s, which prevents consumer-level reconciliation; partial [selector]s in a [lock], which leaves the selected graph unfixed; a hash in the public [manifest], which mixes resolution into declaration; machine-specific [layout.workspace] [layout.path]s in a [lock]; an unmarked repository boundary or general host probing, which makes the [layout.package] path uncertain; an untyped tag string, which admits inconsistent or non-release values; [literal] as the tag's type, which confuses Markdown text with structured tag syntax; and a tag on a development source, which has no matched [release tag] to record.
*Formerly* GRAM-29

**GRAM-62.** *Superseded by* GRAM-67

**GRAM-67.** *Superseded by* GRAM-74

**GRAM-74. Write [profile_base.foundation.item]-level [realization attachment]s as `#n=<ref>` or `#n(<realization>)=<ref>` and native [profile_base.integration.references.occurrence]s as `[n:<ref>]` or `[n(<realization>):<ref>]`, with shared optional [profile_full.composition.realization alias]s, [profile_base.foundation.module]-relative unaliased resolution and unexercised external, rootless and capability declaration forms left open.**
*Stated by* [external realization form], [rootless realization form], [realization capability form], [realization attachment] and [native reference].
*Because* `=` assigns a [profile_full.composition.realization attachment] while `:` introduces an [profile_base.integration.references.occurrence]'s [native locator] namespace, preserving the distinct [profile_full.composition.semantic] relations without making an [profile_base.integration.references.occurrence] a [profile_full.composition.realization attachment] or a [profile_full.composition.semantic] dependency.
*Because* unaliased locators remain stable when alternative [profile_full.composition.realization]s arrive, while a [profile_full.composition.realization alias] intentionally selects one [profile_full.composition.realization] and unsupported, incapable or ambiguous native resolution remains explicit rather than selecting a default.
*Accepting* repeated [profile_full.composition.realization attachment] markers, opaque per-profile locators, other [label]s remaining free-form, native ecosystems retaining their own grammars and locks, and no provider protocol or unexercised declaration schema being designed here.
*Rejected* the former native overlay and structured native-link open forms, one shared marker for [profile_full.composition.realization attachment]s and [profile_base.integration.references.occurrence]s, mandatory [profile_full.composition.realization alias]es whenever alternatives exist, exact native revisions in either marker, native-provider-owned [profile_full.composition.semantic] [profile_full.composition.realization attachment], and concrete external, rootless or capability fields without a consumer.
*Formerly* GRAM-62

**GRAM-63.** *Superseded by* GRAM-73

**GRAM-73. Write fully qualified [structural locator]s and opaque [profile_base.foundation.module]-relative [native locator]s with shared `@interface` and `@body` [projection]s, and each [profile_base.foundation.module]'s meaningful N:M relations as a [target map] whose entries carry exactly stable `id`, nonempty `sources` and `targets`, plus optional `realization` or `member` only where location cannot infer the binding.**
*Stated by* [projection], [native locator], [structural locator], [target mapping] and [target map].
*Because* structural designations identify private [profile_full.composition.semantic] units without creating public [reference]s, while [native locator]s stay opaque to this grammar apart from the two shared [projection]s and resolution remains with the selected native provider.
*Because* one stable [target mapping] preserves coherent many-to-many source and target sets, with positive target membership determining derived status and bounded writes and unlisted [profile_full.composition.native] units remaining authoritative.
*Because* optional [profile_full.composition.realization] and [profile_full.composition.realization member] bindings keep ordinary maps concise without hiding an unresolved or ambiguous inference, and no authority, evidence, input, digest or lock field duplicates operation-local evidence.
*Accepting* whole-[profile_base.foundation.module] and [profile_base.foundation.item]-continuation sources, whole or projected [profile_full.composition.native] targets, mixed-authority [profile_full.design.body] generation behind an authoritative native [profile_full.design.interface], independent [profile_base.foundation.module]-local maps, and granular exclusion shorthand remaining open until a consumer demonstrates it.
*Rejected* the former open common realization record, source-side assembly, separate target declaration, mandatory target lock or persistent digest registry, mandatory bindings on every [target mapping], one-to-one [profile_base.foundation.module] mirroring, separate [profile_full.design.interface] and [profile_full.design.body] [target mapping]s that merely narrate agent workflow stages, authority selectors, per-profile [projection] spellings, sources-only inference and designing granular exclusions now.
*Formerly* GRAM-35

**GRAM-64. Declare exposed names and paths in an `exposes` table in an existing [layout.header] or [layout.private header].**
*Stated by* [front].
*Because* an [profile_full.publication.exposure] belongs to the existing [profile_base.integration.structure.module mapping] whose sight covers its target, so its declaration needs no additional [layout.source file] or duplicated contract.
*Because* one TOML mapping gives each exposed name or dotted path one exact target spelling, using the existing [reference] form and quoted dotted keys rather than another path grammar.
*Accepting* intermediate declarations in [layout.private header]s and several paths for one target; an [profile_full.publication.exposure] creating no [profile_base.integration.structure.module mapping] or [profile_base.integration.structure.item mapping]; no `exposes` key in a [layout.body], [layout.decisions] or [layout.workspace decisions]; the existing `includes`, `implements`, `prelude`, `use`, `aliases` and module-lead forms keeping their own contexts, with `includes` neither renamed nor made an [profile_full.publication.exposure] declaration; and target resolution, path uniqueness, sibling-name uniqueness and root reachability remaining outside this grammar.
*Rejected* one facade [layout.header] per [profile_full.publication.exposure], which creates a second contract and competes with a same-named [profile_base.integration.structure.module mapping]; and a central [profile_base.foundation.package] [profile_full.publication.exposure] manifest, which separates an [profile_full.publication.exposure] from the [profile_base.integration.structure.module mapping] sight that authorizes it.
*Formerly* GRAM-36
