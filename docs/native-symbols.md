# A symbol file for native programs

*Status: designed 2026-12-30, and all of §NS10 agreed by Gilbert the same day, after
a file of our own in protobuf. §NS9's step 1 is built,
and Windows with it (§NS11, §NS14). `ghidra-geng` reads the file, step 2, and
`docs/user/symbols.md` is the guide. macOS is left.*

`geng make --symbols` writes a file beside a native program that says what each
address in it is, in Geng's terms: a function's name and type, a type's
constructors, and where each field is. Its first reader is `ghidra-geng`.

## NS1 · Why

`ghidra-geng` names all of puritty's functions from the binary's own symbols (`m6-jvm.md`
§JV28). It cannot type them (`ghidra-geng`, `docs/types.md`):

- the symbols give the layout of 10% of the compiler's 6,097 records and
  constructors, and of none of a small program's;
- `--debug-info` (D512) gives every struct, but a boxed value is a `void *` in the C,
  so nothing says which struct a value is;
- neither has a constructor's name.

`--debug-info` stays what it is, for gdb, perf and `geng profile`, which read lines.
This is for what a value means. A build may ask for both.

## NS2 · What the compiler still knows, measured

The compiler's own native build, its Core as the C backend is given it, 25,618
top-level functions and values:

| | |
|---|---|
| with their whole Geng type | 23,309 (91%) |
| with a shape for some type (`$P`), each a copy such as `map$kPP` | 2,309 (9%) |
| whose declared type is in the front's Core, with as many arguments | 15,495 (60%) |

- **Constructors' names, and their fields' types, are there**, in `DataDecl`.
- **A record's alias is not.** `Point` is erased before the passes
  (`Geng.Pass.Erase`), which are left with `{ x : Float, y : Float }`. Of 7,883
  different records in that Core, 903 have the fields of just one alias, 14 of
  several, and 6,966 of none: those are records nobody named, and some with an
  alias inside them or a type variable, which the count did not match.
- **`Low` drops every type** for its shape (§NA21), so the file cannot be written
  from what `Print` is given today.

## NS3 · The file

**Dnene281: protobuf, `schema/geng/symbols/v1.proto`**, read and written by what `geng
generate protobuf` makes, as Core's is. It starts with `GENGSYMB` and a version, and
a reader refuses a version it does not know. In outline:

```proto
message Symbols {
  repeated string strings = 1;     // every name once; the rest are indexes, from 1
  repeated Type types = 2;         // every type once; one may hold itself
  repeated Layout layouts = 3;
  repeated Entry entries = 4;      // by address
  bytes code = 5;                  // NS5
  string geng = 6;                 // the version that built it
}

message Type {
  Shape shape = 1;                 // what C holds it as
  oneof type {                     // none for a copy's shape: some type of it
    Named named = 2;               // its package, module, name, arguments, constructors
    Function function = 3;
    Record record = 4;             // its layout, and its alias
  }
}

message Constructor { uint32 name = 1; uint32 tag = 2; uint32 layout = 3; }
message Layout { uint32 size = 1; bool tagged = 2; repeated Field fields = 3; }
message Field { uint32 name = 1; uint32 offset = 2; uint32 type = 3; }

message Entry {
  uint64 address = 1;              // from the image's base
  uint64 size = 2;                 // 0 in a Windows program, whose symbols have none
  uint32 symbol = 3;               // the C name
  optional Signature signature = 4;
  uint32 type = 5;                 // a top-level value's
}
```

- A type is written **at its shapes**: `Maybe Int` and `Maybe String` are two
  types with two layouts, and both say `Maybe`.
- **An entry has the C name and not its parts**: the package, the module, the name and
  what kind of thing it is are all in that name, and `ghidra-geng` already reads them
  from it.
- A signature has the Geng function's parameters. The C function has `geng_self`, its
  closure, before them.
