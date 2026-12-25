module Deps.Diff
  ( diff,
    Verdict (..),
    Verdicts,
    refinementCandidates,
    PackageChanges (..),
    ModuleChanges (..),
    Changes (..),
    InstanceKey,
    moduleChangeMagnitude,
    toMagnitude,
    bump,
  )
where

import Control.Monad (zipWithM)
import Data.Function (on)
import Data.List qualified as List
import Data.Map qualified as Map
import Data.Name qualified as Name
import Data.Set qualified as Set
import Core.Target qualified as Target
import Gren.Compiler.Type qualified as Type
import Gren.Docs qualified as Docs
import Gren.Magnitude qualified as M
import Gren.ModuleName qualified as ModuleName
import Gren.Version qualified as V

-- CHANGES

data PackageChanges = PackageChanges
  { _modules_added :: [ModuleName.Raw],
    _modules_changed :: Map.Map ModuleName.Raw ModuleChanges,
    _modules_removed :: [ModuleName.Raw]
  }

data ModuleChanges = ModuleChanges
  { _unions :: Changes Name.Name Docs.Union,
    _aliases :: Changes Name.Name Docs.Alias,
    _values :: Changes Name.Name Docs.Value,
    _binops :: Changes Name.Name Docs.Binop,
    _classes :: Changes Name.Name Docs.Class,
    -- | A type's instances are part of its interface: without its @Eq@ it is
    -- no @Dict@ key (geng-lang @m4-self-host.md@ §SH69, Dnene221).
    _instances :: Changes InstanceKey Docs.Instance,
    -- | The verdict on each changed value whose erased type is the same and
    -- whose refinements are not (D855). A changed value not here is MAJOR.
    _valueVerdicts :: Map.Map Name.Name Verdict,
    -- | The targets a program that uses the module could be built for and no
    -- longer can, and the ones it now can (geng-lang @geng-doc.md@ §DC13,
    -- Dgmk49): a lost one is MAJOR, a gained one MINOR. Both empty when
    -- either version's documentation has no targets.
    _targetsLost :: [Target.Target],
    _targetsGained :: [Target.Target]
  }

-- | An instance by its class and its type's constructor, public names both.
type InstanceKey =
  (Name.Name, Name.Name)

-- | What the refinement checker says of a value whose erased type did not
-- change and whose signature's names did (geng-lang @m4-refine.md@ §RF29,
-- D855): the magnitude entailment gives it (D807), and a line for each
-- predicate that changed, saying how.
data Verdict = Verdict M.Magnitude [String]

-- | Two verdicts on one value: the larger magnitude, and both's reasons.
instance Semigroup Verdict where
  Verdict m1 r1 <> Verdict m2 r2 = Verdict (max m1 m2) (r1 ++ r2)

