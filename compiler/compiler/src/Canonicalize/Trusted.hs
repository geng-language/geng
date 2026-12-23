{-# OPTIONS_GHC -Wall #-}

-- | The rules a @\@trusted@ is held to (geng-lang @m4-lemmas.md@ §LM13,
-- Dbee8): a function whose annotation's refinements the checker assumes and
-- does not prove. It promises something: its annotation refines at least one
-- name. And it is a standard package's, since a trusted promise that is
-- false is a hole in every program that relies on it, and until @\@lemma@
-- there is no way for anyone else to show one.
module Canonicalize.Trusted
  ( check,
  )
where

import AST.Canonical qualified as Can
import Data.Maybe qualified as Maybe
import Data.Name qualified as Name
import Data.Set qualified as Set
import Gren.Package qualified as Pkg
import Reporting.Annotation qualified as A
import Reporting.Error.Canonicalize qualified as Error
import Reporting.Result qualified as Result

type Result i w a =
  Result.Result i w Error.Error a

-- | Every trusted value the module declares, against its definition and the
-- package it is in.
check :: Pkg.Name -> [A.Located Name.Name] -> Can.Decls -> Result i w ()
check pkg trusted decls =
  do
    let named = Set.fromList (map A.toValue trusted)
    -- what it promises first, so that the error a module outside the
    -- standard library is given for one that promises nothing is that
    mapM_ (promisesSomething named) (defs decls)
    if Pkg.isStandardName (Pkg.toChars pkg)
      then Result.ok ()
      else mapM_ (\(A.At region name) -> Result.throw (Error.TrustedOutsideStandard region name)) trusted

promisesSomething :: Set.Set Name.Name -> Can.Def -> Result i w ()
promisesSomething named def =
  case def of
    Can.TypedDef (A.At region name) _ _ _ _ refinements
      | Set.member name named,
        not (any (Maybe.isJust . Can._ref_predicate) refinements) ->
          Result.throw (Error.TrustedPromisesNothing region name)
    _ ->
      Result.ok ()

defs :: Can.Decls -> [Can.Def]
defs decls =
  case decls of
    Can.Declare def rest -> def : defs rest
    Can.DeclareRec def more rest -> def : more ++ defs rest
    Can.SaveTheEnvironment -> []
