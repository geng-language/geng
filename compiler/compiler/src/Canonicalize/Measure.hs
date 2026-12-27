-- | The rules a @\@measure@ is held to (geng-lang @m4-refine-t1.md@ TO14,
-- Dnene17): a function a refinement's predicate may call, which the
-- refinement checker unfolds where it is called. Each rule broken is refused
-- with the rule, never silently left not a measure.
module Canonicalize.Measure
  ( check,
  )
where

import AST.Canonical qualified as Can
import Data.Name qualified as Name
import Data.Set qualified as Set
import Gren.ModuleName qualified as ModuleName
import Reporting.Annotation qualified as A
import Reporting.Error.Canonicalize qualified as Error
import Reporting.Result qualified as Result

type Result i w a =
  Result.Result i w Error.Error a

-- | Every measure the module declares, against its definition. @known@ is
-- every measure a body may call: @core@'s, the imported modules' and this
-- module's own.
check :: ModuleName.Canonical -> (ModuleName.Canonical -> Name.Name -> Bool) -> [String] -> Set.Set Name.Name -> Can.Decls -> Result i w ()
check home known operators measures decls =
  mapM_ (checkDef home known operators) [def | def <- defs decls, Set.member (defName def) measures]

defs :: Can.Decls -> [Can.Def]
defs decls =
  case decls of
    Can.Declare def rest -> def : defs rest
    Can.DeclareRec def more rest -> def : more ++ defs rest
    Can.SaveTheEnvironment -> []

defName :: Can.Def -> Name.Name
defName def =
  case def of
    Can.Def _ (A.At _ name) _ _ -> name
    Can.TypedDef (A.At _ name) _ _ _ _ _ -> name

checkDef :: ModuleName.Canonical -> (ModuleName.Canonical -> Name.Name -> Bool) -> [String] -> Can.Def -> Result i w ()
checkDef home known operators def =
  case def of
    Can.Def _ (A.At region name) _ _ ->
      Result.throw (Error.MeasureBroken region name Error.MeasureArgument)
    Can.TypedDef (A.At region name) _ args body result _ ->
      case traverse named args of
        Just [(param, argType)]
          | isArray argType ->
              -- a measure of an `Array`, `core`'s fold of it (geng-lang
              -- @m4-lemmas.md@ §LM43): what a fold answers, which the
              -- checker keeps wherever an array is built
              -- An `Int`, or a sequence, `Bytes` or an `Array` of an
              -- integer type, that the fold appends to (§LM44).
              do
                toSequence <-
                  if isBasics Name.int result
                    then Result.ok False
                    else
                      if isSequenceType result
                        then Result.ok True
                        else Result.throw (Error.MeasureBroken region name Error.MeasureAnswer)
                checkFold home known operators name toSequence param body
        Just params@(_ : _) ->
          do
            -- a measure of an `Int`, which no module declares, is a function
            -- in the logic (geng-lang @m4-lemmas.md@ §LM19, Dbee16), and one
            -- may take several arguments, each of them an `Int` or this
            -- module's own type (§LM24)
            if all (\(_, argType) -> measuresOwn home argType || isBasics Name.int argType) params
              then Result.ok ()
              else Result.throw (Error.MeasureBroken region name Error.MeasureNotOwnType)
            if isBasics Name.int result || isBasics Name.bool result
              then Result.ok ()
              else Result.throw (Error.MeasureBroken region name Error.MeasureAnswer)
            checkBody home known operators name (any (isBasics Name.int . snd) params) (map fst params) body
        _ ->
          Result.throw (Error.MeasureBroken region name Error.MeasureArgument)
  where
    named (A.At _ pattern, argType) =
      case pattern of
        Can.PVar param -> Just (param, argType)
        _ -> Nothing