-- | What a value's ownership facts say of a change to it (geng-lang
-- @m4-own.md@ §OW33, D974): each fact restricts its callers, so one the new
-- version has and the old does not is MAJOR, and one it lost is MINOR. A fact
-- is matched by its parameter's index, not its name, and a type parameter's
-- by the renaming the type comparison found. A parameter's @hands@ is a
-- weaker @takes@ (D1034): against the other version's @takes@ of the same
-- parameter it is left out, so that @takes@ to @hands@ is a @takes@ lost
-- (MINOR) and @hands@ to @takes@ one gained (MAJOR).
ownershipVerdict :: Docs.Value -> Docs.Value -> Verdict
ownershipVerdict (Docs.Value _ oldType _ oldFacts _) (Docs.Value _ newType _ newFacts _) =
  let renamed = Map.fromList (maybe [] id (diffType oldType newType))
      rename fact =
        case fact of
          Docs.KeepsTwice v -> Docs.KeepsTwice (Map.findWithDefault v v renamed)
          _ -> fact
      takesIn facts = [i | Docs.Takes i _ <- facts]
      weaker others fact =
        case fact of
          Docs.Hands i _ _ _ _ -> i `elem` takesIn others
          _ -> False
      oldFacts' = filter (not . weaker newFacts) oldFacts
      newFacts' = filter (not . weaker oldFacts) newFacts
      oldKeys = map (Docs.factKey . rename) oldFacts'
      newKeys = map Docs.factKey newFacts'
      gained = [f | f <- newFacts', Docs.factKey f `notElem` oldKeys]
      lost = [f | f <- oldFacts', Docs.factKey (rename f) `notElem` newKeys]
      magnitude
        | not (null gained) = M.MAJOR
        | not (null lost) = M.MINOR
        | otherwise = M.PATCH
      handsIn facts i = [f | f@(Docs.Hands h _ _ _ _) <- facts, h == i]
      lostWords fact =
        case fact of
          Docs.Takes i _ | (h : _) <- handsIn newFacts i -> "It now " ++ Docs.factWords h ++ ", which asks less of a caller."
          _ -> noLonger (Docs.factWords fact)
   in Verdict magnitude (map (now . Docs.factWords) gained ++ map lostWords lost)
  where
    now said =
      case List.stripPrefix "may " said of
        Just rest -> "It may now " ++ rest ++ ", which asks more of a caller."
        Nothing -> "It now " ++ said ++ ", which asks more of a caller."
    noLonger said =
      case List.stripPrefix "may " said of
        Just rest -> "It can no longer " ++ rest ++ ", which asks less of a caller."
        Nothing -> "It no longer " ++ said ++ ", which asks less of a caller."

-- | What a value's being a @\@measure@ says of a change to it (geng-lang
-- @m4-refine-t1.md@ TO14): a refinement that names a measure is compared by
-- its text, so a measure whose declaration is written otherwise changes what
-- every such refinement means, and is MAJOR, as one that is no longer a
-- measure is; one that has become a measure may be named where it could not
-- be, MINOR (review-2026-11-21 R17). Its text as written is what is held, so
-- a measure only reformatted is MAJOR too.
measureVerdict :: Maybe String -> Maybe String -> Verdict
measureVerdict old new =
  case (old, new) of
    (Just o, Just n)
      | o /= n -> Verdict M.MAJOR ["It is a measure whose declaration changed, so each refinement that names it means something else."]
    (Just _, Nothing) -> Verdict M.MAJOR ["It is no longer a measure, so a refinement may not name it."]
    (Nothing, Just _) -> Verdict M.MINOR ["It is now a measure, which a refinement may name."]
    _ -> Verdict M.PATCH []

-- | The verdicts, by module and value.
type Verdicts =
  Map.Map (ModuleName.Raw, Name.Name) Verdict

-- | The values the type comparison cannot decide: exposed in both versions,
-- their erased types equivalent, and the names their signatures give, with
-- their predicates, not the same. The refinement checker decides each (D810).
refinementCandidates :: Docs.Documentation -> Docs.Documentation -> [(ModuleName.Raw, Name.Name)]
refinementCandidates oldDocs newDocs =
  [ (home, name)
  | (home, (Docs.Module _ _ _ _ oldValues _ _ _ _ _, Docs.Module _ _ _ _ newValues _ _ _ _ _)) <- Map.toList (Map.intersectionWith (,) oldDocs newDocs),
    (name, (old, new)) <- Map.toList (Map.intersectionWith (,) oldValues newValues),
    isEquivalentValue old new,
    not (sameNamed old new)
  ]

sameNamed :: Docs.Value -> Docs.Value -> Bool
sameNamed (Docs.Value _ _ n1 _ _) (Docs.Value _ _ n2 _ _) =
  map key (filter refines n1) == map key (filter refines n2)
  where
    key (Docs.Named path name source _) = (path, name, source)
    -- A name there only to say @taken@ refines nothing; what a change to
    -- @taken@ is, is geng-lang @m4-own.md@ §OW16.6's sixth piece.
    refines n = not (Docs._namedTaken n && null (Docs._namedSource n))

data Changes k v = Changes
  { _added :: Map.Map k v,
    _changed :: Map.Map k (v, v),
    _removed :: Map.Map k v
  }

getChanges :: (Ord k) => (v -> v -> Bool) -> Map.Map k v -> Map.Map k v -> Changes k v
getChanges isEquivalent old new =
  let overlap = Map.intersectionWith (,) old new
      changed = Map.filter (not . uncurry isEquivalent) overlap
   in Changes (Map.difference new old) changed (Map.difference old new)

-- DIFF

-- | The changes from one version's documentation to the next. A value whose
-- erased type is the same and whose refinements are not has the magnitude its
-- verdict gives, and is no change at all when that is PATCH (D855).
diff :: Verdicts -> Docs.Documentation -> Docs.Documentation -> PackageChanges
diff verdicts oldDocs newDocs =
  let filterOutPatches chngs =
        Map.filter (\chng -> moduleChangeMagnitude chng /= M.PATCH) chngs

      (Changes added changed removed) =
        getChanges (\_ _ -> False) oldDocs newDocs
   in PackageChanges
        (Map.keys added)
        (filterOutPatches (Map.mapWithKey (diffModule verdicts (packageInstances oldDocs) (packageInstances newDocs)) changed))
        (Map.keys removed)

diffModule :: Verdicts -> Instances -> Instances -> ModuleName.Raw -> (Docs.Module, Docs.Module) -> ModuleChanges
diffModule verdicts allOld allNew home (Docs.Module _ _ u1 a1 v1 b1 m1 c1 i1 t1, Docs.Module _ _ u2 a2 v2 b2 m2 c2 i2 t2) =
  let verdictOf name old new
        | not (isEquivalentValue old new) = Nothing
        | otherwise =
            let refined
                  | sameNamed old new = Verdict M.PATCH []
                  | otherwise =
                      Map.findWithDefault
                        (Verdict M.MAJOR ["The refinement checker did not compare this signature's refinements."])
                        (home, name)
                        verdicts
             in Just (refined <> ownershipVerdict old new <> measureVerdict (Map.lookup name m1) (Map.lookup name m2))

      equivalent name old new =
        case verdictOf name old new of
          Just (Verdict M.PATCH _) -> True
          _ -> False

      values =
        getChangesWithKey equivalent v1 v2

      valueVerdicts =
        Map.mapMaybeWithKey (\name (old, new) -> verdictOf name old new) (_changed values)

      unions =
        getChanges isEquivalentUnion u1 u2

      classes =
        getChanges isEquivalentClass c1 c2

      -- Those of a type or a class that is itself new or gone go with it.
      ofOthers changedUnions changedClasses =
        Map.filterWithKey (\(cls, tipe) _ -> not (inModule changedClasses cls || inModule changedUnions tipe))
      inModule names public =
        any (\name -> Name.sepBy 0x2E {-.-} home name == public) (Map.keys names)

      instances =
        Changes
          (ofOthers (_added unions) (_added classes) (Map.difference (byKey i2) allOld))
          (Map.filter (not . uncurry isEquivalentInstance) (Map.intersectionWith (,) (byKey i1) allNew))
          (ofOthers (_removed unions) (_removed classes) (Map.difference (byKey i1) allNew))

      (lost, gained) =
        case (t1, t2) of
          (Just (Docs.Targets old _), Just (Docs.Targets new _)) ->
            (old List.\\ new, new List.\\ old)
          _ ->
            ([], [])
   in ModuleChanges
        unions
        (getChanges isEquivalentAlias a1 a2)
        values
        (getChanges isEquivalentBinop b1 b2)
        classes
        instances
        valueVerdicts
        lost
        gained

-- | A version's instances, whichever module each is in: one that moved from
-- its class's module to its type's is still there.
type Instances =
  Map.Map InstanceKey Docs.Instance

packageInstances :: Docs.Documentation -> Instances
packageInstances docs =
  Map.unions (map (byKey . Docs._instances) (Map.elems docs))

byKey :: [Docs.Instance] -> Instances
byKey instances =
  Map.fromList [((Docs._instClass i, constructor (Docs._instType i)), i) | i <- instances]
  where
    constructor tipe =
      case tipe of
        Type.Type name _ -> name
        _ -> Name.fromChars ""

getChangesWithKey :: (Ord k) => (k -> v -> v -> Bool) -> Map.Map k v -> Map.Map k v -> Changes k v
getChangesWithKey isEquivalent old new =
  let overlap = Map.intersectionWith (,) old new
      changed = Map.filterWithKey (\k (o, n) -> not (isEquivalent k o n)) overlap
   in Changes (Map.difference new old) changed (Map.difference old new)

-- EQUIVALENCE

isEquivalentUnion :: Docs.Union -> Docs.Union -> Bool
isEquivalentUnion old@(Docs.Union _ _ _ oldAffine _) new@(Docs.Union _ _ _ newAffine _) =
  oldAffine == newAffine && isEquivalentShape old new && sameContracts old new

-- | Two unions whose constructors' contracts are written the same, each by
-- its path, name and predicate, as a refined alias's are (D872): a caller's
-- construction and the checker's proofs about a match both read them, so a
-- change either way is MAJOR (review-2026-11-21 R17).
sameContracts :: Docs.Union -> Docs.Union -> Bool
sameContracts (Docs.Union _ _ _ _ old) (Docs.Union _ _ _ _ new) =
  map (fmap (map key)) old == map (fmap (map key)) new
  where
    key (Docs.Named path name source _) = (path, name, source)

-- | Two unions the same but for @\@affine@. The number of parameters is
-- compared by itself, since a constructor's arguments need not show them
-- (geng-lang @m4-self-host.md@ §SH69, Dnene221).
isEquivalentShape :: Docs.Union -> Docs.Union -> Bool
isEquivalentShape (Docs.Union oldComment oldVars oldCtors _ _) (Docs.Union newComment newVars newCtors _ _) =
  length oldVars == length newVars
    && length oldCtors == length newCtors
    && and (zipWith (==) (map fst oldCtors) (map fst newCtors))
    && and (Map.elems (Map.intersectionWith equiv (Map.fromList oldCtors) (Map.fromList newCtors)))
  where
    equiv :: [Type.Type] -> [Type.Type] -> Bool
    equiv oldTypes newTypes =
      let allEquivalent =
            zipWith
              isEquivalentAlias
              (map (\t -> Docs.Alias oldComment oldVars t [] []) oldTypes)
              (map (\t -> Docs.Alias newComment newVars t [] []) newTypes)
       in length oldTypes == length newTypes
            && and allEquivalent

isEquivalentAlias :: Docs.Alias -> Docs.Alias -> Bool
isEquivalentAlias (Docs.Alias _ oldVars oldType oldNamed oldElements) (Docs.Alias _ newVars newType newNamed newElements) =
  case diffType oldType newType of
    Nothing ->
      False
    Just renamings ->
      length oldVars == length newVars
        && isEquivalentRenaming (zip oldVars newVars ++ renamings)
        && map namedKey oldNamed == map namedKey newNamed
        -- and the elements its fields name, the same way (geng-lang
        -- @m4-refine-wrap.md@ §WR32)
        && map (fmap namedKey) oldElements == map (fmap namedKey) newElements

-- | A refined alias is the same only when its name and predicate are written
-- the same (geng-lang @m4-refine.md@ §RF35, D872): its users' callers and
-- their own proofs both read it, so a change either way is MAJOR.
namedKey :: Docs.Named -> (Name.Name, String)
namedKey (Docs.Named _ name source _) =
  (name, source)

isEquivalentValue :: Docs.Value -> Docs.Value -> Bool
isEquivalentValue (Docs.Value c1 t1 _ _ x1) (Docs.Value c2 t2 _ _ x2) =
  isEquivalentAlias (Docs.Alias c1 [] t1 [] []) (Docs.Alias c2 [] t2 [] [])
    && sameContext t1 t2 x1 x2

isEquivalentBinop :: Docs.Binop -> Docs.Binop -> Bool
isEquivalentBinop (Docs.Binop c1 t1 a1 p1 x1 _) (Docs.Binop c2 t2 a2 p2 x2 _) =
  isEquivalentAlias (Docs.Alias c1 [] t1 [] []) (Docs.Alias c2 [] t2 [] [])
    && sameContext t1 t2 x1 x2
    && a1 == a2
    && p1 == p2

-- | Two classes with the same methods, each method's signature the same but
-- for its variables' names, the class's own parameter among them.
isEquivalentClass :: Docs.Class -> Docs.Class -> Bool
isEquivalentClass (Docs.Class _ oldParam oldMethods) (Docs.Class _ newParam newMethods) =
  length oldMethods == length newMethods
    && and (zipWith equiv oldMethods newMethods)
  where
    equiv (Docs.Method n1 t1 x1 _) (Docs.Method n2 t2 x2 _) =
      n1 == n2
        && case diffType t1 t2 of
          Nothing -> False
          Just pairs ->
            isEquivalentRenaming ((oldParam, newParam) : pairs)
              && renamedContext ((oldParam, newParam) : pairs) x1 == Set.fromList x2

-- | Two instances that ask the same of their type's variables. How each came
-- to be, and its words, are not compared.
isEquivalentInstance :: Docs.Instance -> Docs.Instance -> Bool
isEquivalentInstance old new =
  case diffType (Docs._instType old) (Docs._instType new) of
    Nothing -> False
    Just pairs -> renamedContext pairs (Docs._instContext old) == Set.fromList (Docs._instContext new)

-- | A context with each variable renamed as the types say it was.
renamedContext :: [(Name.Name, Name.Name)] -> Docs.Context -> Set.Set (Name.Name, Name.Name)
renamedContext pairs context =
  let renamed = Map.fromList pairs
   in Set.fromList [(cls, Map.findWithDefault var var renamed) | (cls, var) <- context]

-- | Whether two signatures ask the same of their type variables (geng-lang
-- @geng-doc.md@ §DC4): the old context, with each variable renamed as the
-- types say it was, is the new one. A constraint added asks more of a
-- caller, one removed less, and either is a change; until the documentation
-- carried contexts, adding @Ord a =>@ to a signature was not seen at all.
sameContext :: Type.Type -> Type.Type -> Docs.Context -> Docs.Context -> Bool
sameContext t1 t2 old new =
  case diffType t1 t2 of
    Nothing ->
      False
    Just pairs ->
      renamedContext pairs old == Set.fromList new

-- DIFF TYPES

diffType :: Type.Type -> Type.Type -> Maybe [(Name.Name, Name.Name)]
diffType oldType newType =
  case (oldType, newType) of
    (Type.Var oldName, Type.Var newName) ->
      Just [(oldName, newName)]
    (Type.Lambda a b, Type.Lambda a' b') ->
      (++)
        <$> diffType a a'
        <*> diffType b b'
    (Type.Type oldName oldArgs, Type.Type newName newArgs) ->
      if not (isSameName oldName newName) || length oldArgs /= length newArgs
        then Nothing
        else concat <$> zipWithM diffType oldArgs newArgs
    (Type.Record fields maybeExt, Type.Record fields' maybeExt') ->
      case (maybeExt, maybeExt') of
        (Nothing, Just _) ->
          Nothing
        (Just _, Nothing) ->
          Nothing
        (Nothing, Nothing) ->
          diffFields fields fields'
        (Just oldExt, Just newExt) ->
          (:) (oldExt, newExt) <$> diffFields fields fields'
    (_, _) ->
      Nothing

-- handle very old docs that do not use qualified names
isSameName :: Name.Name -> Name.Name -> Bool
isSameName oldFullName newFullName =
  let dedot name =
        reverse (Name.splitDots name)
   in case (dedot oldFullName, dedot newFullName) of
        (oldName : [], newName : _) ->
          oldName == newName
        (oldName : _, newName : []) ->
          oldName == newName
        _ ->
          oldFullName == newFullName

diffFields :: [(Name.Name, Type.Type)] -> [(Name.Name, Type.Type)] -> Maybe [(Name.Name, Name.Name)]
diffFields oldRawFields newRawFields =
  let sort = List.sortBy (compare `on` fst)
      oldFields = sort oldRawFields
      newFields = sort newRawFields
   in if length oldRawFields /= length newRawFields
        then Nothing
        else
          if or (zipWith ((/=) `on` fst) oldFields newFields)
            then Nothing
            else concat <$> zipWithM (diffType `on` snd) oldFields newFields

-- TYPE VARIABLES

isEquivalentRenaming :: [(Name.Name, Name.Name)] -> Bool
isEquivalentRenaming varPairs =
  let renamings =
        Map.toList (foldr insert Map.empty varPairs)

      insert (old, new) dict =
        Map.insertWith (++) old [new] dict

      verify (old, news) =
        case news of
          [] ->
            Nothing
          new : rest ->
            if all (new ==) rest
              then Just (old, new)
              else Nothing

      allUnique list =
        length list == Set.size (Set.fromList list)
   in case mapM verify renamings of
        Nothing ->
          False
        Just verifiedRenamings ->
          all compatibleVars verifiedRenamings
            && allUnique (map snd verifiedRenamings)

-- | Whether renaming a published signature's type variable is a breaking
-- change.
--
-- __It is not, ever.__ This had four categories and now has none.
-- `comparable` and `compappend` went when `core` declared `Ord`
-- (`docs/m1b-classes.md` §G29) and `number` and `appendable` go with D135, so
-- every type variable in a published signature is an ordinary name that can be
-- renamed to any other. What a variable is constrained by is written in the
-- __context__ now, and a context is part of the signature this compares — so
-- the question this function used to answer is asked somewhere it can be
-- answered exactly, instead of being guessed from a spelling.
compatibleVars :: (Name.Name, Name.Name) -> Bool
compatibleVars _ =
  True

-- MAGNITUDE

bump :: PackageChanges -> V.Version -> V.Version
bump changes version =
  case toMagnitude changes of
    M.PATCH ->
      V.bumpPatch version
    M.MINOR ->
      V.bumpMinor version
    M.MAJOR ->
      V.bumpMajor version

toMagnitude :: PackageChanges -> M.Magnitude
toMagnitude (PackageChanges added changed removed) =
  let addMag = if null added then M.PATCH else M.MINOR
      removeMag = if null removed then M.PATCH else M.MAJOR
      changeMags = map moduleChangeMagnitude (Map.elems changed)
   in maximum (addMag : removeMag : changeMags)

moduleChangeMagnitude :: ModuleChanges -> M.Magnitude
moduleChangeMagnitude (ModuleChanges unions aliases values binops classes instances verdicts lost gained) =
  maximum
    [ unionChangeMagnitude unions,
      changeMagnitude aliases,
      valueChangeMagnitude values verdicts,
      changeMagnitude binops,
      changeMagnitude classes,
      instanceChangeMagnitude instances,
      targetsMagnitude
    ]
  where
    targetsMagnitude
      | not (null lost) = M.MAJOR
      | not (null gained) = M.MINOR
      | otherwise = M.PATCH

-- | A changed value is MAJOR unless the refinement checker's verdict on it
-- says less (D855).
valueChangeMagnitude :: Changes Name.Name Docs.Value -> Map.Map Name.Name Verdict -> M.Magnitude
valueChangeMagnitude (Changes added changed removed) verdicts
  | Map.size removed > 0 = M.MAJOR
  | otherwise =
      maximum
        ( (if Map.size added > 0 then M.MINOR else M.PATCH)
            : [ maybe M.MAJOR (\(Verdict m _) -> m) (Map.lookup name verdicts)
              | name <- Map.keys changed
              ]
        )

-- | An instance lost is MAJOR, as is one that now asks something of its
-- type's variables that it did not; one gained, or one that asks less, is
-- MINOR (Dnene221).
instanceChangeMagnitude :: Changes InstanceKey Docs.Instance -> M.Magnitude
instanceChangeMagnitude (Changes added changed removed)
  | Map.size removed > 0 || any asksMore changed = M.MAJOR
  | Map.size added > 0 || Map.size changed > 0 = M.MINOR
  | otherwise = M.PATCH
  where
    asksMore (old, new) =
      case diffType (Docs._instType old) (Docs._instType new) of
        Nothing -> True
        Just pairs -> not (Set.fromList (Docs._instContext new) `Set.isSubsetOf` renamedContext pairs (Docs._instContext old))

changeMagnitude :: Changes k v -> M.Magnitude
changeMagnitude (Changes added changed removed)
  | Map.size removed > 0 || Map.size changed > 0 = M.MAJOR
  | Map.size added > 0 = M.MINOR
  | otherwise = M.PATCH

unionChangeMagnitude :: Changes Name.Name Docs.Union -> M.Magnitude
unionChangeMagnitude (Changes added changed removed)
  | Map.size removed > 0 = M.MAJOR
  | Map.size changed > 0 = unionChangesMagnitude changed
  | Map.size added > 0 = M.MINOR
  | otherwise = M.PATCH

-- | A type that was opaque and shows its constructors is MINOR, as one that
-- loses @\@affine@ is; one that gains it is MAJOR, since a value of it may no
-- longer be used twice (geng-lang @m4-own.md@ §OW33, D974), and so is one
-- whose constructors' contracts changed ('sameContracts') or that has another
-- number of parameters.
unionChangesMagnitude :: Map.Map Name.Name (Docs.Union, Docs.Union) -> M.Magnitude
unionChangesMagnitude unionChanges =
  maximum (M.PATCH : map one (Map.elems unionChanges))
  where
    one (old@(Docs.Union _ oldVars oldConstructors oldAffine _), new@(Docs.Union _ newVars newConstructors newAffine _))
      | length oldVars /= length newVars = M.MAJOR
      | newAffine && not oldAffine = M.MAJOR
      | not (sameContracts old new) = M.MAJOR
      | isEquivalentShape old new = M.MINOR
      | List.null oldConstructors && not (List.null newConstructors) = M.MINOR
      | otherwise = M.MAJOR
