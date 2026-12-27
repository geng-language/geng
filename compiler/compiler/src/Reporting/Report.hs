{-# LANGUAGE OverloadedStrings #-}

module Reporting.Report
  ( Report (..),
    withHint,
  )
where

import Reporting.Annotation qualified as A
import Reporting.Doc qualified as D

-- BUILD REPORTS

data Report = Report
  { _title :: String,
    _region :: A.Region,
    _sgstns :: [String],
    _message :: D.Doc
  }

-- | The report with a paragraph more at its end.
withHint :: Report -> D.Doc -> Report
withHint report hint =
  report {_message = D.stack [_message report, hint]}
