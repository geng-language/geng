# Reading a Geng program in Ghidra

`geng make --symbols` writes a file beside a native program that says what is in it, in
Geng's terms. [`ghidra-geng`](https://github.com/geng-language/ghidra-geng) gives it to
[Ghidra](https://github.com/NationalSecurityAgency/ghidra), which then shows a program's functions
with their types, and not only their machine code. It is of use for a crash in a
program you shipped without its symbols, for seeing what your code was compiled to, and for
finding your way in a program built by someone who gave you the file.

## Making the file

```
geng make Main --symbols --output=app
```

This writes `app` and `app.gengsym`. For Windows it is the same, and can be done on Linux
where a C compiler for Windows is installed (`geng help native`):

```
geng make Main --platform=windows --symbols --output=app.exe
```

`--symbols` changes nothing in the program and does not make it slower. It is for native
programs and native libraries: a build for node, the BEAM or Java refuses it, and
there is none for macOS yet.

It is not `--debug-info`, which is what gdb, perf and `geng profile` read: that says which
line each instruction came from. This says what each value is. A build may have both.

## Shipping a stripped program

A program's own symbols name every function in it. To ship it without them, strip it, and
keep the `.gengsym`:

```
geng make Main --symbols --output=app
strip app
```

The file is still right for the stripped program. It knows the program by a hash of its
code, which `strip` does not change, so keep one for each build you ship: another build's
is refused, even of the same source with another compiler.

**Keep the file to yourself if the names are private.** It has the name of every function,
type, field and parameter.

Do not have the linker strip the program, with `GENG_CFLAGS=-s`: `--symbols` then has no
addresses to read, and says so.

## In Ghidra

Build and install the analyzer as `ghidra-geng`'s README says. Then put `app.gengsym` beside
`app`, import `app`, and analyze it. The file is found by its name; if it is somewhere
else, the "Geng" analyzer's option "Symbol file" says where.

Ghidra's log, and the box it shows after an analysis, say what was found:

```
59 symbols named, 25 strings, 39 types, 6 functions typed, 16 to look at once there is code
```

or why the file was not used: `it is for another build of this program`.

For a big program Ghidra needs more memory than it takes by default. Geng's compiler, 27 MB,
needed `GHIDRA_HEADLESS_MAXMEM=12G` with no window, and 6 minutes, nearly all of it Ghidra's
own.

## What you see

For this source,

```elm
type Shape
    = Circle Float
    | Rect { width : Float, height : Float }
    | Named String
    | …

describe : Shape -> String
describe shape =
    when shape is
        …
```

Ghidra shows:

```c
/* app · Shapes.describe : Shape -> String */

geng_bytes * Shapes::describe(void *geng_self,Shape *shape)
{
  switch(shape->tag) {
  case Circle:
    number = (shape->Circle).value;
    break;
  case Rect:
    number = (shape->Circle).value * (shape->Rect).width;
    break;
  case Named:
    return (shape->Named).value;
```

- **A module is a namespace**, and a function has its own name in it. A function inside
  another is `greet_all.l120`, by where it is there. The C compiler's name for each is
  kept as a label, to search for.
- **The comment has the Geng type.**
- **`geng_self`** is the function's closure, which every Geng function is passed. The C
  compiler removes it where nobody needs it.
- **A custom type** has a `tag`, which says the constructor, and a part for each
  constructor. A constructor's one value is `value`.
- **A record** is a structure with its fields' names. It has the name of its `type alias`
  when only one alias has those fields, and otherwise is written by its fields.
- **A `String`** is a `geng_bytes *`, and the text of each literal is shown beside it.

## What to be careful of

- **A field may be shown as another constructor's.** `Rect`'s `height` is `Circle`'s
  `value` above, since both are at the same place and Ghidra picks one. The `case` says
  which constructor it is.
- **Some functions have their type only in the comment.** The C compiler changes the
  parameters of a function when it sees every call to it. The analyzer gives a function a
  signature only when the machine code bears it out. In Geng's compiler 370 of 16,907
  functions are left with a comment.
- **A parameter may be `param_2`**, when the source gives it no name, as with a pattern:
  `\{ x, y } ->`.
- **A small function may be missing**: the C compiler copied it into its callers.
- **The C runtime's functions** (`geng_array_alloc` and such) are not in the file. In a
  stripped program they are `FUN_…`.

## Versions

The file's format may change from one version of Geng to the next, so use a `ghidra-geng`
from the same time as the Geng that built the program. Only x86-64 programs, for Linux and
Windows, have been tried.
