-- | The environment, as the compiler reads it (geng-lang Dnene178,
-- @environment-variables.md@): __a variable whose value is empty is not set__.
-- The front end reads it by the same rule (@Terminal.Environment@), so that a
-- variable cannot be on in one half of the compiler and off in the other;
-- no-color.org asks the same of @NO_COLOR@. The front end also passes a
-- hand-off variable it did not set as empty, which this makes unset here.
module Environment
  ( lookup,
  )
where

import System.Environment qualified as Env
import Prelude hiding (lookup)

-- | The variable's value, unless it is unset or empty.
lookup :: String -> IO (Maybe String)
lookup name =
  do
    value <- Env.lookupEnv name
    return $ case value of
      Just v | v /= "" -> Just v
      _ -> Nothing
