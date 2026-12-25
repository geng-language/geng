{-# OPTIONS_GHC -Wall #-}

-- | 'System.Mem.StableName', made by one thread at a time.
--
-- GHC's @makeStableName#@ (9.10.3) is not safe on two threads at once: it
-- reads the table of names after it has let go of the table's lock, so a
-- thread that grows the table meanwhile, which moves it, leaves the other
-- reading freed memory. Modules are compiled at once, and the compiler
-- crashed so (geng-lang @m4-self-host.md@ §SH66, Dnene220). It is GHC's
-- #28003, not fixed as of 2026-12-24. Every stable name in the compiler is
-- made here.
module Data.StableName
  ( StableName,
    hashStableName,
    makeStableName,
  )
where

import Control.Concurrent.MVar (MVar, newMVar, withMVar)
import System.IO.Unsafe (unsafePerformIO)
import System.Mem.StableName (StableName, hashStableName)
import System.Mem.StableName qualified as Unlocked

lock :: MVar ()
lock =
  unsafePerformIO (newMVar ())
{-# NOINLINE lock #-}

makeStableName :: a -> IO (StableName a)
makeStableName value =
  withMVar lock (\_ -> Unlocked.makeStableName value)