- Its `used` lists the C function's parameters that its C reads, 0 for `geng_self`
  (Dnene287, §NS13).
- **Left out of version 1**: a lambda's captures, local variables, source lines (`--debug-info` has them)
  and the C runtime's types.

**Dnene282: a record has its alias's name where the compiler can be sure of it**: from the
declared type, when erasing that gives the type the function has now; else when
just one alias in the program has those fields. Otherwise it is
written by its fields. A wrong name would be worse than none.

**Only the second half is built**: just one alias fits the record's fields at their
types, its own type variables standing for any. The declared type is no help as the
Core is, since the front end expands every alias before it writes a type down, a
declared one too. Of the 3,455 records in the compiler's own
file, 1,030 have a name.

## NS4 · Where it comes from

**Dnene283: `Low` hands on the types beside the program**, in a table by C name that
only `--symbols` asks for. `Print` still reads no type.

**The offsets are worked out from the shapes and checked by the C compiler.** `Print` leaves
layout to C today (§MM11), so nothing knows a field's offset. With `--symbols` the C has
a `_Static_assert` for each struct's size and each field's `offsetof`, so a wrong
offset is a build that fails. An assertion makes no code.

**The addresses are read from the linked program**, whose symbol table has every one of
these names: ELF's `.symtab`, a Windows program's COFF symbols, and Mach-O's
`LC_SYMTAB`. Each needs a small reader in Geng. A linker's map file was the other way,
and each linker writes its own. A function that clang inlined everywhere has no
address and no entry.

## NS5 · Which program a file is for

**Dnene284: the SHA-256 of the program's code section.** A PDB has an identifier that is
in the program too. This needs nothing in the program: `strip` leaves the code as it was
(the same hash before and after, for puritty and for the compiler), so a stripped
program is known by it as well. The analyzer reads the hash from the file Ghidra
imported, not from memory, and refuses a file whose hash is another.

## NS6 · The option

**Dnene285: `geng make --symbols`**, native programs and native libraries only, writes
`<output>.gengsym`. On another target it is refused. It is off unless asked for: a
build should not leave a file nobody wanted. The program is the same, byte for byte, with it and
without.

A program is shipped stripped, and its `.gengsym` kept. The file has every
function's and type's name, so to ship it is to ship those.

## NS7 · What the analyzer does with it

It looks beside the program, or where its option in Ghidra says, and without a file
does what it does now.

- A record is a structure. A custom type is a union of one structure per constructor
  and an enumeration of their names, which begin at the same place, so that a
  `switch` on the tag says `case Circle:` and a field is `shape->Circle.value`.
- Each function has its signature, so the types spread to what it calls and to its
  locals. A value of a type nobody knows stays `void *`.
- A stripped program has its functions, values and strings named by address.

**Tried by hand** on `test/hello`'s `Shapes.describe`, its types given to Ghidra 12.2 by a
script. Before, a field was `*(double *)((long)v_shape_P0 + 8)`. After:

```c
String * Shapes::describe(void *geng_self,Shape *shape)
  switch(shape->tag) {
  case Circle:
    dVar14 = (shape->Circle).value;
    break;
  case Rect:
    dVar14 = (shape->Circle).value * (shape->Rect).width;
    break;
  case Named:
    return (shape->Named).value;
  case Group:
    ...
    iVar13 = (shape->Group).depth + (shape->Group).count + (shape->Group).more;
```

**A field may be shown as another constructor's**: `Rect`'s `height` is `Circle`'s
`value` there, since both are a `Float` at offset 8 and Ghidra picks one. The
`case` says which it is. Calls to functions that had no signature yet lost
their arguments, which giving every function one should mend.

## NS8 · How it is held

- `native.py`: a program with every layout, built with `--symbols` and `--debug-info`, has
  each struct as DWARF has it; its code is the same without; every entry's address is
  that name's in the symbol table; the hash is the same after `strip`.
- The file for `--platform=windows` too, from the same program. macOS only where there is
  a Mac to build on.
