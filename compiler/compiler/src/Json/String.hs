{-# LANGUAGE BangPatterns #-}
{-# LANGUAGE EmptyDataDecls #-}
{-# OPTIONS_GHC -Wall -fno-warn-name-shadowing #-}

module Json.String
  ( String,
    isEmpty,
    --
    fromPtr,
    fromName,
    fromChars,
    fromSnippet,
    fromSnippetUnescaped,
    fromComment,
    --
    toChars,
    toBuilder,
  )
where

import Data.Bits (shiftR, (.&.))
import Data.ByteString.Builder qualified as B
import Data.Coerce qualified as Coerce
import Data.Name qualified as Name
import Data.Utf8 (MBA, copyFromPtr, freeze, newByteArray, writeWord8)
import Data.Utf8 qualified as Utf8
import Data.Word (Word8)
import Foreign.ForeignPtr (withForeignPtr)
import Foreign.Ptr (Ptr, minusPtr, plusPtr)
import GHC.Exts (RealWorld)
import GHC.IO (stToIO, unsafeDupablePerformIO, unsafePerformIO)
import GHC.ST (ST)
import Parse.Primitives qualified as P
import Prelude hiding (String)

-- JSON STRINGS

-- INVARIANT: any Json.String is appropriately escaped already
-- PERF: is this the right representation for Json.String? Maybe ByteString instead?
--
type String =
  Utf8.Utf8 JSON_STRING

data JSON_STRING

isEmpty :: String -> Bool
isEmpty =
  Utf8.isEmpty

-- FROM

fromPtr :: Ptr Word8 -> Ptr Word8 -> String
fromPtr =
  Utf8.fromPtr

fromChars :: [Char] -> String
fromChars =
  Utf8.fromChars

fromSnippet :: P.Snippet -> String
fromSnippet =
  Utf8.fromSnippet

fromName :: Name.Name -> String
fromName =
  Coerce.coerce

-- TO

toChars :: String -> [Char]
toChars =
  Utf8.toChars

toBuilder :: String -> B.Builder
toBuilder =
  Utf8.toBuilder

-- FROM SNIPPET UNESCAPED

fromSnippetUnescaped :: P.Snippet -> String
fromSnippetUnescaped (P.Snippet fptr off len _ _) =
  unsafePerformIO $
    withForeignPtr fptr $ \ptr ->
      let !pos = plusPtr ptr off
          !end = plusPtr pos len
          !str = fromChunks (fromSnippetUnescapedHelp pos end pos [])
       in return str

fromSnippetUnescapedHelp :: Ptr Word8 -> Ptr Word8 -> Ptr Word8 -> [Chunk] -> [Chunk]
fromSnippetUnescapedHelp pos end start revChunks =
  if pos >= end
    then reverse (addSlice start end revChunks)
    else
      let !word = P.unsafeIndex pos
          !nextPos = plusPtr pos 1
       in case word of
            0x5C {-\-}
              | nextPos < end ->
                  let !nextWord = P.unsafeIndex nextPos
                   in case nextWord of
                        0x74 {-t-} -> addLiteral 0x09 pos end start revChunks
                        0x72 {-r-} -> addLiteral 0x0D pos end start revChunks
                        0x6E {-n-} -> addLiteral 0x0A pos end start revChunks
                        0x22 {-"-} -> addLiteral 0x22 pos end start revChunks
                        0x5C {-\-} -> addLiteral 0x5C pos end start revChunks
                        0x2F {-/-} -> addLiteral 0x2F pos end start revChunks
                        0x62 {-b-} -> addLiteral 0x08 pos end start revChunks
                        0x66 {-f-} -> addLiteral 0x0C pos end start revChunks
                        0x75 {-u-}
                          | Just (code, width) <- codePointEscape pos end ->
                              let !pos1 = plusPtr pos width
                               in fromSnippetUnescapedHelp pos1 end pos1 (reverse (map Literal (utf8 code)) ++ addSlice start pos revChunks)
                        _ ->
                          let !width = P.getCharWidth word
                              !newPos = plusPtr pos width
                           in fromSnippetUnescapedHelp newPos end start revChunks
            _ ->
              let !width = P.getCharWidth word
                  !newPos = plusPtr pos width
               in fromSnippetUnescapedHelp newPos end start revChunks

-- | A @\\uXXXX@ escape at the pointer, as the code point it stands for and the
-- bytes it takes: a high surrogate followed by the escape of a low one is the
-- pair's code point, twelve bytes; any other surrogate alone is U+FFFD, as a
-- UTF-8 decoder reads a byte that is not UTF-8. JSON may escape any
-- character, and @JSON.stringify@ escapes the controls and a lone surrogate,
-- so a source sent with one reaches the parser as the character, not as the
-- escape's six characters (geng-lang @docs/upstream/compiler-json-escapes-in-sources.md@,
-- @releasing.md@ §RL22.26, Dgmk100).
codePointEscape :: Ptr Word8 -> Ptr Word8 -> Maybe (Int, Int)
codePointEscape pos end =
  do
    high <- hex4 pos end
    if high >= 0xD800 && high <= 0xDBFF
      then case lowAfter of
        Just low -> Just (0x10000 + (high - 0xD800) * 0x400 + (low - 0xDC00), 12)
        Nothing -> Just (0xFFFD, 6)
      else
        if high >= 0xDC00 && high <= 0xDFFF
          then Just (0xFFFD, 6)
          else Just (high, 6)
  where
    lowAfter =
      do
        let next = plusPtr pos 6 :: Ptr Word8
        if minusPtr end next >= 6 && P.unsafeIndex next == 0x5C && P.unsafeIndex (plusPtr next 1) == 0x75
          then do
            low <- hex4 next end
            if low >= 0xDC00 && low <= 0xDFFF then Just low else Nothing
          else Nothing

-- | The four hex digits after @\\u@ at the pointer.
hex4 :: Ptr Word8 -> Ptr Word8 -> Maybe Int
hex4 pos end =
  if minusPtr end pos < 6
    then Nothing
    else foldl step (Just 0) [2 .. 5]
  where
    step acc i =
      do
        n <- acc
        d <- digit (P.unsafeIndex (plusPtr pos i))
        Just (n * 16 + d)
    digit w
      | w >= 0x30 && w <= 0x39 = Just (fromIntegral w - 0x30)
      | w >= 0x41 && w <= 0x46 = Just (fromIntegral w - 0x37)
      | w >= 0x61 && w <= 0x66 = Just (fromIntegral w - 0x57)
      | otherwise = Nothing

-- | A code point's UTF-8 bytes.
utf8 :: Int -> [Word8]
utf8 code
  | code < 0x80 = [fromIntegral code]
  | code < 0x800 = [0xC0 + hi 6, cont 0]
  | code < 0x10000 = [0xE0 + hi 12, cont 6, cont 0]
  | otherwise = [0xF0 + hi 18, cont 12, cont 6, cont 0]
  where
    hi shift = fromIntegral (code `div` (2 ^ (shift :: Int)))
    cont shift = 0x80 + fromIntegral ((code `div` (2 ^ (shift :: Int))) `mod` 64)

addLiteral :: Word8 -> Ptr Word8 -> Ptr Word8 -> Ptr Word8 -> [Chunk] -> [Chunk]
addLiteral literal pos end start revChunks =
  let !pos1 = plusPtr pos 2
   in fromSnippetUnescapedHelp pos1 end pos1 (Literal literal : addSlice start pos revChunks)

-- FROM COMMENT

fromComment :: P.Snippet -> String
fromComment (P.Snippet fptr off len _ _) =
  unsafePerformIO $
    withForeignPtr fptr $ \ptr ->
      let !pos = plusPtr ptr off
          !end = plusPtr pos len
          !str = fromChunks (chompChunks pos end pos [])
       in return str

chompChunks :: Ptr Word8 -> Ptr Word8 -> Ptr Word8 -> [Chunk] -> [Chunk]
chompChunks pos end start revChunks =
  if pos >= end
    then reverse (addSlice start end revChunks)
    else
      let !word = P.unsafeIndex pos
       in case word of
            0x0A {-\n-} -> chompEscape 0x6E {-n-} pos end start revChunks
            0x22 {-"-} -> chompEscape 0x22 {-"-} pos end start revChunks
            0x5C {-\-} -> chompEscape 0x5C {-\-} pos end start revChunks
            0x0D {-\r-} ->
              let !newPos = plusPtr pos 1
               in chompChunks newPos end newPos (addSlice start pos revChunks)
            _
              -- JSON has no other control character as it is: @\\u0001@
              -- (geng-lang @m4-self-host.md@ §SH69, Dnene221).
              | word < 0x20 ->
                  let !newPos = plusPtr pos 1
                      !escaped = [Literal (hex (word .&. 0xF)), Literal (hex (shiftR word 4)), Literal 0x30 {-0-}, Literal 0x30 {-0-}, Escape 0x75 {-u-}]
                   in chompChunks newPos end newPos (escaped ++ addSlice start pos revChunks)
            _ ->
              let !width = P.getCharWidth word
                  !newPos = plusPtr pos width
               in chompChunks newPos end start revChunks

hex :: Word8 -> Word8
hex n =
  if n < 10 then 0x30 {-0-} + n else 0x57 {-a - 10-} + n

chompEscape :: Word8 -> Ptr Word8 -> Ptr Word8 -> Ptr Word8 -> [Chunk] -> [Chunk]
chompEscape escape pos end start revChunks =
  let !pos1 = plusPtr pos 1
   in chompChunks pos1 end pos1 (Escape escape : addSlice start pos revChunks)

addSlice :: Ptr Word8 -> Ptr Word8 -> [Chunk] -> [Chunk]
addSlice start end revChunks =
  if start == end
    then revChunks
    else Slice start (minusPtr end start) : revChunks

-- FROM CHUNKS

data Chunk
  = Slice (Ptr Word8) Int
  | Literal Word8
  | Escape Word8

fromChunks :: [Chunk] -> String
fromChunks chunks =
  unsafeDupablePerformIO
    ( stToIO
        ( do
            let !len = sum (map chunkToWidth chunks)
            mba <- newByteArray len
            writeChunks mba 0 chunks
            freeze mba
        )
    )

chunkToWidth :: Chunk -> Int
chunkToWidth chunk =
  case chunk of
    Slice _ len -> len
    Literal _ -> 1
    Escape _ -> 2

writeChunks :: MBA RealWorld -> Int -> [Chunk] -> ST RealWorld ()
writeChunks mba offset chunks =
  case chunks of
    [] ->
      return ()
    chunk : chunks ->
      case chunk of
        Slice ptr len ->
          do
            copyFromPtr ptr mba offset len
            let !newOffset = offset + len
            writeChunks mba newOffset chunks
        Literal word ->
          do
            writeWord8 mba offset word
            let !newOffset = offset + 1
            writeChunks mba newOffset chunks
        Escape word ->
          do
            writeWord8 mba offset 0x5C {- \ -}
            writeWord8 mba (offset + 1) word
            let !newOffset = offset + 2
            writeChunks mba newOffset chunks
