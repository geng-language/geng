# A symbol file for native programs

*Status: design, 2026-12-30, for Gilbert's review. Gilbert agreed the same day to
a file of our own in protobuf. Nothing is built, and Dnene281 to
Dnene286 are proposals until the review.*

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
  repeated string strings = 1;     // every name once; the rest are indexes
  repeated Type types = 2;         // every type once, children first
  repeated Struct structs = 3;
  repeated Entry entries = 4;      // by address
  bytes code = 5;                  // NS5
  string geng = 6;                 // the version that built it
}

message Type {
  oneof type {
    Named named = 1;               // Maybe Int: its name, its arguments, its Layout
    Function function = 2;
    Record record = 3;             // its fields' types, its struct, its alias
    uint32 any = 4;                // a copy's shape: a value of some type
  }
}

message Struct { uint32 size = 1; repeated Field fields = 2; }
message Field { uint32 name = 1; uint32 offset = 2; Shape shape = 3; uint32 type = 4; }

message Constructor { uint32 name = 1; uint32 tag = 2; uint32 struct = 3; }

message Entry {
  uint64 address = 1;              // from the image's base
  uint64 size = 2;
  Kind kind = 3;                   // function, value, closure, string, ...
  uint32 module = 4; uint32 name = 5; uint32 inside = 6;
  repeated Parameter params = 7;   // as the C has them, in order
  uint32 result = 8;
}
```

- A type is written **at its shapes**: `Maybe Int` and `Maybe String` are two
  types with two layouts, and both say `Maybe`.
- An entry's parameters are the C function's, the closure `geng_self` among them, each
  with its Geng type when it has one.
- A lambda says the function it is in, and its captures are a struct.
- **Left out of version 1**: local variables, source lines (`--debug-info` has them)
  and the C runtime's types.

**Dnene282: a record has its alias's name where the compiler can be sure of it**: from the
declared type, when erasing that gives the type the function has now; else when
just one alias in the program has those fields. Otherwise it is
written by its fields. A wrong name would be worse than none.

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

1. The schema, `Low`'s table, the assertions, the ELF reader and the option.
2. The analyzer reads it, for programs with symbols and without.
3. Windows, then Mach-O.
4. `geng help native`, and a guide in `docs/user/`.

## NS10 · For the review

1. **The name**: `--symbols` and `.gengsym`.
2. **Off by default** (Dnene285).
3. **Records with no sure alias are written by their fields** (Dnene282), so some of a
   program's records will not have the name its author gave them.
4. **Dnene286: the format is not promised yet.** Until a second reader exists, a new
   version may drop the old one, and a file is read by the analyzer of its own Geng.