- `ghidra-geng`'s test: `Shapes.describe`'s decompiled text has the constructors' names
  and the fields', stripped and not.
- The compiler's own build with `--symbols`: its time, its memory and the file's size,
  written here.

## NS9 · The order

1. The schema, `Low`'s table, the assertions, the ELF reader and the option. **Done.**
2. The analyzer reads it, for programs with symbols and without. **Done**, a Windows
   program's too (`ghidra-geng`, `docs/types.md`).
3. Windows, then Mach-O. **The compiler's part for Windows is done**, since its reader
   is small.
4. `geng help native` (done, with step 1), and a guide in `docs/user/` once the analyzer
   reads the file. **Done**, `docs/user/symbols.md`.

## NS10 · What the review asked, each agreed

1. **The name**: `--symbols` and `.gengsym`.
2. **Off by default** (Dnene285).
3. **Records with no sure alias are written by their fields** (Dnene282), so some of a
   program's records will not have the name its author gave them.
4. **Dnene286: the format is not promised yet.** Until a second reader exists, a new
   version may drop the old one, and a file is read by the analyzer of its own Geng.

## NS11 · What was built, 2026-12-30

`Geng.C.Layout` works out each offset, `Geng.C.Symbols` makes the tables in the backend's
part of a build, and `Geng.C.Image` reads the linked program's symbols and code, which
`Terminal.Native` joins to them.

The compiler's own native build, both at once on one machine:

| | without | with `--symbols` |
|---|---|---|
| time | 201.9 s | 201.4 s |
| most memory | 7.5 GB | 7.9 GB |
| the program | 27,248,368 bytes | the same bytes |
| the file | | 7.3 MB |

The file has 74,490 entries, 10,863 types and 12,302 layouts.

**A signature is not always what the registers hold.** clang drops an argument a
function never reads, `geng_self` first, and moves the rest, where it knows every caller. In
`ghidra-geng`'s `test/hello` DWARF marks 13 of the 21 Geng functions it lists so
(`DW_CC_nocall`). None of the 13 has a closure, `geng_clo_…`, whose callers clang cannot
know. So the analyzer may give a function its signature as C has it only when the
function has a closure, and has to look at the rest or say the type in a comment. §NS13
is how it looks.

**A Windows program** built from `test/hello` has the same functions and types; its
addresses are from the image's base, as its symbols are read. §NS14 is how it is
checked. **A library** gets a file too. No Mac was tried, and a
Mach-O program is refused as neither.

**What `-s` does**: the linker leaves no symbols, so the build refuses with
`NO SYMBOL FILE FOR THIS PROGRAM`, the program itself already written.

**`self`'s list of what is not proved has 13 more**, all sums of file offsets in
`Geng.C.Image` and an index in `Geng.C.Symbols`. A damaged program could wrap one, and a read
outside the file answers 0, so the build says it cannot read the program, or writes a
wrong file; it was just written by the linker. The compiler building itself takes 1.1 GB
in that gate, where 0.9 is recorded, inside its limit; how much of that is this was
not measured.

## NS12 · How often clang changes a function's parameters, measured

2026-12-30, on the compiler's own C (212 MB) and `test/hello`'s. clang's final IR, with its
parameters' names kept (`-fno-discard-value-names -S -emit-llvm`, `-O2` as `geng make` has
it), says what each function takes once it is optimized, and the C what it was written to.
16,910 functions of the compiler take something:

| | functions | as written | only `geng_self` dropped | more dropped |
|---|---|---|---|---|
| with a closure, `geng_clo_…` | 7,573 | 7,573 | 0 | 0 |
| no closure, but its address is taken in the C | 6,383 | 6,110 | 262 | 11 |
| only called | 2,954 | 0 | 2,645 | 309 |

