# core

Every Geng program uses this package. It provides the basics, such as
numbers, strings and comparison, and the data structures: arrays,
dictionaries and sets. It also has `Task`, the way a program describes
work for its runtime to do.

`core` ships with the compiler, so a manifest never lists it.

## Default imports

Some of its modules are imported into every module without writing it, as
if every file began with:

```geng
import Basics exposing (..)
import Array exposing (Array)
import Maybe exposing (Maybe(..))
import Result exposing (Result(..))
import String exposing (String)
import Char exposing (Char)

import Debug
import Inspect exposing (Inspect)
```

The set is kept small: things that are useful everywhere and unlikely to
clash with a name of your own. Everything else is imported by name, so you
can always tell where a function comes from.