-- | The body: one @when@ over an argument, each arm a term over what its
-- pattern binds and the other arguments, or a term over the arguments. An
-- arm, and an @Int@ measure's one @if@, may be an @if@ whose condition and
-- answers are terms, or @if@s again (geng-lang @m4-lemmas.md@ §LM28).
checkBody :: ModuleName.Canonical -> (ModuleName.Canonical -> Name.Name -> Bool) -> [String] -> Name.Name -> Bool -> [Name.Name] -> Can.Expr -> Result i w ()
checkBody home known operators self ofInt params body =
  case body of
    Can.Expr _ _ (Can.Case (Can.Expr _ _ (Can.VarLocal subject)) branches)
      | subject `elem` params ->
          mapM_ (\(Can.CaseBranch pattern arm) -> armTerm home known operators self (Set.fromList (bound pattern ++ filter (/= subject) params)) arm) branches
    Can.Expr _ _ (Can.If _ _)
      | ofInt ->
          -- A measure of an `Int` may be one `if`, its condition and both
          -- answers terms (geng-lang @m4-lemmas.md@ §LM19, Dbee16), which
          -- the checker reads as a `when` over the condition.
          -- Its answers may be `if`s again, an `else if` (§LM28).
          armTerm home known operators self (Set.fromList params) body
    _ ->
      term home known operators self (Set.fromList params) body

-- | A measure of an @Array@: @Array.foldl@ or @Array.foldr@ of a lambda of
-- two names, the element and what the fold has made so far, over the
-- measure's argument, from a term (geng-lang @m4-lemmas.md@ §LM43). The
-- lambda's body is an arm over its two names, and calls no measure of the
-- module's that is the measure itself. One that answers a sequence starts
-- from the empty one, and its step is a sequence made of the two names
-- (§LM44): @Array.append acc x@, @Array.pushLast x acc@ or @Bytes.flatten [
-- acc, r.bytes ]@.
checkFold :: ModuleName.Canonical -> (ModuleName.Canonical -> Name.Name -> Bool) -> [String] -> Name.Name -> Bool -> Name.Name -> Can.Expr -> Result i w ()
checkFold home known operators self toSequence param body@(Can.Expr _ bodyRegion _) =
  case body of
    Can.Expr _ _ (Can.Call (Can.Expr _ _ (Can.VarForeign fnHome fnName _)) [step, start, Can.Expr _ _ (Can.VarLocal over)])
      | fnHome == ModuleName.array,
        Name.toChars fnName `elem` ["foldl", "foldr"],
        over == param ->
          case step of
            Can.Expr _ _ (Can.Lambda [A.At _ (Can.PVar element), A.At _ (Can.PVar made)] stepBody) ->
              do
                if toSequence
                  then do
                    emptySequence self start
                    sequenceStep home known operators self (Set.fromList [element, made]) stepBody
                  else do
                    term home known operators self Set.empty start
                    armTerm home known operators self (Set.fromList [element, made]) stepBody
                case selfCall home self stepBody of
                  Just region -> Result.throw (Error.MeasureBroken region self Error.MeasureRecursion)
                  Nothing -> Result.ok ()
            Can.Expr _ stepRegion _ ->
              Result.throw (Error.MeasureBroken stepRegion self Error.MeasureFold)
    _ ->
      Result.throw (Error.MeasureBroken bodyRegion self Error.MeasureFold)

-- | What a fold to a sequence starts from: @[]@ or @Bytes.empty@ (geng-lang
-- @m4-lemmas.md@ §LM44).
emptySequence :: Name.Name -> Can.Expr -> Result i w ()
emptySequence self (Can.Expr _ region expression) =
  case expression of
    Can.Array [] -> Result.ok ()
    Can.VarForeign h n _ | h == ModuleName.bytes && Name.toChars n == "empty" -> Result.ok ()
    _ -> Result.throw (Error.MeasureBroken region self Error.MeasureFold)

