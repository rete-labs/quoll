+++
implements = ["default"]
+++
How each target language's standard library provides [default].

## Structure

```
  implements [default]:
    path     represent a place with the standard library's native path value, keeping its
             operating-system form opaque to consumers
    name     convert one native path component to or from text without treating it as [path]
             syntax, reporting rejected conversion through [failure]
    content  pass complete file bytes through the standard library without choosing a text encoding
             or altering the byte sequence
    kind     map the standard library's native object classification to file, directory, symbolic
             link or another sort of object
    entry    assemble each directory result from its native [path], its converted [name] or the
             name-conversion [failure], and its [kind]
    failure  adapt an operating-system error to the operation's [path] and reason, or a rejected
             text conversion to the rejected value and reason
```

## Flow

```
  implements [default]:
    construct  delegate native-text conversion to the standard library, returning the resulting
               [path] or a [failure] without lossy replacement
    render     obtain the [path]'s native textual form from the standard library, returning a
               [failure] if that form cannot be produced
    join       append one [name] with the standard library's native path operation, leaving host
               separators and [path] syntax inside the resulting [path]
    extract    decompose the [path] with the standard library and convert each component to a
               [name], returning a [failure] for rejected text
    list       enumerate the directory's immediate children through the standard library, forming
               each [entry] in native order without sorting and classifying a symbolic link itself
    inspect    obtain the native object classification while following a symbolic link, then map it
               to [kind]
    read       obtain the whole file as bytes through the standard library, following a symbolic
               link and returning those bytes unchanged as [content]
    write      combine standard-library parent creation and whole-file writing to create what is
               missing and replace all [content], following a symbolic link; adapt an unsuccessful
               operation to [failure] without concealing a partial result
    remove     delegate deletion of the native object to the standard library, recursing below a
               directory without following symbolic links; adapt an unsuccessful operation to
               [failure] without concealing partial removal
```

## Rules

```
  delegation  provide [default] through the target language's standard library, adapting it only
              where needed to keep [default]'s promises

  implements [default]:
    completion  translate every unsuccessful native operation or rejected conversion into [failure],
                preserving its reason and, for an operation, its [path], rather than returning
                success with an incomplete conversion, effect or result
```