- **What `ghidra-geng` does now is right**: a function with a closure is always as written.
- **It is too careful with the rest.** Of the 9,337 it leaves to a comment, 6,110 (65%) are
  as written, and 2,907 (31%) differ by `geng_self` alone. 320 (3%) lost more.
- Nothing else changes: no parameter moved past another, none changed type, and every
  result stayed.

**The C nearly says it.** Take a function whose address is taken to be as written, and any
other to have lost the parameters its body never names: that is right for 8,780 of the
9,337 (94%). The 557 it gets wrong all have fewer parameters than guessed, never
more: clang also drops one a function only hands to itself (`mapHelp`'s index), and
one whose address was taken only by code that clang removed.

So a guess has to be checked, since a wrong signature is worse than a comment. **The check
looked at next**, and built since (§NS13): a function that lost a parameter does not read the last of the
registers the guess gives it, which the analyzer can see in the machine code. Where it does
not read it, the type stays a comment. The exact way is to ask clang for its IR in every
`--symbols` build: 57 s more of processor time for the compiler, and only with clang.

## NS13 · What a signature says of its parameters, built 2026-12-30

**Dnene287: a signature lists the parameters its C reads, and the reader checks the
program's code before it believes them.** `used` in `Signature` has them by place, 0 for
`geng_self`: those the function's body in `Low` names (`Geng.C.Low.Size.reads`). It is
what clang most likely keeps where it knows every caller, and not a promise.

What the C says of a function's address is not in the file. The program shows that itself,
and better: clang removes code that held an address, so 273 functions whose address the C
takes lost a parameter all the same (§NS12).

`ghidra-geng` gives a function a signature when one of these holds, on the compiler's own
program:

| | functions |
|---|---|
| it has a closure | 7,573 |
| the program holds its address: all the C's parameters | 6,101 |
| its code reads the last register `used` needs: those parameters | 2,863 |
| none, so its type is a comment | 370 |

**16,537 of 16,907 have one, 97.8%, where 7,573 did, and none is wrong**, each held to
clang's IR by `ghidra-geng`'s `test/signatures.py`. For `test/hello` it is 20 of 22, and 19
for Windows, none wrong. A first trial outside Ghidra had none wrong either, and Ghidra's
own steps then spoiled some, which only the comparison showed (`ghidra-geng`,
`docs/types.md`).

Held by `native.py`: each signature's `used` is what the kept C names, with a function
one of whose parameters nothing reads. Once by hand on the compiler's C: the same for all
16,907. The compiler's program is the same bytes, and its symbol file 7.4 MB.

Left: parameters on the stack are not checked; arm64 was not tried.

### Parameters' names

`names` in `Signature` is what the source calls each parameter, 0 for one the compiler
made, whose name in Core has a `$` first: a pattern's (`\{ x, y } ->`), and what a pass added.
In `ghidra-geng`, `param_2` in `Shapes.describe` is `shape`.

Of the 25,088 parameters in the compiler's 16,537 signatures, 19,897 (79%) have a name, and
each is the one its C name was made from, as clang's IR has it. The file is 7.5 MB, 1.2%
larger. `native.py` holds each name to the kept C's.

## NS14 · Windows, held by a gate, 2026-12-30

`native.py` asks of `harness/native-symbols` built with `--platform=windows` all it asks of the
Linux one, by the same code: each layout as DWARF has it, each address as the program's symbols
have it, the hash before `strip` and after, the types, and the parameters against the kept C.
mingw's clang builds the program here, and nothing runs it, since the file is about
what is in it. It takes 13 s.

What differs is the program's format: its symbols say no size, so an entry has 0; its
addresses are from the image's base; and its code section ends before the file's padding.
Two builds of one program differ in when they were linked and in the checksum over that,
two fields of the header, which the check leaves out of "the same program".

Each was seen to fail, with an offset, an address, the hash or a parameter's name changed.
Not in a gate: Ghidra's reading of a Windows program, which `ghidra-geng`'s
`test/run.py --windows` holds.
