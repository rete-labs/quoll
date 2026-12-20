+++
prelude = []
+++
**LAYOUT-21. Lay a [package] out as one directory, with the directories below its top, and say each [source file]'s kind in its name.**
*Stated by* [package], [manifest], [modules], [lock], [target map], [header], [private header], [body], [decisions] and [source file].
*Because* a name says what a [source file] is, as `.h` and `.c` do in C, so a person browsing a directory or a row of tabs sees each one's kind without opening it.
*Because* each [source file] then has one kind, read whole, its history the history of one thing.
*Because* the [body] and the [decisions] stand apart, so rewriting a [body] whole never touches the [decisions].
*Accepting* that the [package]'s top holds [source file]s of several kinds side by side, told apart by suffix alone; and a directory and a few files however little it holds.
*Rejected* a fixed name per kind in every directory, whose files share their names everywhere and are not told apart in tabs; one file per directory with a section per kind, from which one kind is read only by cutting it out of a file holding others; [header]s apart with the [body] and the [decisions] in one file, which rewriting the [body] would touch; any file holding any number of kinds, many ways to store one thing; a directory's files beside its siblings', as Rust's `foo.rs` beside `foo/`, which scatters them among others'; a file in every directory stating each of its files' kinds, with the suffixes as well, which states each kind twice and needs a check to keep the two equal; kinds declared in each file's [grammar.front] matter, learnt only by opening every file; a default arrangement that a file in a directory overrides, two ways to learn a file's kind; and any other way to lay a [package] out, each one a second way for every reader and tool to learn.
*Formerly* LAYOUT-1

**LAYOUT-2.** *Superseded by* LAYOUT-22

**LAYOUT-22.** *Superseded by* LAYOUT-40

**LAYOUT-40. Use `package.quoll.toml` for the [package]'s public [manifest] alone, leaving every native [package]'s manifest and metadata authorities with its ecosystem.**
*Stated by* [manifest] and [profile scope].
*Because* the [manifest] is the public [source file] standing for its semantic [package], while [profile_full.composition.realization declaration]s belong to that [profile_full.composition.semantic] source and require no competing native back-reference or Quoll-specific native file.
*Accepting* the compound suffix marking Quoll ownership beside another ecosystem's metadata and independent native manifests, resolvers and locks.
*Rejected* the former same-named native overlay marker, a canonical metadata mirror beside every native manifest, [profile_full.composition.realization] ownership by a native artifact, and imposing canonical storage or inheritance rules on a native [package].
*Formerly* LAYOUT-18

**LAYOUT-23. Say what a [package] is on disk in the language's own notation, and leave how a tool finds it to the tool.**
*Stated by* [path].
*Because* every tool that reads a [package] relies on what this part states, so it holds no one tool's choices, while how a tool reads the disk changes with the tool and the operating system, and nobody writing a [package] relies on it.
*Because* the language then depends on no file-system library, and a [package] reads alike on every system.
*Rejected* stating, beside the [package], how a tool lists directories, what it does with a link, in what order it hands things over, and what it reports when the disk fails it, which binds every tool to one tool's choices and tells a writer nothing a writer relies on; and the file system's own [path]s, which differ from one system to the next.
*Formerly* LAYOUT-3

**LAYOUT-24. Tell each [source file]'s kind by its name and [path], reading no file.**
*Stated by* [kind by name].
*Because* a kind read off a name is seen at a glance, by a person in a directory's listing and by any tool, which reads no file to learn it.
*Because* a [source file] then counts wherever it stands, so one standing where it should not is found rather than missed.
*Rejected* every file read to learn its kind, which reads what nothing uses; and only the directories some file names, which needs that file read first and leaves a [source file] standing outside them unseen.
*Formerly* LAYOUT-4

**LAYOUT-25. Leave out of a [package] everything whose name opens with `.`, with all it holds.**
*Stated by* [package].
*Because* the [package] then holds what its writers keep, while what tools and systems keep beside it, as a repository's `.git`, stays out.
*Accepting* that a file its writer names with a leading `.` is never part of a [package].
*Rejected* taking in everything found, which takes a repository's `.git` into the [package].
*Formerly* LAYOUT-5

**LAYOUT-26. Stand each fixed package or workspace file at the top of the [package] or [workspace] it describes, and each [target map] in its owning [profile_base.foundation.module]'s exact directory.**
*Stated by* [top only].
*Because* each fixed name then makes one [source file] of the unit whose top holds it, so no second [manifest], [modules], [lock] or [workspace] file stands below that top, while [profile_base.foundation.module]-local maps follow their explicit logical-to-physical mapping rather than a package-top target registry.
*Rejected* finding fixed files by their names anywhere, which makes a second [manifest] of one below the top; and a package-top [target map] serving non-root [profile_base.foundation.module]s, which separates a mapping from its owning [profile_base.foundation.module].
*Formerly* LAYOUT-6

