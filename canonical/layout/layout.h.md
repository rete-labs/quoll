+++
kind = "consumer"
implements = ["default"]
prelude = []
+++
How a [package] lies on disk, for whoever writes one and for any tool that reads one: its portable [path]s and [workspace], the Quoll source profile's [source file]s and their kinds as [kind by name] tells them, optional [profile_base.foundation.module]-local [target map]s, and that profile's [content hash].

## Structure

```
  package  a directory, freely named, and every directory below it, with the files standing in each;
           anything whose name opens with `.` is left out, with all it holds
  workspace     an unnamed directory holding [package]s, each in a directory below its top, none
                within another's; its directory alone identifies it
  path     where a directory stands in a [package] or [workspace]: the names of the directories
           leading to it from that top, in order, joined by `/`, as `foo/bar`, the top's own being
           empty; the same on every system, and never a file system's own [path], which a tool maps
           it onto; a file stands at the [path] of the directory holding it

  manifest      in the Quoll source profile, the public file named `package.quoll.toml` at
                the [package]'s top
  modules  in the Quoll source profile, the private file named `modules.quoll.toml` at the
           [package]'s top, mapping each non-root [profile_base.foundation.module]'s logical path to
           the package-relative physical directory whose real [header], [private header], [body] and
           [decisions] artifacts that [profile_base.foundation.module] owns; each of those artifacts
           is independently optional, recognized only where it stands in the exact directory its
           [profile_base.foundation.module]'s mapping selects, and none is synthesized to complete a
           file set
  lock     in the Quoll source profile, the file named `package.lock.quoll.toml` at the
           [package]'s top, holding the exact source graph resolved for that [package]
  target map    in the Quoll source profile, the independently optional file named
                `target-map.quoll.toml` in the exact physical directory of the
                [profile_base.foundation.module]: the root [profile_base.foundation.module]'s file
                stands at the [package]'s top and each non-root one's where its [modules] mapping
                selects; no package-top map serves a non-root [profile_base.foundation.module], no
                empty map is required, and its absence leaves every
                [profile_full.composition.native] unit authoritative rather than implicitly derived

  header   in the Quoll source profile, a file of the [package] named `<stem>.h.md`
  private header       in the Quoll source profile, a file of the [package] named
                       `<stem>.private.h.md`
  body     in the Quoll source profile, a file of the [package] named `<stem>.body.md`
  decisions     in the Quoll source profile, a file of the [package] named
                `<stem>.decisions.md`

  workspace manifest   in the Quoll source profile, the file named
                       `workspace.quoll.toml` at the [workspace]'s top
  workspace decisions  in the Quoll source profile, the file named
                       `workspace.decisions.md` at the [workspace]'s top, where the [workspace]
                       has workspace-level rationale to record, absent where it has none

  source file   in the Quoll source profile, a file of one of the language's kinds,
                which its name and its [path] make it: the [manifest], the [modules], the [lock],
                a [target map], a [header], a [private header], a [body], [decisions], the
                [workspace manifest] or the [workspace decisions]

  content hash  in the Quoll source profile, Go `dirhash.Hash1` with a SHA-256 multihash
                over the portable regular files below a [package]'s [path] at a resolved commit:
                sort the package-relative UTF-8 regular-file [path]s, each formed from the
                containing directory's [path] followed by `/` and the file's name, or from the
                file's name alone at the [package]'s top; hash each file's raw Git blob bytes with
                SHA-256, append the lowercase hexadecimal digest, two spaces, that complete
                regular-file [path] and a newline, then hash the complete summary with SHA-256 and
                encode the raw outer digest under the community
                [multihash specification](https://github.com/multiformats/multihash) as
                `0x12 0x20`, the SHA-256 code and 32-byte digest length, followed by its 32 bytes;
                executable and other special modes, symlinks and Git submodule gitlinks are
                rejected, as are case-insensitive [path] collisions and Windows-reserved [path]s;
                content has no line-ending or smudge-filter conversion, empty directories and
                `.git` metadata are absent, and files outside the [package]'s [path], including
                [workspace] files and other [package]s, are excluded

  open:
    tests  the [tests]' files are of a kind of [source file] not yet given: their names, and where
           they stand, wait for the first [package] with [tests]
```

## Rules

```
  kind by name    which kind a [source file] is comes from its name and its [path] alone, never
                  from what it holds
  exact case      a name makes a [source file] of a kind only where it is one of the fixed names
                  the fixed files above give, or ends in `.h.md`, `.private.h.md`, `.body.md` or
                  `.decisions.md`, character for character, case included
  private suffix  a name ending in `.private.h.md` makes a [private header], never a [header]
  top only        the fixed names of the [manifest], [modules] and [lock] make those kinds at the
                  [package]'s top alone, and those of the [workspace manifest] and
                  [workspace decisions] at the [workspace]'s top alone; below that top they are of
                  no kind; a [target map] instead bears its kind at the root [package]'s top or in
                  the exact directory a non-root [modules] mapping selects, and nowhere else

  profile scope   the [source file] kinds and [content hash], with their release and
                  source metadata, belong to the Quoll source profile alone; a native
                  [package] inherits no [modules], Quoll [lock], pseudo-version, Markdown file or
                  [target map] rule and requires no Quoll-specific manifest, marker, source
                  annotation or lock entry

  requires:
    one manifest      every Quoll source [package] holds a [manifest]
    one modules       every Quoll source [package] with a non-root
                      [profile_base.foundation.module] holds a [modules]; a root-only [package]
                      needs none
    one lock  every Quoll source [package] holds a [lock]
    workspace files   every Quoll source [workspace] holds a [workspace manifest], and
                      holds [workspace decisions] exactly where it has workspace-level rationale to
                      record

    map when derived  a [profile_base.foundation.module] holds one [target map] in its exact mapped
                      directory exactly where it has current meaningful
                      [profile_full.composition.target mapping]s, a root
                      [profile_base.foundation.module]'s standing at the [package]'s top; a
                      [profile_base.foundation.module] with none holds no empty map, and authority
                      transfer removes current entries while preserving
                      [profile_full.composition.semantic] identity and history

    one each  no directory of the [package], its top included, holds more than one [body], nor more
              than one [decisions]
    stem      below the [package]'s top, a [body]'s and a [decisions]' [stem] is the last step of
              the logical [profile_base.foundation.module] path whose [modules] mapping selects the
              directory holding it: a logical `foo.bar` mapped to physical `src/baz` owns
              `src/baz/bar.body.md`; one with another [stem] is still of its kind, its [stem]
              breaking this rule; at the [package]'s top, this rule fixes no [stem]
```
