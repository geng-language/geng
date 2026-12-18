{-# LANGUAGE OverloadedStrings #-}

module Json.DecodeSpec (spec) where

import Data.ByteString.Builder qualified as B
import Data.ByteString.Char8 qualified as BC
import Data.ByteString.Lazy.Char8 qualified as LBS
import Gren.Compiler.Type qualified as Type
import Json.Decode qualified as D
import Json.Encode qualified as E
import Json.String qualified as Json
import Test.Hspec (Spec, describe, it, shouldBe)

-- | A one-line JSON object whose @type@ string starts at the given column,
-- after a @pad@ string long enough to put it there.
placedAt :: Int -> BC.ByteString
placedAt column =
  let before = "{\"pad\":\"" :: String
      between = "\",\"type\":\"" :: String
      padding = column - 1 - length before - length between
   in BC.pack (before ++ replicate padding 'x' ++ between ++ "String.Parser.Parser Basics.Int\"}")

-- | The type read there, written back as JSON, or that it did not decode.
typeAt :: Int -> String
typeAt column =
  either
    (const "does not decode")
    (LBS.unpack . B.toLazyByteString . E.encodeUgly . Type.encode)
    (D.fromByteString (D.field "type" Type.decoder) (placedAt column))

-- | A JSON string, written as its quoted source, read the way the backend
-- reads a source file's text, as code points.
unescaped :: String -> Either String [Int]
unescaped quoted =
  either
    (const (Left "does not decode"))
    (Right . map fromEnum . Json.toChars)
    (D.fromByteString D.stringUnescaped (BC.pack quoted))

spec :: Spec
spec = do
  -- A front end may send a source with any character escaped: JSON.stringify
  -- escapes the controls, and Python's json.dumps every non-ASCII character
  -- too. Each must reach the parser as the character (geng-lang
  -- docs/upstream/compiler-json-escapes-in-sources.md, releasing.md §RL22.26).
  describe "stringUnescaped reads every JSON escape as its character" $ do
    it "the five it always read" $
      unescaped "\"\\t\\r\\n\\\"\\\\\"" `shouldBe` Right [9, 13, 10, 34, 92]
    it "\\b, \\f and \\/" $
      unescaped "\"\\b\\f\\/\"" `shouldBe` Right [8, 12, 47]
    it "a control, as JSON.stringify writes BEL" $
      unescaped "\"a\\u0007b\"" `shouldBe` Right [97, 7, 98]
    it "a letter outside ASCII, in either case of hex" $
      unescaped "\"\\u00e9\\u00E9\\u2013\"" `shouldBe` Right [0xE9, 0xE9, 0x2013]
    it "a surrogate pair, as one code point" $
      unescaped "\"\\ud83d\\ude00!\"" `shouldBe` Right [0x1F600, 33]
    it "a surrogate alone, as U+FFFD, which is what a UTF-8 decoder makes of one" $
      unescaped "\"\\ud83dx\\ude00\"" `shouldBe` Right [0xFFFD, 120, 0xFFFD]
    it "the same text unescaped, in UTF-8 bytes, character for character" $
      unescaped "\"a\xc3\xa9\\u00e9\"" `shouldBe` Right [97, 0xE9, 0xE9]

  describe "customString reads a string's contents as a text of their own (geng-lang geng-doc.md §DC16)" $ do
    it "decodes a type at the start of a line" $
      typeAt 20 `shouldBe` "\"String.Parser.Parser Basics.Int\""

    -- The parser's columns are 16 bits. A dependency's documentation is
    -- cached as one line of JSON, often longer than 65,535 characters, and a
    -- type string with a token at column 65,536 had it at column 0 once the
    -- column wrapped, where no token of a type may start, so the type did
    -- not parse; that hid all of `core`'s documentation from `geng doc`.
    -- Every start from 65,480 to 65,540 puts one of the type's tokens there.
    it "decodes the same type wherever it sits, across column 65,536 too" $
      filter (/= typeAt 20) (map typeAt [65480 .. 65540])
        `shouldBe` []