**LAYOUT-27. Match a name against the language's names for its kinds exactly, case included.**
*Stated by* [exact case].
*Because* each kind is then said by the one way the language writes it, on every operating system alike.
*Accepting* that on a disk that ignores case, a [manifest] misspelt in case is no [source file].
*Rejected* ignoring case, under which one directory could hold two [manifest]s.
*Formerly* LAYOUT-7

**LAYOUT-28. Read a name ending in `.private.h.md` as a [private header]'s.**
*Stated by* [private suffix].
*Because* `.private.h.md` is a suffix of the language's own, so a file bearing it is read by it, as its writer marked it, and every file so marked is found as a [private header].
*Rejected* reading `foo.private.h.md` as a [header] whose [stem] is `foo.private`, which drops the language's own suffix silently, the file read as of another kind than its writer marked.
*Formerly* LAYOUT-8

**LAYOUT-29. Keep the [tests]' kind of [source file] open until a [package] needs it.**
*Stated by* [tests].
*Accepting* a kind of [source file] still to come, which [kind by name] tells apart, so that whoever must not read the [tests] can be kept from them by rule.
*Rejected* their kind, names and place designed now.
*Formerly* LAYOUT-10

**LAYOUT-11.** *Superseded by* LAYOUT-30

**LAYOUT-30. Keep a [workspace] unnamed, with each member [package] in a directory of its own.**
*Stated by* [workspace].
*Because* each [package]'s top is then one, and every file below it belongs to that [package] alone, while the [workspace]'s own directory is all the identity the maintenance unit needs.
*Because* a [workspace] publishes nothing and nothing within a [package] needs to name it as a value.
*Accepting* an explicit membership list and fixed [workspace] files, without a second naming scheme for the group.
*Rejected* [package]s within one another's directories, under which one file would stand in two [package]s; a model-level [workspace] name before anything consumes one; and leaving the maintenance unit's fixed files open, which prevents deterministic discovery.
*Formerly* LAYOUT-19

**LAYOUT-31.** *Superseded by* LAYOUT-39

**LAYOUT-39. Keep [profile_full.composition.realization declaration]s in the [profile_full.composition.semantic] [manifest] and derived-unit relations in current [profile_base.foundation.module]-local [target map]s, with native generation and compilation remaining downstream activities rather than storage kinds.**
*Stated by* [source file] and [profile scope].
*Because* the semantic [package]'s existing public metadata owns its [profile_full.composition.realization declaration]s, while current [profile_base.foundation.module]-local [canonical.target mapping]s carry derived-unit relations and no second source-side declaration file supplies another authority.
*Accepting* [profile_full.composition.realization declaration]s with no generated targets, [target map]s without another source-side declaration artifact, and native [package]s with no Quoll-specific addition.
*Rejected* the former authoritative-source assembly file and its open filename, treating agent generation or native compilation as a storage kind, and requiring an empty declaration artifact where no derived target exists.
*Formerly* LAYOUT-12

**LAYOUT-32.** *Superseded by* LAYOUT-37

**LAYOUT-37. Name each [body] and [decisions] below the top after the last step of its owning logical [profile_base.foundation.module] path, however that path maps to a physical directory, and hold one of each at most in that directory.**
*Stated by* [stem] and [one each].
*Because* a [body] or a [decisions] opened alone, or among others in tabs, then shows by its name which logical [profile_base.foundation.module] owns it, while co-location and physical-directory moves do not rename the semantic artifact.
*Because* a free [stem] names nothing its logical [profile_base.foundation.module] does not, and lets the two disagree.
*Because* at the [package]'s top the directory is freely named, as [package] has it, so its name can fix no [stem] there.
*Because* a directory holding one of each keeps every [source file] whole and read whole, while independently optional files let a [profile_base.foundation.module] maintain only the artifacts carrying real facts.
*Accepting* a [stem] that changes whenever its logical [profile_base.foundation.module]'s name changes, no rename on a physical move alone, and a check of the mapping-selected placement.
*Rejected* the former physical-directory basename as the [stem], which makes storage location change semantic artifact naming; a free [stem]; a fixed [stem] in every directory, as `body.md`, whose files are not told apart in tabs; and several [body]s or [decisions] in one directory, a directory divided into files.
*Formerly* LAYOUT-14

**LAYOUT-33. Hold a [manifest] in every Quoll source [package].**
*Stated by* [one manifest].
*Because* the [manifest] is the public file by which a [package]'s top is known, so every Quoll source [package] holds the one file that stands for it; a native [package]'s overlay is not this [manifest].
*Formerly* LAYOUT-15

**LAYOUT-34.** *Superseded by* LAYOUT-38