-- | A fold to a sequence's step: @core@'s @Array.append@, @Array.pushLast@,
-- @Bytes.fromUInt8s@ and @Bytes.flatten@ of two, of the
-- step's names and their fields, an element pushed any term (geng-lang
-- @m4-lemmas.md@ §LM44).
sequenceStep :: ModuleName.Canonical -> (ModuleName.Canonical -> Name.Name -> Bool) -> [String] -> Name.Name -> Set.Set Name.Name -> Can.Expr -> Result i w ()
sequenceStep home known operators self locals expr@(Can.Expr _ region expression) =
  case expression of
    Can.Call (Can.Expr _ _ (Can.VarForeign h n _)) args
      | h == ModuleName.array, Name.toChars n == "append", [a, b] <- args -> step a >> step b
      | h == ModuleName.array, Name.toChars n == "pushLast", [x, a] <- args -> term home known operators self locals x >> step a
      | h == ModuleName.bytes, Name.toChars n == "flatten", [Can.Expr _ _ (Can.Array [a, b])] <- args -> step a >> step b
      | h == ModuleName.bytes, Name.toChars n == "fromUInt8s", [a] <- args -> step a
    _
      | isPath locals expr -> Result.ok ()
      | otherwise -> Result.throw (Error.MeasureBroken region self Error.MeasureFold)
  where
    step = sequenceStep home known operators self locals

-- | Where an expression calls the measure @self@ of @home@, if it does.
selfCall :: ModuleName.Canonical -> Name.Name -> Can.Expr -> Maybe A.Region
selfCall home self (Can.Expr _ region expression) =
  case expression of
    Can.VarTopLevel h n | h == home && n == self -> Just region
    Can.VarForeign h n _ | h == home && n == self -> Just region
    Can.Call f callArgs -> firstJust (map (selfCall home self) (f : callArgs))
    Can.Binop _ _ _ left right -> firstJust [selfCall home self left, selfCall home self right]
    Can.Negate inner -> selfCall home self inner
    Can.If branches other -> firstJust (concatMap (\(c, a) -> [selfCall home self c, selfCall home self a]) branches ++ [selfCall home self other])
    Can.Access record _ -> selfCall home self record
    _ -> Nothing
  where
    firstJust xs = case [x | Just x <- xs] of
      x : _ -> Just x
      [] -> Nothing

-- | An arm: a term, or an @if@ whose conditions are terms and whose answers
-- are arms (geng-lang @m4-lemmas.md@ §LM28), which the checker reads as the
-- arm's cases, each under its condition.
armTerm :: ModuleName.Canonical -> (ModuleName.Canonical -> Name.Name -> Bool) -> [String] -> Name.Name -> Set.Set Name.Name -> Can.Expr -> Result i w ()
armTerm home known operators self locals expr =
  case expr of
    Can.Expr _ _ (Can.If branches elseAnswer) ->
      mapM_ (\(condition, answer) -> term home known operators self locals condition >> armTerm home known operators self locals answer) branches
        >> armTerm home known operators self locals elseAnswer
    _ ->
      term home known operators self locals expr

-- | A term of D808's predicate grammar: an `Int`, `True` or `False`, a bound
-- name or its field, a measure applied to one, `not`, and the predicate
-- operators between terms.
term :: ModuleName.Canonical -> (ModuleName.Canonical -> Name.Name -> Bool) -> [String] -> Name.Name -> Set.Set Name.Name -> Can.Expr -> Result i w ()
term home known operators self locals expr@(Can.Expr _ region expression) =
  case expression of
    Can.Int _ -> Result.ok ()
    Can.Negate inner -> term home known operators self locals inner
    Can.VarCtor _ ctorHome ctorName _ _
      | ctorHome == ModuleName.basics && (ctorName == Name.true || ctorName == Name.false) -> Result.ok ()
    Can.Binop op _ _ left right
      | Name.toChars op `elem` operators ->
          term home known operators self locals left >> term home known operators self locals right
    Can.Call (Can.Expr _ _ func) [arg]
      -- `not` first, which `measureName` would take for a measure it does
      -- not know (geng-lang @m4-lemmas.md@ §LM23)
      | Can.VarForeign fnHome fnName _ <- func,
        fnHome == ModuleName.basics && fnName == Name.fromChars "not" ->
          term home known operators self locals arg
    Can.Call (Can.Expr _ _ func) callArgs
      | Just (fnHome, fnName) <- measureName func ->
          -- A measure may call itself (§LM19, Dbee16): the checker unfolds
          -- one level at each application, and the termination check asks
          -- that the recursion end. Each argument is a term: any for an
          -- `Int`, `n - 1`, and for a custom type a name its pattern binds
          -- or its field, `size rest` (geng-lang @m4-lemmas.md@ §LM23),
          -- whose call's atom is keyed by that value.
          if fnHome == home && fnName == self
            then
              if all (isTerm locals) callArgs
                then mapM_ (term home known operators self locals) callArgs
                else Result.throw (Error.MeasureBroken region self Error.MeasureRecursion)
            else
              if known fnHome fnName && all (isPath locals) callArgs
                then Result.ok ()
                else broken
    _
      | isPath locals expr -> Result.ok ()
      | otherwise -> broken
  where
    broken = Result.throw (Error.MeasureBroken region self Error.MeasureTerm)

