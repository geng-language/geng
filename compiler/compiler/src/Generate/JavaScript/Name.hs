{-# LANGUAGE OverloadedStrings #-}
{-# OPTIONS_GHC -Wall #-}

module Generate.JavaScript.Name
  ( Name,
    toBuilder,
    isQuotedKey,
    fromField,
    fromIndex,
    fromInt,
    fromLocal,
    fromLocalHumanReadable,
    fromGlobal,
    fromGlobalDirectFn,
    fromGlobalHumanReadable,
    fromCycle,
    fromKernel,
    makeF,
    makeA,
    makeLabel,
    makeTemp,
    dollar,
  )
where

import Data.ByteString.Builder qualified as B
import Data.Char qualified as Char
import Data.Index qualified as Index
import Data.Map qualified as Map
import Data.Name qualified as Name
import Data.Set qualified as Set
import Data.Utf8 qualified as Utf8
import Data.Word (Word8)
import Gren.ModuleName qualified as ModuleName
import Gren.Package qualified as Pkg
import Numeric (showHex)

-- NAME

-- | A name as the JavaScript has it, and whether it can only be a quoted
-- property key (Dgmk109): a record field whose name is not ASCII. Its builder is
-- then the field's own text, unquoted, which an object literal writes as
-- @"x꟝": v@ and an access as @r["x꟝"]@.
data Name = Name {toBuilder :: !B.Builder, isQuotedKey :: !Bool}

-- | An identifier: every name but a non-ASCII field.
ident :: B.Builder -> Name
ident builder =
  Name builder False

-- CONSTRUCTORS

fromIndex :: Index.ZeroBased -> Name
fromIndex index =
  fromInt (Index.toMachine index)

fromInt :: Int -> Name
fromInt n =
  ident (Name.toBuilder (intToAscii n))

fromLocal :: Name.Name -> Name
fromLocal name =
  if Set.member name reservedNames
    then ident ("_" <> Name.toBuilder name)
    else ident (nameBuilder name)

-- | A record field in the development mode: an identifier when it is ASCII, as
-- 'fromLocal' makes it, and the field's own text as a quoted key when it is not
-- (Dgmk109), so that the object's key is the field's name for @Debug.toString@
-- and for an extern's JavaScript, whatever Unicode the engine knows.
fromField :: Name.Name -> Name
fromField name =
  if Utf8.isAscii name
    then fromLocal name
    else Name (Name.toBuilder name) True

fromLocalHumanReadable :: Name.Name -> Name
fromLocalHumanReadable name =
  ident (Name.toBuilder name)

fromGlobal :: ModuleName.Canonical -> Name.Name -> Name
fromGlobal home name =
  ident $ homeToBuilder home <> usd <> nameBuilder name

fromGlobalDirectFn :: ModuleName.Canonical -> Name.Name -> Name
fromGlobalDirectFn home name =
  ident $ homeToBuilder home <> usd <> nameBuilder name <> usd

fromGlobalHumanReadable :: ModuleName.Canonical -> Name.Name -> Name
fromGlobalHumanReadable (ModuleName.Canonical _ moduleName) name =
  ident $
    Utf8.toBuilder moduleName
      <> "."
      <> Name.toBuilder name

fromCycle :: ModuleName.Canonical -> Name.Name -> Name
fromCycle home name =
  ident $ homeToBuilder home <> "$cyclic$" <> nameBuilder name

fromKernel :: Name.Name -> Name.Name -> Name
fromKernel home name =
  ident ("_" <> Name.toBuilder home <> "_" <> Name.toBuilder name)

-- | @$core$$Basics@, and @$github_dcom$geng_hlanguage$node$$FileSystem@.
--
-- The package's path elements are escaped and joined by @$@ (D296), and __the
-- package ends at @$$@__, which is the one thing D296 did not write. Without it
-- the name is not injective after all: a package path element may begin with a
-- capital as a module does, so @example.com/x/Y@'s @Basics@ and @example.com/x@'s
-- @Y.Basics@ would both be @$example_dcom$x$Y$Basics@. An escaped element is never
-- empty, so @$$@ cannot occur inside the package, and a module part never begins
-- with one.
homeToBuilder :: ModuleName.Canonical -> B.Builder
homeToBuilder (ModuleName.Canonical package home) =
  foldMap (\segment -> usd <> B.stringUtf8 segment) (Pkg.escapedSegments package)
    <> usd
    <> usd
    <> Utf8.toEscapedBuilder 0x2E {- . -} 0x24 home

-- | A Geng name as a JavaScript identifier (Dgmk109). An ASCII name is itself.
-- A name with a letter past ASCII has each such codepoint written @$u@, its
-- hexadecimal in capitals, and @$@: @x꟝@ is @x$uA7DD$@. Geng's letters are those
-- of the Unicode `core` pins, and an engine knows those of its own ICU, which is
-- older (node 22 is at Unicode 17.0, node 18 at 15.1, a browser at what it
-- shipped with), and a letter it does not know is a syntax error in the whole
-- program. A Geng name has no @$@, so the escape cannot meet another name.
nameBuilder :: Name.Name -> B.Builder
nameBuilder name =
  if Utf8.isAscii name
    then Name.toBuilder name
    else foldMap escapeChar (Utf8.toChars name)

escapeChar :: Char -> B.Builder
escapeChar c =
  if c < '\x80'
    then B.char7 c
    else usd <> "u" <> B.string7 (map Char.toUpper (showHex (fromEnum c) "")) <> usd

-- TEMPORARY NAMES

makeF :: Int -> Name
makeF n =
  ident ("F" <> B.intDec n)

makeA :: Int -> Name
makeA n =
  ident ("A" <> B.intDec n)

makeLabel :: Name.Name -> Int -> Name
makeLabel name index =
  ident (nameBuilder name <> usd <> B.intDec index)

makeTemp :: Name.Name -> Name
makeTemp name =
  ident ("$temp$" <> nameBuilder name)

dollar :: Name
dollar =
  ident usd

usd :: B.Builder
usd =
  Name.toBuilder Name.dollar

-- RESERVED NAMES

reservedNames :: Set.Set Name.Name
reservedNames =
  Set.union jsReservedWords grenReservedWords

jsReservedWords :: Set.Set Name.Name
jsReservedWords =
  Set.fromList
    [ "do",
      "if",
      "in",
      "NaN",
      "int",
      "for",
      "new",
      "try",
      "var",
      "let",
      "null",
      "true",
      "eval",
      "byte",
      "char",
      "goto",
      "long",
      "case",
      "else",
      "this",
      "void",
      "with",
      "enum",
      "false",
      "final",
      "float",
      "short",
      "break",
      "catch",
      "throw",
      "while",
      "class",
      "const",
      "super",
      "yield",
      "double",
      "native",
      "throws",
      "delete",
      "return",
      "switch",
      "typeof",
      "export",
      "import",
      "public",
      "static",
      "boolean",
      "default",
      "finally",
      "extends",
      "package",
      "private",
      "Infinity",
      "abstract",
      "volatile",
      "function",
      "continue",
      "debugger",
      "function",
      "undefined",
      "arguments",
      "transient",
      "interface",
      "protected",
      "instanceof",
      "implements",
      "synchronized"
    ]

grenReservedWords :: Set.Set Name.Name
grenReservedWords =
  Set.fromList
    [ "F2",
      "F3",
      "F4",
      "F5",
      "F6",
      "F7",
      "F8",
      "F9",
      "A2",
      "A3",
      "A4",
      "A5",
      "A6",
      "A7",
      "A8",
      "A9"
    ]

-- INT TO ASCII

intToAscii :: Int -> Name.Name
intToAscii n =
  if n < 53 -- skip $ as a standalone name
    then Name.fromWords [toByte n]
    else intToAsciiHelp 2 (numStartBytes * numInnerBytes) allBadFields (n - 53)

intToAsciiHelp :: Int -> Int -> [BadFields] -> Int -> Name.Name
intToAsciiHelp width blockSize badFields n =
  case badFields of
    [] ->
      if n < blockSize
        then unsafeIntToAscii width [] n
        else intToAsciiHelp (width + 1) (blockSize * numInnerBytes) [] (n - blockSize)
    BadFields renamings : biggerBadFields ->
      let availableSize = blockSize - Map.size renamings
       in if n < availableSize
            then
              let name = unsafeIntToAscii width [] n
               in Map.findWithDefault name name renamings
            else intToAsciiHelp (width + 1) (blockSize * numInnerBytes) biggerBadFields (n - availableSize)

-- UNSAFE INT TO ASCII

unsafeIntToAscii :: Int -> [Word8] -> Int -> Name.Name
unsafeIntToAscii width bytes n =
  if width <= 1
    then Name.fromWords (toByte n : bytes)
    else
      let (quotient, remainder) =
            quotRem n numInnerBytes
       in unsafeIntToAscii (width - 1) (toByte remainder : bytes) quotient

-- ASCII BYTES

numStartBytes :: Int
numStartBytes =
  54

numInnerBytes :: Int
numInnerBytes =
  64

toByte :: Int -> Word8
toByte n
  | n < 26 = fromIntegral (97 + n {- lower -})
  | n < 52 = fromIntegral (65 + n - 26 {- upper -})
  | n == 52 = 95 {- _ -}
  | n == 53 = 36
  | n < 64 = fromIntegral (48 + n - 54 {- digit -})
  | True = error $ "cannot convert int " ++ show n ++ " to ASCII"

-- BAD FIELDS

newtype BadFields = BadFields {_renamings :: Renamings}

type Renamings =
  Map.Map Name.Name Name.Name

allBadFields :: [BadFields]
allBadFields =
  let add keyword dict =
        Map.alter (Just . addRenaming keyword) (Utf8.size keyword) dict
   in Map.elems $ Set.foldr add Map.empty jsReservedWords

addRenaming :: Name.Name -> Maybe BadFields -> BadFields
addRenaming keyword maybeBadFields =
  let width = Utf8.size keyword
      maxName = numStartBytes * numInnerBytes ^ (width - 1) - 1
   in case maybeBadFields of
        Nothing ->
          BadFields $ Map.singleton keyword (unsafeIntToAscii width [] maxName)
        Just (BadFields renamings) ->
          BadFields $ Map.insert keyword (unsafeIntToAscii width [] (maxName - Map.size renamings)) renamings

-- INSTANCES

instance Ord Name where
  compare (Name builder1 _) (Name builder2 _) =
    compare (B.toLazyByteString builder1) (B.toLazyByteString builder2)

instance Eq Name where
  (==) (Name builder1 _) (Name builder2 _) =
    (==) (B.toLazyByteString builder1) (B.toLazyByteString builder2)
