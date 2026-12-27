{-# OPTIONS_GHC -Wall #-}

-- | The interfaces each module is given, written for the canonicalizer in
-- Geng (geng-lang @m4-self-host.md@ §SH39, §SH40, P4 step 2).
--
-- Under @GENG_DUMP_INTERFACE=<dir>@, a module about to be compiled writes
-- @<dir>/<package>/<Module>.imports.pb@, the names it may import and the
-- package each comes from, and each of those interfaces as
-- @<dir>/<home>/<Module>.iface.pb@, both in @schema/geng/interface/v1.proto@
-- (Dnene199). An interface is written by every module that imports it, the
-- same bytes each time, through a file of its own renamed into place, since
-- modules compile at once. Beside the list is @<Module>.source.geng@, the
-- bytes the module was parsed from, so that a directory of dumps is all a
-- driver needs. This module goes when the front in Geng writes
-- interfaces itself (P4 step 4), which this dump is then the oracle of.
-- Since step 4 each module also writes its own interface, the same bytes
-- an importer would, so that one nothing imports (an application's @Main@)
-- is held too (§SH47, Dnene209).
module Gren.InterfaceDump
  ( directory,
    writeCoreIfDumping,
    writeImports,
    writeOwnIfDumping,
    writeSource,
    writeSourceIfDumping,
  )
where

import AST.Canonical qualified as Can
import AST.Utils.Binop qualified as Binop
import Control.Concurrent (myThreadId)
import Control.Monad (forM_)
import Data.Bits (shiftR, (.&.), (.|.))
import Data.ByteString qualified as BS
import Data.ByteString.Builder qualified as B
import Data.ByteString.Lazy qualified as BL
import Data.Index qualified as Index
import Data.Map qualified as Map
import Data.Name qualified as Name
import Data.Set qualified as Set
import Data.Word (Word32, Word64)
import Environment qualified
import Gren.Interface qualified as I
import Gren.ModuleName qualified as ModuleName
import Gren.Package qualified as Pkg
import Reporting.Annotation qualified as A
import System.Directory qualified as Dir
import System.FilePath ((<.>), (</>))
import System.IO.Unsafe (unsafePerformIO)
import Type.Effect qualified as Effect

-- WHERE

-- | @GENG_DUMP_INTERFACE@, read once.
directory :: Maybe FilePath
directory =
  unsafePerformIO (Environment.lookup "GENG_DUMP_INTERFACE")
{-# NOINLINE directory #-}

-- | What one module is given: the list, then each interface.
writeImports :: FilePath -> ModuleName.Canonical -> Map.Map ModuleName.Raw I.Interface -> IO ()
writeImports dir home ifaces =
  do
    writeAtomically (fileOf dir home "imports.pb") $
      foldMap (\(raw, iface) -> msg 1 (str 1 (Name.toChars raw) <> str 2 (Pkg.toChars (I._home iface)))) (Map.toList ifaces)
    forM_ (Map.toList ifaces) $ \(raw, iface) ->
      writeAtomically (fileOf dir (ModuleName.Canonical (I._home iface) raw) "iface.pb") (interface iface)

-- | The module's own interface, as it comes out of its compile, if
-- @GENG_DUMP_INTERFACE@ names a directory.
writeOwnIfDumping :: I.Interface -> ModuleName.Raw -> IO ()
writeOwnIfDumping iface name =
  forM_ directory $ \dir ->
    writeAtomically (fileOf dir (ModuleName.Canonical (I._home iface) name) "iface.pb") (interface iface)

-- | A dependency's module's Core, the wire bytes its package's artifacts
-- keep, as @<home>/<Module>.core.pb@, so that a dependency built in Geng is
-- held to it as the project's modules are to their @.grenc@ (§SH51). The
-- project's own modules are not written: their Core is the @.grenc@.
writeCoreIfDumping :: ModuleName.Canonical -> BS.ByteString -> IO ()
writeCoreIfDumping home bytes =
  forM_ directory $ \dir ->
    writeAtomically (fileOf dir home "core.pb") (B.byteString bytes)

-- | The bytes the module was parsed from.
writeSource :: FilePath -> ModuleName.Canonical -> BS.ByteString -> IO ()
writeSource dir home bytes =
  writeAtomically (fileOf dir home "source.geng") (B.byteString bytes)

-- | 'writeSource', if @GENG_DUMP_INTERFACE@ names a directory.
writeSourceIfDumping :: ModuleName.Canonical -> BS.ByteString -> IO ()
writeSourceIfDumping home bytes =
  forM_ directory (\dir -> writeSource dir home bytes)

fileOf :: FilePath -> ModuleName.Canonical -> String -> FilePath
fileOf dir (ModuleName.Canonical pkg modName) ext =
  dir </> Pkg.toChars pkg </> Name.toChars modName <.> ext

writeAtomically :: FilePath -> B.Builder -> IO ()
writeAtomically path builder =
  do
    let folder = reverse (dropWhile (/= '/') (reverse path))
    Dir.createDirectoryIfMissing True folder
    tid <- myThreadId
    let temp = path ++ ".tmp-" ++ filter (`elem` ['0' .. '9']) (show tid)
    BL.writeFile temp (B.toLazyByteString builder)
    Dir.renameFile temp path

-- THE INTERFACE

interface :: I.Interface -> B.Builder
interface (I.Interface home values unions aliases binops classes instances capabilities measures effects) =
  mconcat
    [ str 1 (Pkg.toChars home),
      entries 2 (\name a -> str 1 (Name.toChars name) <> msg 2 (annotation a)) values,
      entries 3 unionEntry unions,
      entries 4 aliasEntry aliases,
      entries 5 binopEntry binops,
      entries 6 classEntry classes,
      entries 7 (\k h -> msg 1 (instanceKey k) <> msg 2 (instanceHead h)) instances,
      foldMap (strAlways 8 . Name.toChars) (Set.toList capabilities),
      foldMap (strAlways 9 . Name.toChars) (Set.toList measures),
      entries 10 effectEntry effects
    ]

-- | A value's effect summary ("Type.Effect"), its positions each a message's
-- packed field.
effectEntry :: Name.Name -> Effect.Summary -> B.Builder
effectEntry name (own, writes, calls, answersWriter, takes) =
  str 1 (Name.toChars name)
    <> bool 2 own
    <> packed 3 writes
    <> packed 4 calls
    <> bool 5 answersWriter
    <> uint 6 (fromIntegral takes)

entries :: Word32 -> (k -> v -> B.Builder) -> Map.Map k v -> B.Builder
entries tag f m =
  foldMap (\(k, v) -> msg tag (f k v)) (Map.toList m)

moduleRef :: ModuleName.Canonical -> B.Builder
moduleRef (ModuleName.Canonical pkg name) =
  str 1 (Pkg.toChars pkg) <> str 2 (Name.toChars name)

annotation :: Can.Annotation -> B.Builder
annotation (Can.Forall freeVars tipe) =
  freeVarList 1 freeVars <> msg 2 (typ tipe)

freeVarList :: Word32 -> Can.FreeVars -> B.Builder
freeVarList tag =
  entries tag (\name classes -> str 1 (Name.toChars name) <> foldMap (msg 2 . classRef) classes)

classRef :: Can.Class -> B.Builder
classRef (Can.Class home name) =
  msg 1 (moduleRef home) <> str 2 (Name.toChars name)

typ :: Can.Type -> B.Builder
typ tipe =
  case tipe of
    Can.TLambda a b ->
      msg 1 (msg 1 (typ a) <> msg 2 (typ b))
    Can.TVar name ->
      strAlways 2 (Name.toChars name)
    Can.TType home name args ->
      msg 3 (msg 1 (moduleRef home) <> str 2 (Name.toChars name) <> foldMap (msg 3 . typ) args)
    Can.TRecord fields ext ->
      msg 4 $
        entries 1 (\name (Can.FieldType order t) -> str 1 (Name.toChars name) <> uint 2 (fromIntegral order) <> msg 3 (typ t)) fields
          <> maybe mempty (str 2 . Name.toChars) ext
    Can.TAlias home name args aliasType ->
      let (filled, nominal, body) =
            case aliasType of
              Can.Holey n t -> (False, n, t)
              Can.Filled n t -> (True, n, t)
       in msg 5 $
            msg 1 (moduleRef home)
              <> str 2 (Name.toChars name)
              <> foldMap (\(n, t) -> msg 3 (str 1 (Name.toChars n) <> msg 2 (typ t))) args
              <> bool 4 filled
              <> bool 5 nominal
              <> msg 6 (typ body)

unionEntry :: Name.Name -> I.Union -> B.Builder
unionEntry name iUnion =
  let (privacy, u) =
        case iUnion of
          I.OpenUnion x -> (0, x)
          I.ClosedUnion x -> (1, x)
          I.PrivateUnion x -> (2, x)
   in str 1 (Name.toChars name) <> uint 2 privacy <> msg 3 (union u)

union :: Can.Union -> B.Builder
union (Can.Union vars alts numAlts opts) =
  foldMap (strAlways 1 . Name.toChars) vars
    <> foldMap (msg 2 . ctor) alts
    <> uint 3 (fromIntegral numAlts)
    <> uint 4 (ctorOpts opts)

ctorOpts :: Can.CtorOpts -> Word64
ctorOpts opts =
  case opts of
    Can.Normal -> 0
    Can.Enum -> 1
    Can.Unbox -> 2

ctor :: Can.Ctor -> B.Builder
ctor (Can.Ctor name index arity args) =
  str 1 (Name.toChars name)
    <> uint 2 (fromIntegral (Index.toMachine index))
    <> uint 3 (fromIntegral arity)
    <> foldMap (msg 4 . typ) args

aliasEntry :: Name.Name -> I.Alias -> B.Builder
aliasEntry name iAlias =
  let (private, a) =
        case iAlias of
          I.PublicAlias x -> (False, x)
          I.PrivateAlias x -> (True, x)
   in str 1 (Name.toChars name) <> bool 2 private <> msg 3 (alias a)

alias :: Can.Alias -> B.Builder
alias (Can.Alias vars body refinement elements) =
  foldMap (strAlways 1 . Name.toChars) vars
    <> msg 2 (typ body)
    <> maybe mempty (msg 3 . aliasRefinement) refinement
    <> foldMap (msg 4 . fieldElement) elements

aliasRefinement :: Can.AliasRefinement -> B.Builder
aliasRefinement (Can.AliasRefinement name predicate source) =
  str 1 (Name.toChars name) <> msg 2 (predicateOf predicate) <> str 3 source

fieldElement :: Can.FieldElement -> B.Builder
fieldElement (Can.FieldElement field record name tipe predicate source) =
  str 1 (Name.toChars field)
    <> str 2 (Name.toChars record)
    <> str 3 (Name.toChars name)
    <> msg 4 (typ tipe)
    <> msg 5 (predicateOf predicate)
    <> str 6 source

region :: A.Region -> B.Builder
region (A.Region (A.Position r1 c1) (A.Position r2 c2)) =
  uint 1 (fromIntegral r1) <> uint 2 (fromIntegral c1) <> uint 3 (fromIntegral r2) <> uint 4 (fromIntegral c2)

-- | The nodes 'Can.putPredicate' writes, and no others.
predicateOf :: Can.Expr -> B.Builder
predicateOf (Can.Expr _ r expr) =
  msg 1 (region r)
    <> case expr of
      Can.Int i ->
        strAlways 2 (show i)
      Can.Negate a ->
        msg 3 (predicateOf a)
      Can.VarLocal name ->
        strAlways 4 (Name.toChars name)
      Can.VarForeign home name a ->
        msg 5 (msg 1 (moduleRef home) <> str 2 (Name.toChars name) <> msg 3 (annotation a))
      Can.VarCtor opts home name index a ->
        msg 6 (uint 1 (ctorOpts opts) <> msg 2 (moduleRef home) <> str 3 (Name.toChars name) <> uint 4 (fromIntegral (Index.toMachine index)) <> msg 5 (annotation a))
      Can.Call f args ->
        msg 7 (msg 1 (predicateOf f) <> foldMap (msg 2 . predicateOf) args)
      Can.Binop op target a l r' ->
        msg 8 (str 1 (Name.toChars op) <> msg 2 (opTarget target) <> msg 3 (annotation a) <> msg 4 (predicateOf l) <> msg 5 (predicateOf r'))
      Can.Access a (A.At fr field) ->
        msg 9 (msg 1 (predicateOf a) <> msg 2 (region fr) <> str 3 (Name.toChars field))
      Can.VarMethod cls param name a ->
        msg 10 (msg 1 (classRef cls) <> str 2 (Name.toChars param) <> str 3 (Name.toChars name) <> msg 4 (annotation a))
      _ ->
        error "GENG_DUMP_INTERFACE: a refined alias's predicate holds a node D808 does not allow"

opTarget :: Can.OpTarget -> B.Builder
opTarget target =
  case target of
    Can.OpValue home name ->
      msg 1 (msg 1 (moduleRef home) <> str 2 (Name.toChars name))
    Can.OpMethod cls param name ->
      msg 2 (msg 1 (classRef cls) <> str 2 (Name.toChars param) <> str 3 (Name.toChars name))

binopEntry :: Name.Name -> I.Binop -> B.Builder
binopEntry name (I.Binop target method a associativity (Binop.Precedence precedence)) =
  str 1 (Name.toChars name)
    <> str 2 (Name.toChars target)
    <> maybe mempty (\(c, p) -> str 3 (Name.toChars c) <> str 4 (Name.toChars p)) method
    <> msg 5 (annotation a)
    <> uint 6
      ( case associativity of
          Binop.Left -> 0
          Binop.Non -> 1
          Binop.Right -> 2
      )
    <> int32 7 precedence

classEntry :: Name.Name -> I.Class -> B.Builder
classEntry name iClass =
  let (private, Can.ClassDecl param methods) =
        case iClass of
          I.PublicClass x -> (False, x)
          I.PrivateClass x -> (True, x)
   in str 1 (Name.toChars name)
        <> bool 2 private
        <> msg 3 (str 1 (Name.toChars param) <> entries 2 (\m a -> str 1 (Name.toChars m) <> msg 2 (annotation a)) methods)

instanceKey :: Can.InstanceKey -> B.Builder
instanceKey (Can.InstanceKey cls con conName) =
  msg 1 (classRef cls) <> msg 2 (moduleRef con) <> str 3 (Name.toChars conName)

instanceHead :: Can.InstanceHead -> B.Builder
instanceHead (Can.InstanceHead home cls con conName args witness context methods) =
  msg 1 (moduleRef home)
    <> msg 2 (classRef cls)
    <> msg 3 (moduleRef con)
    <> str 4 (Name.toChars conName)
    <> foldMap (msg 5 . typ) args
    <> str 6 (Name.toChars witness)
    <> freeVarList 7 context
    <> entries 8 (\m t -> str 1 (Name.toChars m) <> msg 2 (typ t)) methods

-- PROTOBUF

varint :: Word64 -> B.Builder
varint n
  | n < 0x80 = B.word8 (fromIntegral n)
  | otherwise = B.word8 (fromIntegral (n .&. 0x7f) .|. 0x80) <> varint (n `shiftR` 7)

key :: Word32 -> Word64 -> B.Builder
key tag wire =
  varint ((fromIntegral tag * 8) .|. wire)

uint :: Word32 -> Word64 -> B.Builder
uint tag n =
  if n == 0 then mempty else key tag 0 <> varint n

-- | A repeated @uint32@, packed, nothing when there is none.
packed :: Word32 -> [Int] -> B.Builder
packed tag ns =
  if null ns then mempty else msg tag (foldMap (varint . fromIntegral) ns)

-- | An @int32@: a negative is ten bytes of two's complement, which
-- 'fromIntegral' to 'Word64' gives.
int32 :: Word32 -> Int -> B.Builder
int32 tag n =
  if n == 0 then mempty else key tag 0 <> varint (fromIntegral n)

bool :: Word32 -> Bool -> B.Builder
bool tag b =
  if b then key tag 0 <> varint 1 else mempty

-- | A message field, written even when empty.
msg :: Word32 -> B.Builder -> B.Builder
msg tag inner =
  let bytes = B.toLazyByteString inner
   in key tag 2 <> varint (fromIntegral (BL.length bytes)) <> B.lazyByteString bytes

-- | A singular string, not written when empty.
str :: Word32 -> String -> B.Builder
str tag s =
  if null s then mempty else strAlways tag s

-- | A string in a repeated field or a oneof, written even when empty.
strAlways :: Word32 -> String -> B.Builder
strAlways tag s =
  let bytes = B.toLazyByteString (B.stringUtf8 s)
   in key tag 2 <> varint (fromIntegral (BL.length bytes)) <> B.lazyByteString bytes