-- | Whether an argument of a measure's own call is a term, a path or the
-- arithmetic of one, rather than a constructor or anything else.
isTerm :: Set.Set Name.Name -> Can.Expr -> Bool
isTerm locals expr@(Can.Expr _ _ expression) =
  isPath locals expr
    || case expression of
      Can.Int _ -> True
      Can.Negate inner -> isTerm locals inner
      Can.Binop _ _ _ left right -> isTerm locals left && isTerm locals right
      Can.Call _ _ -> True
      _ -> False

measureName :: Can.Expr_ -> Maybe (ModuleName.Canonical, Name.Name)
measureName func =
  case func of
    Can.VarForeign h n _ -> Just (h, n)
    Can.VarTopLevel h n -> Just (h, n)
    _ -> Nothing

isPath :: Set.Set Name.Name -> Can.Expr -> Bool
isPath locals (Can.Expr _ _ expression) =
  case expression of
    Can.VarLocal name -> Set.member name locals
    Can.Access record _ -> isPath locals record
    _ -> False

-- | The names a pattern binds.
bound :: Can.Pattern -> [Name.Name]
bound (A.At _ pattern) =
  case pattern of
    Can.PVar name -> [name]
    Can.PAlias inner name -> name : bound inner
    Can.PRecord fields -> concatMap (\(A.At _ (Can.PRFieldPattern _ p)) -> bound p) fields
    Can.PArray items -> concatMap bound items
    Can.PCtor {Can._p_args = args} -> concatMap (bound . Can._arg) args
    _ -> []

measuresOwn :: ModuleName.Canonical -> Can.Type -> Bool
measuresOwn home tipe =
  case tipe of
    Can.TType typeHome _ _ -> typeHome == home
    Can.TAlias typeHome _ _ _ -> typeHome == home
    _ -> False

-- | Whether a type is a sequence: @Bytes@, or an @Array@ of an integer type
-- (geng-lang @m4-lemmas.md@ §LM44).
isSequenceType :: Can.Type -> Bool
isSequenceType tipe =
  case tipe of
    Can.TType home n [] -> home == ModuleName.bytes && Name.toChars n == "Bytes"
    Can.TType home n [element] -> home == ModuleName.array && Name.toChars n == "Array" && isInteger element
    Can.TAlias _ _ _ (Can.Filled _ inner) -> isSequenceType inner
    Can.TAlias _ _ _ (Can.Holey _ inner) -> isSequenceType inner
    _ -> False
  where
    isInteger t = any (`isBasics` t) (map Name.fromChars ["Int", "Int8", "UInt8", "Int16", "UInt16", "UInt32", "Int64", "UInt64", "BigInt"])

-- | Whether a type is @core@'s @Array@ of anything, or an alias of one.
isArray :: Can.Type -> Bool
isArray tipe =
  case tipe of
    Can.TType home n [_] -> home == ModuleName.array && Name.toChars n == "Array"
    Can.TAlias _ _ _ (Can.Filled _ inner) -> isArray inner
    Can.TAlias _ _ _ (Can.Holey _ inner) -> isArray inner
    _ -> False

isBasics :: Name.Name -> Can.Type -> Bool
isBasics name tipe =
  case tipe of
    Can.TType home n [] -> home == ModuleName.basics && n == name
    Can.TAlias _ _ _ (Can.Filled _ inner) -> isBasics name inner
    Can.TAlias _ _ _ (Can.Holey _ inner) -> isBasics name inner
    _ -> False
