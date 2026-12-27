{-# OPTIONS_GHC -Wall #-}

-- | How long the binary's front takes on each module, the bar for the front
-- in Geng (geng-lang @m4-self-host.md@ §SH42, P4 step 5).
--
-- Under @GENG_DUMP_FRONT_TIMES=<dir>@, each module writes
-- @<dir>/<package>/<Module>.parse.ns@, a line for @parse@, and
-- @<Module>.front.ns@, a line each for @canonicalize@ (numbering included)
-- and @constrain-solve@, the constraint made and solved: a phase's name, a
-- space and its nanoseconds by the monotonic clock. A module canonicalize
-- refuses has no @constrain-solve@ line, and one the parser refuses writes
-- nothing. "Compile" writes @<Module>.later.ns@ too, for what comes after the
-- solve (P4 step 3, §SH44): @core-types@ (the solver's lazy Core node
-- types), @resolve@ (the instances, defaulting's rounds
-- and the elaboration, forced by its 'show'), @checks@ (capabilities,
-- patterns, literals and @main@) and @lower@ (the module's Core, forced by
-- its wire encoding).
--
-- Each phase runs again from its input, beside the build's own, so that
-- it is timed from nothing evaluated. The Haskell is lazy and the clock
-- would count whatever the phase leaves unevaluated against whatever
-- forces it, so a phase is forced through its result in full: the parsed
-- and the canonical module by their 'show', the time to walk the result
-- once it is evaluated taken away, the fastest of three walks after the
-- first; the solve as 'SolveDump.solveTimed' forces it, its maps as far as
-- their sizes. The difference is signed: on a small module the clock's noise can make it
-- negative, and a sum over many modules is then not biased.
module Gren.FrontTimes
  ( directory,
    parse,
    front,
    forced,
    write,
  )
where

import AST.Canonical qualified as Can
import AST.Source qualified as Src
import Canonicalize.Module qualified as Canonicalize
import Canonicalize.NodeId qualified as NodeId
import Control.Exception (evaluate)
import Data.ByteString qualified as BS
import Data.Map qualified as Map
import Data.Name qualified as Name
import Environment qualified
import GHC.Clock (getMonotonicTimeNSec)
import Gren.Interface qualified as I
import Gren.ModuleName qualified as ModuleName
import Gren.Package qualified as Pkg
import Parse.Module qualified as Parse
import Reporting.Result qualified as R
import System.Directory qualified as Dir
import System.FilePath ((<.>), (</>))
import System.IO.Unsafe (unsafePerformIO)
import Type.Constrain.Module qualified as Constrain
import Type.Effect qualified as Effect
import Type.Solve qualified as Solve
import Type.SolveDump qualified as SolveDump

-- | @GENG_DUMP_FRONT_TIMES@, read once.
directory :: Maybe FilePath
directory =
  unsafePerformIO (Environment.lookup "GENG_DUMP_FRONT_TIMES")
{-# NOINLINE directory #-}

-- | The parse of the bytes a module was read from, timed. The module's name is the parse's, so nothing is
-- written for a module the parser refuses.
parse :: Parse.ProjectType -> Pkg.Name -> BS.ByteString -> IO ()
parse projectType pkg bytes =
  case directory of
    Nothing ->
      return ()
    Just dir ->
      do
        let result = Parse.fromByteString projectType bytes
        ns <- forced (return result) (return . either (const 0) (length . show))
        case result of
          Left _ ->
            return ()
          Right modul ->
            write dir (ModuleName.Canonical pkg (Src.getName modul)) "parse" [("parse", ns)]

-- | Canonicalize, constrain and solve, each timed, for a module about to be
-- compiled.
front :: Pkg.Name -> Map.Map ModuleName.Raw I.Interface -> Src.Module -> IO ()
front pkg ifaces modul =
  case directory of
    Nothing ->
      return ()
    Just dir ->
      do
        let home = ModuleName.Canonical pkg (Src.getName modul)
            result = NodeId.number <$> snd (R.run (Canonicalize.canonicalize pkg ifaces modul))
        canonicalize <- forced (return result) (return . either (const 0) (length . show))
        case result of
          Left _ ->
            write dir home "front" [("canonicalize", canonicalize)]
          Right canonical ->
            do
              phases <- constrainAndSolve ifaces canonical
              write dir home "front" (("canonicalize", canonicalize) : phases)

-- | The effect restriction's definitions found, and the constraint made and
-- solved, timed together: the solve walks the
-- whole constraint, so it is what forces it. (Forced through its dump
-- instead, the first walk is not the dump's walk: the encoder shares a
-- value by its 'StableName', which an unevaluated thunk does not share with
-- the value it becomes.)
constrainAndSolve :: Map.Map ModuleName.Raw I.Interface -> Can.Module -> IO [(String, Integer)]
constrainAndSolve ifaces canonical =
  do
    start <- getMonotonicTimeNSec
    constraint <- Constrain.constrain canonical
    solved <- Solve.run (Effect.fixed (Map.map I._effects ifaces) canonical) constraint
    _ <- evaluate (SolveDump.spine solved)
    end <- getMonotonicTimeNSec
    return [("constrain-solve", toInteger (end - start))]

-- | A phase, its result walked in full, less the fastest of three walks of
-- the result once it is evaluated.
forced :: IO a -> (a -> IO Int) -> IO Integer
forced phase walk =
  do
    start <- getMonotonicTimeNSec
    a <- phase
    _ <- evaluate =<< walk a
    once <- getMonotonicTimeNSec
    walks <- mapM (\_ -> timed (walk a)) [1 :: Int, 2, 3]
    return (toInteger (once - start) - minimum walks)

timed :: IO Int -> IO Integer
timed walk =
  do
    start <- getMonotonicTimeNSec
    _ <- evaluate =<< walk
    end <- getMonotonicTimeNSec
    return (toInteger (end - start))

-- | Each phase's file of its own, @<Module>.parse.ns@ and
-- @<Module>.front.ns@, since a module's parse and its compile can be on
-- different threads.
write :: FilePath -> ModuleName.Canonical -> String -> [(String, Integer)] -> IO ()
write dir (ModuleName.Canonical pkg modName) ext phases =
  do
    let folder = dir </> Pkg.toChars pkg
        path = folder </> Name.toChars modName <.> ext <.> "ns"
    Dir.createDirectoryIfMissing True folder
    writeFile path (concatMap (\(name, ns) -> name ++ " " ++ show ns ++ "\n") phases)
