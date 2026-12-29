{-# OPTIONS_GHC -Wall #-}

-- | The rules a @\@lemma@ is held to (geng-lang @m4-lemmas.md@ §LM20,
-- Dbee17-Dbee19): a function answering @{}@ whose annotation is a fact it
-- proves, used by calling it, @_ = lemma args@. It answers @{}@, and it
-- refines something, or it proves nothing. Its answer may be written
-- @({} where P)@ with no name, which nothing else may write.
module Canonicalize.Lemma
  ( check,
    noUnnamed,
  )
where

import AST.Canonical qualified as Can
import AST.Source qualified as Src
import Data.Map qualified as Map
import Data.Maybe qualified as Maybe
import Data.Name qualified as Name
import Data.Set qualified as Set
import Reporting.Annotation qualified as A
import Reporting.Error.Canonicalize qualified as Error
import Reporting.Result qualified as Result

type Result i w a =
  Result.Result i w Error.Error a

-- | Every value the module declares, against whether it is a lemma.
check :: [A.Located Name.Name] -> Can.Decls -> Result i w ()
check lemmas decls =
  let named = Set.fromList (map A.toValue lemmas)
   in mapM_ (checkDef named) (defs decls)

checkDef :: Set.Set Name.Name -> Can.Def -> Result i w ()
checkDef named def =
  case def of
    Can.TypedDef (A.At region name) _ _ _ resultType refinements
      | Set.member name named ->
          if not (isUnit resultType)
            then Result.throw (Error.LemmaNotUnit region name)
            else
              if not (any (Maybe.isJust . Can._ref_predicate) refinements)
                then Result.throw (Error.LemmaPromisesNothing region name)
                else mapM_ (unnamedOnlyAnswer name) refinements
      | otherwise ->
          noUnnamed name refinements
    Can.Def _ (A.At region name) _ _
      | Set.member name named ->
          Result.throw (Error.LemmaNotUnit region name)
    _ ->
      Result.ok ()

-- | A lemma's refinement with no name is its answer's, @({} where P)@.
unnamedOnlyAnswer :: Name.Name -> Can.Refinement -> Result i w ()
unnamedOnlyAnswer def refinement =
  if isUnnamed refinement && not (all (== Can.Result) (Can._ref_path refinement))
    then Result.throw (Error.UnnamedOutsideLemma (Can._ref_region refinement) def True)
    else Result.ok ()

-- | A signature that is not a lemma's names every refined type it writes.
noUnnamed :: Name.Name -> [Can.Refinement] -> Result i w ()
noUnnamed def refinements =
  case filter isUnnamed refinements of
    [] -> Result.ok ()
    refinement : _ -> Result.throw (Error.UnnamedOutsideLemma (Can._ref_region refinement) def False)

isUnnamed :: Can.Refinement -> Bool
isUnnamed refinement =
  A.toValue (Can._ref_name refinement) == Src.unnamed

isUnit :: Can.Type -> Bool
isUnit tipe =
  case tipe of
    Can.TRecord fields Nothing -> Map.null fields
    Can.TAlias _ _ _ (Can.Filled _ inner) -> isUnit inner
    Can.TAlias _ _ _ (Can.Holey _ inner) -> isUnit inner
    _ -> False

defs :: Can.Decls -> [Can.Def]
defs decls =
  case decls of
    Can.Declare def rest -> def : defs rest
    Can.DeclareRec def more rest -> def : more ++ defs rest
    Can.SaveTheEnvironment -> []
