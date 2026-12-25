{-# OPTIONS_GHC -Wall #-}

-- | The effect restriction (geng-lang @m3-sweep.md@ §SW48, Dgmk124): which
-- definitions without arguments may write in place or log when their right
-- side is evaluated, and so are not generalized.
--
-- A @let@ with no annotation generalizes the variables its type leaves free,
-- and each use instantiates them anew. Natively, "Core.Pass.Mono" makes such
-- a definition a copy for each shape its uses ask for, and each copy
-- evaluates the right side; JavaScript and the BEAM evaluate it once. A
-- right side that only computes gives each copy the same value, which costs
-- time and changes no answer. One that writes in place a value from outside
-- it, or logs, does it once per copy. ML's value restriction refuses to
-- generalize any right side that is not a syntactic value; in Geng that
-- refuses @Task x a@ and @Parser@ values built by a call, which @core@ is
-- made of. So the line is drawn at the effect: a definition is held to one
-- type when its right side may have one.
--
-- __What has an effect__ ('Effect'), anywhere in the right side, lambdas
-- included, since a function it calls may call them:
--
--   * a use of @Debug@ ('_own');
--   * a write of a value bound outside the right side ('_writes'): handing
--     it to a parameter a function marks @taken@ (geng-lang @m4-own.md@
--     D920), or one a function writes, or handing it to a call that is also
--     handed a function that writes its parameters, as @Array.foldl@ is
--     handed a step that takes its accumulator;
--   * a call of a function that is not known here, such as a parameter or a
--     closure out of a record ('_calls').
--
-- A write of a value the right side made itself is no effect: nothing else
-- holds it. A function without a @taken@ parameter writes nothing its caller
-- holds, since the ownership checker refuses it any other value to write
-- (m4-own.md); so a top-level function's summary is the parameters it writes
-- and calls, and its writes of its own values are dropped.
--
-- A class method, a primitive, an extern, a constructor and a kernel value
-- have no effect of their own; one that is handed a function may call it.
--
-- __A function's summary__ ('Summary') is whether calling it has an effect
-- of its own, which of its parameters it writes and which it calls, by
-- position. A module's top-level functions are summarized to a fixed point, a
-- @let@'s functions where they are defined, and an import's are read from its
-- interface ('Gren.Interface._effects').
--
-- __What the solver does with the answer__: 'Type.Solve' solves each such
-- definition's @let@ as it does a class-constrained variable since D157,
-- keeping its variables at the enclosing rank, so the definition has one type
-- that its uses fix together.
module Type.Effect
  ( Summary,
    fixed,
    summaries,
  )
where

import AST.Canonical qualified as Can
import Data.Map.Strict qualified as Map
import Data.Maybe qualified as Maybe
import Data.Name (Name)
import Data.Name qualified as Name
import Data.Set qualified as Set
import Gren.ModuleName qualified as ModuleName
import Reporting.Annotation qualified as A

-- | Whether calling the function has an effect of its own, the positions of
-- the parameters it writes, those of the ones it calls, and whether what it
-- answers is a function that writes what it is handed ('walkExpr'), and how
-- many arguments it takes before it runs.
type Summary = (Bool, [Int], [Int], Bool, Int)

-- | What an expression may do when it is evaluated: an effect of its own, the
-- names it calls that are not known functions, and the names bound outside
-- it whose values it may write.
data Effect = Effect
  { _own :: !Bool,
    _calls :: !(Set.Set Name),
    _writes :: !(Set.Set Name)
  }

instance Semigroup Effect where
  Effect a b c <> Effect d e f = Effect (a || d) (Set.union b e) (Set.union c f)

instance Monoid Effect where
  mempty = Effect False Set.empty Set.empty

own :: Effect
own = Effect True Set.empty Set.empty

calling :: Name -> Effect
calling name = Effect False (Set.singleton name) Set.empty

writing :: Set.Set Name -> Effect
writing = Effect False Set.empty

-- | A call of something no name says: a closure out of a branch, a @let@ or a
-- call not known.
anything :: Effect
anything = calling (Name.fromChars "*")

effectful :: Effect -> Bool
effectful (Effect o c w) = o || not (Set.null c) || not (Set.null w)

data Env = Env
  { _home :: ModuleName.Canonical,
    _imported :: Map.Map ModuleName.Raw (Map.Map Name Summary),
    _top :: Map.Map Name Summary,
    -- | The module's top-level values, which a write may reach as it may a
    -- local's.
    _values :: Set.Set Name,
    _local :: Map.Map Name Summary
  }

-- | The regions of the names the restriction holds to one type: each
-- definition without arguments whose right side may have an effect, and each
-- name a destructuring of such a right side binds. The regions are the ones
-- 'Type.Constrain.Expression' puts in the @let@'s header.
fixed :: Map.Map ModuleName.Raw (Map.Map Name Summary) -> Can.Module -> Set.Set A.Region
fixed imported modul =
  let env = (start imported modul) {_top = summaries imported modul}
   in Set.unions [snd (definition env d) | d <- defs (Can._decls modul)]

start :: Map.Map ModuleName.Raw (Map.Map Name Summary) -> Can.Module -> Env
start imported modul =
  let ds = defs (Can._decls modul)
   in Env
        { _home = Can._name modul,
          _imported = imported,
          _top = Map.fromList [(defName d, (False, [], [], False, arity d)) | d <- ds],
          _values = Set.fromList [defName d | d <- ds, not (isFunction d), not (opaqueBody (defBody d))],
          _local = Map.empty
        }

-- | Each top-level definition's summary, to a fixed point: every summary
-- starts with no effect, and grows until a round changes none.
summaries :: Map.Map ModuleName.Raw (Map.Map Name Summary) -> Can.Module -> Map.Map Name Summary
summaries imported modul =
  let ds = defs (Can._decls modul)
      settle env =
        let next = Map.fromList [(defName d, summarize env d) | d <- ds]
         in if next == _top env then next else settle env {_top = next}
   in settle (start imported modul)

defs :: Can.Decls -> [Can.Def]
defs ds =
  case ds of
    Can.Declare def rest -> def : defs rest
    Can.DeclareRec def others rest -> def : others ++ defs rest
    Can.SaveTheEnvironment -> []

defName :: Can.Def -> Name
defName def =
  case def of
    Can.Def _ (A.At _ name) _ _ -> name
    Can.TypedDef (A.At _ name) _ _ _ _ _ -> name

defRegion :: Can.Def -> A.Region
defRegion def =
  case def of
    Can.Def _ (A.At region _) _ _ -> region
    Can.TypedDef (A.At region _) _ _ _ _ _ -> region

defPatterns :: Can.Def -> [Can.Pattern]
defPatterns def =
  case def of
    Can.Def _ _ args _ -> args
    Can.TypedDef _ _ args _ _ _ -> map fst args

defBody :: Can.Def -> Can.Expr
defBody def =
  case def of
    Can.Def _ _ _ body -> body
    Can.TypedDef _ _ _ body _ _ -> body

-- | A definition's parameters and the body after them: its argument patterns,
-- then those of a lambda that is its whole body.
parameters :: Can.Def -> ([Can.Pattern], Can.Expr)
parameters def =
  let open ps body@(Can.Expr _ _ e) =
        case e of
          Can.Lambda more inner -> open (ps ++ more) inner
          _ -> (ps, body)
   in open (defPatterns def) (defBody def)

isFunction :: Can.Def -> Bool
isFunction = not . null . fst . parameters

-- | A primitive, a kernel value or an extern: a function's body that is no
-- value of its own.
opaqueBody :: Can.Expr -> Bool
opaqueBody (Can.Expr _ _ e) =
  case e of
    Can.VarPrim _ _ -> True
    Can.VarKernel _ _ -> True
    Can.VarExtern _ _ _ _ -> True
    _ -> False

-- | The positions the signature marks @taken@.
takenPositions :: Can.Def -> [Int]
takenPositions def =
  case def of
    Can.TypedDef _ _ _ _ _ refinements ->
      [i | r <- refinements, Can._ref_taken r, [Can.Arg i] <- [Can._ref_path r]]
    Can.Def {} -> []

-- | A kernel function's parameters, which it may all call: as many as any
-- function has.
everyPosition :: [Int]
everyPosition = [0 .. 63]

-- | The parameters a primitive, an extern or a method may call, by its type:
-- those that are functions, or records with a function in a field. One whose
-- type is a variable it cannot call, since it cannot know it is a function. A value of a named type, a `Task` or an `Array`, holds closures
-- only for whoever runs or reads it later.
functionPositions :: Can.Annotation -> [Int]
functionPositions (Can.Forall _ tipe) =
  let params t =
        case t of
          Can.TLambda arg result -> arg : params result
          _ -> []
      callable t =
        case t of
          Can.TLambda _ _ -> True
          Can.TVar _ -> False
          Can.TRecord fields _ -> any (\(Can.FieldType _ field) -> callable field) (Map.elems fields)
          Can.TAlias _ _ _ (Can.Holey _ real) -> callable real
          Can.TAlias _ _ _ (Can.Filled _ real) -> callable real
          Can.TType _ _ _ -> False
   in [i | (i, p) <- zip [0 ..] (params tipe), callable p]

-- | A function's summary, what its body does that is not its parameters'
-- business, its calls and writes of names it does not bind, and the regions
-- held in it.
--
-- A call of something that is not one of its parameters, a closure out of a
-- record or a constructor, may be a call of what any of them holds, so it
-- calls them all.
summarizeWith :: Env -> Can.Def -> (Summary, Effect, Set.Set A.Region)
summarizeWith env def = let (summary, outside, held, _) = walk env def in (summary, outside, held)

-- | One walk of a definition's right side: its summary, what it does to
-- names it does not bind, the regions held in it, and what evaluating the
-- right side does. Each @let@ walks its definitions once ('walkExpr'), since a
-- walk of one walks every @let@ inside it, and a second walk at each level
-- would double the work per level of nesting.
walk :: Env -> Can.Def -> (Summary, Effect, Set.Set A.Region, Effect)
walk env def =
  let (ps, body) = parameters def
      ((raw@(Effect o called written), held), bodyWriter) = walkExpr env body
      named = Set.fromList (concatMap patternNames ps)
      position names = [i | (i, p) <- zip [0 ..] ps, any (`Set.member` names) (patternNames p)]
      strayCalls = Set.difference called named
      opaque =
        case body of
          Can.Expr _ _ (Can.VarPrim _ annotation) -> Just (functionPositions annotation)
          Can.Expr _ _ (Can.VarExtern _ _ _ annotation) -> Just (functionPositions annotation)
          Can.Expr _ _ (Can.VarKernel _ _) -> Just everyPosition
          _ -> Nothing
      -- a value that is a partial call of a known function is that
      -- function, past the arguments it was given
      partial = if null ps then partialOf env body else Nothing
      calledAt
        | Just (_, _, positions, _, _) <- partial = positions
        | Just positions <- opaque, null ps = positions
        | Maybe.isJust opaque || not (Set.null strayCalls) = [0 .. length ps - 1]
        | otherwise = position called
      -- the ownership checker lets a definition write only what its
      -- signature marks taken; a lambda's writes are found ('walkExpr')
      writtenAt = maybe (takenPositions def) (\(_, w, _, _, _) -> w) partial
      outside = Effect False strayCalls (Set.difference written named)
      answersWriter = maybe bodyWriter (\(_, _, _, a, _) -> a) partial
      takes = maybe (length ps) (\(_, _, _, _, n) -> n) partial
   in ((o || maybe False (\(own', _, _, _, _) -> own') partial, writtenAt, calledAt, answersWriter, takes), outside, held, raw)

-- | A top-level definition's summary. Its writes of names it does not bind
-- are of values it made, but a top-level value's, which is an effect of its
-- own; and so are a value's calls of names not known.
summarize :: Env -> Can.Def -> Summary
summarize env def =
  let ((o, writtenAt, calledAt, answersWriter, takes), Effect _ strayCalls stray, _) = summarizeWith env def
      ownWrites = not (Set.null (Set.intersection stray (_values env)))
      valueCalls = not (isFunction def) && not (Set.null strayCalls)
   in (o || ownWrites || valueCalls, writtenAt, calledAt, answersWriter, takes)

-- | The summary of a partial call of a known function: its positions past
-- the arguments given. Its call calls what it was given at the positions
-- the function calls, which is an effect of its own if they may have one.
partialOf :: Env -> Can.Expr -> Maybe Summary
partialOf env (Can.Expr _ _ e) =
  case e of
    Can.Call f args
      | (Can.Expr _ _ callee, given) <- spine f args,
        Just summary@(o, writtenAt, calledAt, answersWriter, takes) <- summaryOf env callee,
        length given < takes ->
          let n = length given
              past = map (subtract n) . filter (>= n)
              captured = effectful (capturedCalls env summary given)
           in Just (o || captured, past writtenAt, past calledAt, answersWriter, takes - n)
    _ -> Nothing

-- | What the arguments a partial call captured do when it runs: those at
-- the positions the function calls are called.
capturedCalls :: Env -> Summary -> [Can.Expr] -> Effect
capturedCalls env (_, _, calledAt, _, _) given =
  mconcat [handed env a | i <- calledAt, a <- take 1 (drop i given)]

arity :: Can.Def -> Int
arity = length . fst . parameters

-- | With a @let@'s functions known, to a fixed point among themselves, a
-- partial call of a known function among them; and each definition's walk
-- in that environment. The walks of the step that found the fixed point
-- were made in it, so they are the ones answered, and a definition whose
-- summary is the starting one is walked once.
withLocals :: Env -> [Can.Def] -> (Env, [(Can.Def, (Summary, Effect, Set.Set A.Region, Effect))])
withLocals env ds =
  let fns = filter (\d -> isFunction d || Maybe.isJust (partialOf env (defBody d))) ds
      names = Set.fromList (map defName fns)
      begin = env {_local = Map.union (Map.fromList [(defName d, (False, [], [], False, arity d)) | d <- fns]) (_local env)}
      settle e =
        let walks = [(d, walk e d) | d <- ds]
            e' = e {_local = Map.union (Map.fromList [(defName d, summary) | (d, (summary, _, _, _)) <- walks, Set.member (defName d) names]) (_local env)}
         in if Map.restrictKeys (_local e') names == Map.restrictKeys (_local e) names then (e, walks) else settle e'
   in settle begin

-- | What evaluating the definition may do, and the regions held in it, its
-- own among them if it has no parameters and its right side may have an
-- effect. A function's is what its body does to names it does not bind,
-- charged where it is written as a lambda's is.
definition :: Env -> Can.Def -> (Effect, Set.Set A.Region)
definition env def = definitionOf def (walk env def)

definitionOf :: Can.Def -> (Summary, Effect, Set.Set A.Region, Effect) -> (Effect, Set.Set A.Region)
definitionOf def ((o, _, _, _, _), outside, held, raw)
  | isFunction def = (outside <> Effect o Set.empty Set.empty, held)
  | otherwise = (raw, if effectful raw then Set.insert (defRegion def) held else held)

summaryOf :: Env -> Can.Expr_ -> Maybe Summary
summaryOf env e =
  case e of
    Can.VarLocal name -> Map.lookup name (_local env)
    Can.VarTopLevel _ name -> Map.lookup name (_top env)
    Can.VarForeign home name _ -> foreignOf env home name
    _ -> Nothing

foreignOf :: Env -> ModuleName.Canonical -> Name -> Maybe Summary
foreignOf env home name
  | home == _home env = Map.lookup name (_top env)
  | otherwise = Map.lookup name =<< Map.lookup (ModuleName._module home) (_imported env)

-- | The names an expression mentions whose values it may hand on: its locals
-- and the module's top-level values.
mentions :: Env -> Can.Expr -> Set.Set Name
mentions env (Can.Expr _ _ e) =
  let go = mentions env
   in case e of
        Can.VarLocal name -> Set.singleton name
        Can.VarTopLevel _ name | Set.member name (_values env) -> Set.singleton name
        Can.Array es -> Set.unions (map go es)
        Can.Negate x -> go x
        Can.Annotated x _ -> go x
        Can.Binop _ _ _ l r -> Set.union (go l) (go r)
        Can.Lambda ps body -> Set.difference (go body) (Set.fromList (concatMap patternNames ps))
        -- a call's answer may be what it was handed, or what a closure it
        -- calls holds; the function a top-level name gives holds nothing
        --
        -- a known function that takes arguments answers what it took, as
        -- Builder.pushLast answers its builder, not the value pushed
        Can.Call f args ->
          let (Can.Expr _ _ c, given) = spine f args
              callee =
                case c of
                  Can.VarTopLevel _ _ -> Set.empty
                  Can.VarForeign _ _ _ -> Set.empty
                  _ -> go f
           in case summaryOf env c of
                Just (_, writtenAt@(_ : _), _, _, _) ->
                  Set.unions [go a | i <- writtenAt, a <- take 1 (drop i given)]
                _ -> Set.unions (callee : map go given)
        Can.If branches final -> Set.unions (go final : concatMap (\(c, b) -> [go c, go b]) branches)
        Can.Let def body -> Set.union (go (defBody def)) (go body)
        Can.LetRec ds body -> Set.unions (go body : map (go . defBody) ds)
        Can.LetDestruct _ value body -> Set.union (go value) (go body)
        Can.Case scrutinee branches -> Set.unions (go scrutinee : [go b | Can.CaseBranch _ b <- branches])
        Can.Access x _ -> go x
        Can.Update x fields -> Set.unions (go x : [go v | Can.FieldUpdate _ v <- Map.elems fields])
        Can.Record fields -> Set.unions (map go (Map.elems fields))
        _ -> Set.empty

-- | What handing the expression to a parameter that is called may do: the
-- closures it holds are called. One written in it, or in a known function
-- that made it, is charged where it is written; one a name not known holds is
-- a call of that name; and one that a branch, a @let@ or a call not known
-- answers is a call of something ('anything').
handed :: Env -> Can.Expr -> Effect
handed env (Can.Expr _ _ e) =
  case e of
    Can.VarLocal name
      | Map.member name (_local env) -> mempty
      | otherwise -> calling name
    Can.VarDebug _ name _ -> debug name
    Can.Annotated x _ -> handed env x
    Can.Record fields -> mconcat (map (handed env) (Map.elems fields))
    Can.Array es -> mconcat (map (handed env) es)
    Can.Update x fields -> mconcat (handed env x : [handed env v | Can.FieldUpdate _ v <- Map.elems fields])
    Can.Access x _ -> handed env x
    Can.Call f args
      | (Can.Expr _ _ callee, given) <- spine f args ->
          case callee of
            Can.VarCtor _ _ _ _ _ -> mconcat (map (handed env) given)
            _
              | Just summary@(o, _, _, _, takes) <- summaryOf env callee ->
                  -- a partial call is a closure over what it was given,
                  -- which runs when it is called
                  if length given < takes
                    then Effect o Set.empty Set.empty <> capturedCalls env summary given
                    else mempty
            _ -> anything
    Can.If _ _ -> anything
    Can.Case _ _ -> anything
    Can.Let _ _ -> anything
    Can.LetRec _ _ -> anything
    Can.LetDestruct _ _ _ -> anything
    _ -> mempty

-- | Whether a name or a call that is not a constructor's is a writer: from
-- its summary, with nothing walked.
leafWriter :: Env -> Can.Expr_ -> Bool
leafWriter env e =
  case e of
    Can.VarLocal name -> maybe False writes (Map.lookup name (_local env))
    Can.VarTopLevel _ _ -> maybe False writes (summaryOf env e)
    Can.VarForeign _ _ _ -> maybe False writes (summaryOf env e)
    Can.Call f args
      | (Can.Expr _ _ callee, given) <- spine f args ->
          -- a partial call of a function that writes a later parameter
          -- is one that writes what it is handed
          maybe False (\summary -> answers summary || partialWriter (length given) summary) (summaryOf env callee)
    _ -> False
  where
    writes (_, w, _, _, _) = not (null w)
    answers (_, _, _, a, _) = a
    partialWriter given (_, w, _, _, _) = any (>= given) w

-- | `Debug.log` prints, so a value built twice would print twice;
-- `Debug.todo` stops the program, so it cannot happen twice.
debug :: Name -> Effect
debug name =
  if name == Name.fromChars "todo" then mempty else own

-- | A call's callee and every argument given it, through calls of calls.
spine :: Can.Expr -> [Can.Expr] -> (Can.Expr, [Can.Expr])
spine f args =
  case f of
    Can.Expr _ _ (Can.Call g first) -> spine g (first ++ args)
    _ -> (f, args)

-- | A call's effect beyond its parts': the callee's own, the writes of what
-- the parameters it writes are handed, what the parameters it calls are
-- handed, and, when it is handed a function that writes its parameters, a
-- write of everything it is handed. A callee not known is a call of it.
call :: Env -> Can.Expr -> Bool -> [Can.Expr] -> [Bool] -> Effect
call env (Can.Expr _ _ c) calleeWriter args argWriters =
  let everything = Set.unions (map (mentions env) args)
      handedWriter = if or argWriters then writing everything else mempty
      handedAll = mconcat (map (handed env) args) <> handedWriter
      handedAt positions = mconcat [handed env a | i <- positions, Just a <- [nth i]] <> handedWriter
   in case summaryOf env c of
        Just (o, writtenAt, calledAt, _, takes)
          -- a partial call runs nothing yet; what it captured at a written
          -- position is charged now, since its later call cannot name it
          | length args < takes ->
              writing (Set.unions [mentions env a | i <- writtenAt, Just a <- [nth i]])
                <> handedWriter
          | otherwise ->
              Effect o Set.empty Set.empty
                <> writing (Set.unions [mentions env a | i <- writtenAt, Just a <- [nth i]])
                <> mconcat [handed env a | i <- calledAt, Just a <- [nth i]]
                <> handedWriter
        Nothing ->
          case c of
            Can.VarLocal name -> calling name
            Can.VarCtor _ _ _ _ _ -> mempty
            Can.Accessor _ -> mempty
            Can.VarPrim _ annotation -> handedAt (functionPositions annotation)
            Can.VarKernel _ _ -> handedAll
            Can.VarExtern _ _ _ annotation -> handedAt (functionPositions annotation)
            Can.VarMethod _ _ _ annotation -> handedAt (functionPositions annotation)
            Can.VarOperator _ _ _ annotation -> handedAt (functionPositions annotation)
            Can.Lambda _ _ -> handedAll <> (if calleeWriter then writing everything else mempty)
            Can.VarDebug _ name _ -> debug name
            _ -> anything
  where
    nth i = Maybe.listToMaybe (drop i args)

-- | The writes of an expression a binder's scope ends on: a write of one of
-- its names is a write of what it was bound to, the names given.
rebind :: [Name] -> Set.Set Name -> (Effect, Set.Set A.Region) -> (Effect, Set.Set A.Region)
rebind names to (Effect o c w, held) =
  let bound = Set.fromList names
      reaches = not (Set.null (Set.intersection w bound))
   in (Effect o c (Set.union (Set.difference w bound) (if reaches then to else Set.empty)), held)

-- | As 'rebind', and a call of one of the names is a call of what the
-- expression they were bound from holds ('handed').
rebindCalls :: Env -> [Name] -> Can.Expr -> (Effect, Set.Set A.Region) -> (Effect, Set.Set A.Region)
rebindCalls env names from inner =
  let bound = Set.fromList names
      (Effect o c w, held) = rebind names (mentions env from) inner
      calls = not (Set.null (Set.intersection c bound))
   in (Effect o (Set.difference c bound) w <> (if calls then handed env from else mempty), held)

-- | What evaluating the expression may do, anywhere in it, and the regions
-- held inside it; and whether it is a writer, in the same walk. A call
-- needs to know whether what it is handed writes, and a lambda knows it
-- only from its body's walk; were it found by a walk of its own, each
-- lambda inside another would be walked twice for each level around it.
--
-- A writer is a function that may write what it is handed:
-- one whose summary writes a parameter, a lambda that writes one of its own,
-- or a record, an array, a branch or a constructor holding one.
--
-- A name this does not know, a parameter or a field, is not one: what it
-- holds was written where it was handed in, and is charged there, and a call
-- of it is a call of a name not known ('handed').
walkExpr :: Env -> Can.Expr -> ((Effect, Set.Set A.Region), Bool)
walkExpr env (Can.Expr _ _ e) =
  let go = walkExpr env
      effects = fst . go
      many = mconcat . map effects
      plain r = (r, False)
   in case e of
        Can.VarDebug _ name _ -> plain (debug name, Set.empty)
        Can.Array es ->
          let walked = map go es
           in (mconcat (map fst walked), any snd walked)
        Can.Negate x -> plain (effects x)
        Can.Annotated x _ -> go x
        Can.Binop _ target _ l r ->
          let (left, leftWriter) = go l
              (right, rightWriter) = go r
              opCall =
                case target of
                  Can.OpValue home name ->
                    case foreignOf env home name of
                      Just (o, writtenAt, calledAt, _, _) ->
                        let nth i = Maybe.listToMaybe (drop i [l, r])
                         in Effect o Set.empty Set.empty
                              <> writing (Set.unions [mentions env a | i <- writtenAt, Just a <- [nth i]])
                              <> mconcat [handed env a | i <- calledAt, Just a <- [nth i]]
                              <> (if leftWriter || rightWriter then writing (Set.union (mentions env l) (mentions env r)) else mempty)
                      Nothing -> own
                  Can.OpMethod _ _ _ -> mempty
           in plain ((opCall, Set.empty) <> left <> right)
        Can.Lambda ps body ->
          -- a write of a parameter is the lambda's own, which a call that
          -- hands it something charges ('walkExpr')
          let names = concatMap patternNames ps
              walked@(Effect _ _ written, _) = effects body
           in (rebind names Set.empty walked, any (`Set.member` written) names)
        Can.Call f args ->
          let (callee@(Can.Expr _ _ c), given) = spine f args
              (calleeEffect, calleeWriter) = go callee
              walked = map go given
              isWriter =
                case c of
                  Can.VarCtor _ _ _ _ _ -> any snd walked
                  _ -> leafWriter env e
           in ((call env callee calleeWriter given (map snd walked), Set.empty) <> calleeEffect <> mconcat (map fst walked), isWriter)
        Can.If branches final ->
          let walked = map go (final : map snd branches)
           in (many (map fst branches) <> mconcat (map fst walked), any snd walked)
        Can.Let def body ->
          -- a 'Can.Let' is not recursive (a recursive one is a
          -- 'Can.LetRec'), so its right side is walked once, outside it
          let walked@(summary, _, _, _) = walk env def
              known = isFunction def || Maybe.isJust (partialOf env (defBody def))
              inner = if known then env {_local = Map.insert (defName def) summary (_local env)} else env
              (rest, restWriter) = walkExpr inner body
           in (definitionOf def walked <> rebindCalls env [defName def] (defBody def) rest, restWriter)
        Can.LetRec ds body ->
          let (inner, walks) = withLocals env ds
              (rest, restWriter) = walkExpr inner body
           in ( mconcat [definitionOf d w | (d, w) <- walks]
                  <> rebind (map defName ds) (Set.unions (map (mentions env . defBody) ds)) rest,
                restWriter
              )
        Can.LetDestruct pattern value body ->
          let (effect, held) = effects value
              bound = if effectful effect then Set.fromList (patternRegions pattern) else Set.empty
              (rest, restWriter) = go body
           in ((effect, Set.union bound held) <> rebindCalls env (patternNames pattern) value rest, restWriter)
        Can.Case scrutinee branches ->
          let walked = [(p, go b) | Can.CaseBranch p b <- branches]
           in ( effects scrutinee
                  <> mconcat [rebindCalls env (patternNames p) scrutinee r | (p, (r, _)) <- walked],
                or [w | (_, (_, w)) <- walked]
              )
        Can.Access x _ -> plain (effects x)
        Can.Update x fields -> plain (many (x : [v | Can.FieldUpdate _ v <- Map.elems fields]))
        Can.Record fields ->
          let walked = map go (Map.elems fields)
           in (mconcat (map fst walked), any snd walked)
        _ -> plain (mempty, Set.empty) `withWriter` leafWriter env e
  where
    withWriter (r, _) w = (r, w)

-- | The regions of the names a pattern binds, as "Type.Constrain.Pattern"
-- puts them in a header.
patternRegions :: Can.Pattern -> [A.Region]
patternRegions (A.At region p) =
  case p of
    Can.PVar _ -> [region]
    Can.PAlias inner _ -> region : patternRegions inner
    Can.PRecord fields -> concat [patternRegions sub | A.At _ (Can.PRFieldPattern _ sub) <- fields]
    Can.PArray ps -> concatMap patternRegions ps
    Can.PCtor {Can._p_args = args} -> concatMap (patternRegions . Can._arg) args
    _ -> []

patternNames :: Can.Pattern -> [Name]
patternNames (A.At _ p) =
  case p of
    Can.PVar name -> [name]
    Can.PAlias inner name -> name : patternNames inner
    Can.PRecord fields -> concat [patternNames sub | A.At _ (Can.PRFieldPattern _ sub) <- fields]
    Can.PArray ps -> concatMap patternNames ps
    Can.PCtor {Can._p_args = args} -> concatMap (patternNames . Can._arg) args
    _ -> []