**LAYOUT-38. Separate public [package] metadata, optional non-root logical-to-physical [profile_base.foundation.module] mapping, required dependency resolutions and [workspace] membership into fixed files, using the `.quoll.toml` suffix for structured metadata, with [workspace decisions] optional where no workspace-level rationale exists, and keep those rules within the Quoll source profile.**
*Stated by* [modules], [lock], [workspace manifest], [workspace decisions], [one modules], [one lock], [workspace files] and [profile scope].
*Because* fixed names let people and tools discover each unit and each kind of statement without searching arbitrary directories, while separate public and private files keep internal structure out of the published surface.
*Because* the compound suffix leaves the artifact kind first, marks Quoll ownership unmistakably beside another ecosystem's metadata, and remains an ordinary structured-data suffix for generic tools.
*Because* a root-only [layout.package] has no non-root mapping to record and therefore needs no empty [modules], while the ordinary committed [lock] remains required for every root [package].
*Because* [workspace decisions] keep the established [grammar.entry] file kind rather than giving a structured [manifest] two unrelated grammars, and the file appears with the first workspace-level rationale instead of being kept empty.
*Because* a native [package] retains its own manifest, resolution, lock and release/source metadata authorities rather than inheriting the canonical [modules], Quoll [lock], pseudo-version or Markdown file rules.
*Accepting* longer filenames, no [modules] file for a root-only [layout.package], independently optional real [profile_base.foundation.module] artifacts, a committed [lock] for every root [package], no empty [workspace decisions] file where none has anything to record, and native [package]s without canonical metadata files.
*Rejected* the former mandatory [modules] file for every [package], which forces empty metadata where no non-root [profile_base.foundation.module] exists; a mandatory [target map] lock or generated-module lock beside the ordinary [package] [lock]; generic structured filenames that blend into a mixed directory; a `quoll.` prefix or hyphenated abbreviation, which trade readable kind names for grouping or brevity; one [manifest] mixing public and private material; a [workspace] [lock] competing with each [package]'s own resolution; one [workspace] file mixing membership with [grammar.entry]s; a mandatory empty [workspace decisions] file, which adds ceremony without a statement; and imposing the canonical metadata, [lock] or Markdown rules on every native [package], which creates a second authority and pre-empts its profile.
*Formerly* LAYOUT-16

**LAYOUT-35. Hash exactly the selected Quoll source [package]'s portable regular files with Go `dirhash.Hash1` and a SHA-256 multihash, rejecting content that cannot restore consistently across supported systems.**
*Stated by* [content hash].
*Because* the canonical [package] is the publication unit for this profile, so hashing its own [path]s and raw blob bytes verifies the same delivered text from a mirror or extracted cache independently of repository history, neighboring content and archive metadata.
*Because* the established summary algorithm specifies each file digest, two spaces, the UTF-8 `/` [path] and a newline before the outer SHA-256 digest, while the community [multihash specification](https://github.com/multiformats/multihash) assigns `0x12` to SHA-256 and uses `0x20` for the 32-byte digest length, without replacing the summary serialization.
*Because* raw bytes and portable [path]s avoid line-ending, filter and separator differences, while rejecting executable and special modes, symlinks, gitlinks, case collisions and Windows-reserved names prevents a tree that hashes on one system but cannot restore safely on another.
*Accepting* rejection of non-portable [package]s at resolution, independent implementations checked against shared test vectors, and native [package]s retaining their own release and source metadata rather than inheriting this digest rule.
*Rejected* preserving executable or symlink metadata, which creates platform differences without a demonstrated text-source consumer; NAR, Git tree objects, canonical TAR and a custom binary serialization, each retaining unwanted metadata, requiring new normalization or inventing a format without an interoperability advantage; hashing the whole repository or an archive; and imposing this canonical content digest on every native [package].
*Formerly* LAYOUT-17

**LAYOUT-36.** *Superseded by* LAYOUT-41

**LAYOUT-41. Place an independently optional `target-map.quoll.toml` in each mapped [profile_base.foundation.module]'s exact physical directory, present only for its current meaningful [canonical.target mapping]s and never as an empty package-top registry.**
*Stated by* [target map], [source file], [top only], [map when derived] and [profile scope].
*Because* [profile_base.foundation.module] locality lets physical co-location infer ordinary [profile_full.composition.realization] and [profile_full.composition.realization member] bindings while fully qualified [profile_full.composition.semantic] sources and [profile_base.foundation.module]-relative native targets preserve N:M relations across independent native [profile_base.foundation.module] structures.
*Because* positive target membership supplies derived status and bounded write sets, while unlisted [profile_full.composition.native] units remain authoritative and authority transfer removes current entries without erasing [profile_full.composition.semantic] identity or history.
*Accepting* a root [profile_base.foundation.module]'s map at the [package]'s top, no map for a [profile_base.foundation.module] without current [canonical.target mapping]s, mixed authoritative and derived [profile_full.composition.native] units, and operation-local exact [profile_base.integration.packages.state]s or digest caches without a target lock.
*Rejected* the former derived-target package-top realization record and its open filename, one package-top map for every [profile_base.foundation.module], a mandatory empty map, a persistent target lock or digest registry, native overlay metadata, scattered per-file replacement annotations, and imposing this canonical file kind on a native [package].
*Formerly* LAYOUT-20
