# What monomorphization would make of a program

`mono.py` walks a program's passed Core from `main` the way a whole-program
monomorphizer would, without writing anything: a use of a polymorphic global
carries the type it is used at (C2), and matching the definition's type
against it is the instantiation. `docs/m3-native.md` §NA3 reads it.

```bash
../../deep-tail-recursion/census.py dump     # every corpus case, suite program and the front end, to .harness-work/tail-census
W=../../../.harness-work/tail-census
./mono.py $W/compiler/Main/passed            # one program
./mono.py -v $W/corpus/core-crypto/passed    # and its residue, its mismatches and its most-copied definitions
find $W/corpus $W/suites $W/compiler -mindepth 2 -maxdepth 2 -name passed -type d | sort \
  | xargs -P 12 -I{} sh -c './mono.py {} | sed -n 2p | sed "s|^|$(basename $(dirname $(dirname {}))) |"' \
  | sort > census.txt
```

The columns: definitions reached; copies (definition, instantiation) and the
factor; nodes over every definition once and over every copy, and the factor;
distinct closed record types and datatype instantiations; residue (nodes whose
type is still open under a closed instantiation); open instantiations; type
mismatches; local polymorphic copies; copies keyed by shape and the factor;
nodes over the shape-keyed copies and the factor.

`census.txt` is the run of 2026-09-27, at geng-lang f5ba91a and compiler
92df3d42: 144 corpus programs, 30 suite programs, and the front end.
`census-d494.txt` is the same run after D494 (`docs/m3-native.md` §NA18),
with `accept/record-nothing-fields` added: the mismatch column is zero in
every row.
