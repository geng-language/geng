{-# LANGUAGE OverloadedStrings #-}
{-# OPTIONS_GHC -Wall #-}

-- | The solver's input and output, written for the compiler in Geng's solver
-- (geng-lang @m4-self-host.md@ §SH12, P1, Dgmk101).
--
-- The solver is ported before the constraint generator, so under
-- @GENG_DUMP_SOLVE=<dir>@ each module's constraint is written, before the
-- solve, as @schema/geng/solve/v1.proto@'s @Dump@, and what the solve made of
-- it after, as text: @<dir>/<author>/<project>/<Module>.solve.pb@ and
-- @.solved.txt@. The Geng solver reads the first and writes the second, and
-- the two texts have to agree byte for byte. The text is the result's every
-- field, each written out in full ('renderResult'), so that a difference is
-- one a person can read. Beside them, @.solve.ns@ is how long the Haskell took
-- ('solveTimed'). This module goes when P4 ports "Type.Constrain".
module Type.SolveDump
  ( directory,
    timesOnly,
    writeConstraint,
    solveTimed,
    spine,
    canonicalDirectory,
    writeCanonical,
    writeCanonicalErrors,
    writeElaboration,
    writePlatform,
    writeCore,
    writeRefusal,
  )
where

import AST.Canonical qualified as Can
import Control.Exception (evaluate)
import Control.Monad (forM, when)
import Control.Monad.State.Strict (StateT, execStateT, get, lift, modify', put)
import Core.AST qualified as Core
import Data.Bits (shiftR, (.&.), (.|.))
import Data.ByteString qualified as BS
import Data.ByteString.Builder qualified as B
import Data.ByteString.Lazy qualified as BL
import Data.IntMap.Strict qualified as IntMap
import Data.List qualified as List
import Data.Map.Strict qualified as Map
import Data.Maybe qualified as Maybe
import Data.Name qualified as Name
import Data.NonEmptyList qualified as NE
import Data.Set qualified as Set
import Data.StableName (StableName, hashStableName, makeStableName)
import Data.Word (Word32, Word64)
import Environment qualified
import GHC.Clock (getMonotonicTimeNSec)
import Gren.ModuleName qualified as ModuleName
import Gren.Package qualified as Pkg
import Data.Index qualified as Index
import Reporting.Annotation qualified as A
import Reporting.Error.Type qualified as E
import System.Directory qualified as Dir
import System.FilePath ((</>), (<.>))
import System.IO.Unsafe (unsafePerformIO)
import Type.Class qualified as Class
import Type.Error qualified as T
import Type.Solve qualified as Solve
import Type.Type
import Type.UnionFind qualified as UF

-- WHERE

-- | @GENG_DUMP_SOLVE@, read once.
directory :: Maybe FilePath
directory =
  unsafePerformIO (Environment.lookup "GENG_DUMP_SOLVE")
{-# NOINLINE directory #-}

-- | @GENG_DUMP_SOLVE_BRIEF@ set, read once: the text names a filled alias
-- without its body, and a Core record an alias names by the alias alone. A
-- module whose types are large aliases, as puritty's @Main@ is, writes each
-- expansion at each node otherwise, which is gigabytes (§SH12).
brief :: Bool
brief =
  unsafePerformIO (Maybe.isJust <$> Environment.lookup "GENG_DUMP_SOLVE_BRIEF")
{-# NOINLINE brief #-}

-- | @GENG_DUMP_SOLVE_TIMES@ set, read once: only @.solve.ns@ is written, so
-- that the time is the solve's in a build the dump does not make larger
-- (§SH12).
timesOnly :: Bool
timesOnly =
  unsafePerformIO (Maybe.isJust <$> Environment.lookup "GENG_DUMP_SOLVE_TIMES")
{-# NOINLINE timesOnly #-}

fileOf :: FilePath -> ModuleName.Canonical -> String -> IO FilePath
fileOf dir (ModuleName.Canonical pkg modName) ext =
  do
    let folder = dir </> Pkg.toChars pkg
    Dir.createDirectoryIfMissing True folder
    return (folder </> Name.toChars modName <.> ext)

-- THE CANONICAL MODULE

-- | @GENG_DUMP_CANONICAL@, read once: where each module's canonical form is
-- written, numbered, as @<dir>/<author>/<project>/<Module>.can.txt@ (geng-lang
-- @m4-self-host.md@ §SH39). It is the derived 'Show', and a port writes the
-- same text by writing 'Show''s rules; it holds canonicalize before a
-- constraint is made, and what the constraint does not carry. A name or a
-- string shows its characters as they are (Utf8's 'Show' does not escape),
-- so the file is written as UTF-8 whatever the locale says.
canonicalDirectory :: Maybe FilePath
canonicalDirectory =
  unsafePerformIO (Environment.lookup "GENG_DUMP_CANONICAL")
{-# NOINLINE canonicalDirectory #-}

writeCanonical :: FilePath -> Can.Module -> IO ()
writeCanonical dir canonical =
  do
    path <- fileOf dir (Can._name canonical) "can.txt"
    writeUtf8 path (show canonical ++ "\n")

-- | What canonicalize refused instead, beside where the module would be, as
-- @<Module>.can-errors.txt@: the errors' tree as it was accumulated, since
-- that is the order the report reads them in.
writeCanonicalErrors :: Show e => FilePath -> ModuleName.Canonical -> e -> IO ()
writeCanonicalErrors dir home errors =
  do
    path <- fileOf dir home "can-errors.txt"
    writeUtf8 path (show errors ++ "\n")

-- WHAT COMES AFTER THE SOLVE

-- | P4 step 3 (geng-lang @m4-self-host.md@ §SH44): the instances' answer,
-- the elaboration and the annotations with their contexts, as
-- @<Module>.elab.txt@: their 'show', since the front's Geng writes the same.
-- | The platform the module was compiled for, as @<Module>.platform.txt@:
-- the lowering reads it to decide whether @main@ runs (geng-lang
-- @m4-self-host.md@ §SH44).
writePlatform :: (Show p) => FilePath -> ModuleName.Canonical -> p -> IO ()
writePlatform dir home platform =
  do
    path <- fileOf dir home "platform.txt"
    writeUtf8 path (show platform ++ "\n")

writeElaboration :: (Show e, Show a) => FilePath -> ModuleName.Canonical -> e -> a -> IO ()
writeElaboration dir home elaboration annotations =
  do
    path <- fileOf dir home "elab.txt"
    writeUtf8 path (show elaboration ++ "\n" ++ show annotations ++ "\n")

-- | What refused the module after the solve, as @<Module>.refused.txt@: the
-- phase on the first line, @instances@, @capabilities@, @patterns@,
-- @literals@ or @main@, and the 'show' of its errors on the second.
writeRefusal :: Show e => FilePath -> ModuleName.Canonical -> String -> e -> IO ()
writeRefusal dir home phase errors =
  do
    path <- fileOf dir home "refused.txt"
    writeUtf8 path (phase ++ "\n" ++ show errors ++ "\n")

-- | The module's Core as the lowering made it, encoded, as
-- @<Module>.core.pb@ (geng-lang @m4-self-host.md@ §SH44); or, if it will not
-- encode, why, as @<Module>.core.txt@.
writeCore :: FilePath -> ModuleName.Canonical -> Either [String] BS.ByteString -> IO ()
writeCore dir home encoded =
  case encoded of
    Right bytes ->
      do
        path <- fileOf dir home "core.pb"
        BS.writeFile path bytes
    Left problems ->
      do
        path <- fileOf dir home "core.txt"
        writeUtf8 path (unlines problems)

writeUtf8 :: FilePath -> [Char] -> IO ()
writeUtf8 path text =
  BL.writeFile path (B.toLazyByteString (B.stringUtf8 text))

-- THE CONSTRAINT

-- | The constraint as @Dump@, before the solve has changed a variable.
writeConstraint :: FilePath -> ModuleName.Canonical -> Set.Set A.Region -> Constraint -> IO ()
writeConstraint dir home held constraint =
  do
    st <- execStateT (do m <- moduleRef home; root <- con constraint; modify' (\s -> s {_module = m, _root = root})) emptySt
    path <- fileOf dir home "solve.pb"
    BL.writeFile path $
      B.toLazyByteString $
        mconcat
          [ mconcat (map (fieldString 1) (reverse (_stringList st))),
            mconcat (map (fieldMsg 2) (reverse (_moduleList st))),
            fieldVarint 3 (fromIntegral (_module st)),
            mconcat (map (fieldMsg 4) (reverse (_varList st))),
            mconcat (map (fieldMsg 5) (reverse (_typeList st))),
            mconcat (map (fieldMsg 6) (reverse (_canList st))),
            mconcat (map (fieldMsg 7) (reverse (_conList st))),
            mconcat (map (fieldMsg 8 . region) (Set.toAscList held))
          ]

data St = St
  { _strings :: !(Map.Map String Int),
    _stringList :: [String],
    _modules :: !(Map.Map (Int, Int) Int),
    _moduleList :: [B.Builder],
    _vars :: !(IntMap.IntMap Int),
    _varList :: [B.Builder],
    _nVars :: !Int,
    _typeList :: [B.Builder],
    _nTypes :: !Int,
    _typeBytes :: !(Map.Map BS.ByteString Int),
    _typeSeen :: !(IntMap.IntMap [(StableName Type, Int)]),
    _canList :: [B.Builder],
    _nCans :: !Int,
    _canBytes :: !(Map.Map BS.ByteString Int),
    _canSeen :: !(IntMap.IntMap [(StableName Can.Type, Int)]),
    _conList :: [B.Builder],
    _nCons :: !Int,
    _module :: !Int,
    _root :: !Int
  }

emptySt :: St
emptySt =
  St Map.empty [] Map.empty [] IntMap.empty [] 0 [] 0 Map.empty IntMap.empty [] 0 Map.empty IntMap.empty [] 0 0 0

type Enc = StateT St IO

-- | A 1-based index into @strings@.
str :: String -> Enc Int
str s =
  do
    st <- get
    case Map.lookup s (_strings st) of
      Just i -> return i
      Nothing ->
        do
          let i = Map.size (_strings st) + 1
          put st {_strings = Map.insert s i (_strings st), _stringList = s : _stringList st}
          return i

name :: Name.Name -> Enc Int
name =
  str . Name.toChars

maybeName :: Maybe Name.Name -> Enc Int
maybeName =
  maybe (return 0) name

-- | A 1-based index into @modules@.
moduleRef :: ModuleName.Canonical -> Enc Int
moduleRef (ModuleName.Canonical pkg modName) =
  do
    p <- str (Pkg.toChars pkg)
    n <- name modName
    st <- get
    case Map.lookup (p, n) (_modules st) of
      Just i -> return i
      Nothing ->
        do
          let i = Map.size (_modules st) + 1
              entry = fieldVarint 1 (fromIntegral p) <> fieldVarint 2 (fromIntegral n)
          put st {_modules = Map.insert (p, n) i (_modules st), _moduleList = entry : _moduleList st}
          return i

-- | A 0-based index into @variables@. A variable is written the first time it
-- is met, with its content then, which is the generator's.
var :: Variable -> Enc Int
var v =
  do
    pid <- lift (UF.pointId v)
    st <- get
    case IntMap.lookup pid (_vars st) of
      Just i -> return i
      Nothing ->
        do
          Descriptor content rank _ _ <- lift (UF.get v)
          when (rank /= noRank) $ error "Type.SolveDump: a variable the generator ranked"
          entry <-
            case content of
              FlexVar n -> (\i -> kindField 0 <> fieldVarint 2 (fromIntegral i)) <$> maybeName n
              FlexSuper cs n -> (\i -> kindField 1 <> fieldVarint 2 (fromIntegral i) <> classesField 3 cs) <$> maybeName n
              RigidVar n -> (\i -> kindField 2 <> fieldVarint 2 (fromIntegral i)) <$> name n
              RigidSuper cs n -> (\i -> kindField 3 <> fieldVarint 2 (fromIntegral i) <> classesField 3 cs) <$> name n
              _ -> error "Type.SolveDump: a variable the generator gave a structure"
          st' <- get
          let i = _nVars st'
          put st' {_vars = IntMap.insert pid i (_vars st'), _varList = entry : _varList st', _nVars = i + 1}
          return i
  where
    kindField k = fieldVarint 1 k

classesField :: Word32 -> Class.Classes -> B.Builder
classesField tag cs =
  packed tag (map classCode (Class.toList cs))

classCode :: Class.Class -> Word64
classCode c =
  case c of
    Class.Num -> 1
    Class.Integral -> 2
    Class.Fractional -> 3
    Class.Bits -> 4

-- | A type's entry, or the index of the same entry written before: a
-- constraint mentions an alias with its whole expansion each time, and
-- puritty's `Main` written without this took more than 40 GB.
pushType :: B.Builder -> Enc Int
pushType entry =
  do
    st <- get
    let bytes = BL.toStrict (B.toLazyByteString entry)
    case Map.lookup bytes (_typeBytes st) of
      Just i -> return i
      Nothing ->
        do
          let i = _nTypes st
          put st {_typeList = B.byteString bytes : _typeList st, _nTypes = i + 1, _typeBytes = Map.insert bytes i (_typeBytes st)}
          return i

-- | A type value met before, by its 'StableName', is not walked again.
typ :: Type -> Enc Int
typ t =
  do
    sn <- lift (makeStableName $! t)
    st <- get
    case lookup sn (IntMap.findWithDefault [] (hashStableName sn) (_typeSeen st)) of
      Just i -> return i
      Nothing ->
        do
          i <- typWalk t
          modify' (\s -> s {_typeSeen = IntMap.insertWith (++) (hashStableName sn) [(sn, i)] (_typeSeen s)})
          return i

typWalk :: Type -> Enc Int
typWalk t =
  case t of
    PlaceHolder n ->
      do i <- name n; pushType (oneofVarint 1 (fromIntegral i))
    AliasN home n args real ->
      do
        h <- moduleRef home
        nm <- name n
        argNames <- mapM (name . fst) args
        argTypes <- mapM (typ . snd) args
        r <- typ real
        pushType $
          fieldMsg 2 $
            fieldVarint 1 (fromIntegral h)
              <> fieldVarint 2 (fromIntegral nm)
              <> packed 3 (map fromIntegral argNames)
              <> packed 4 (map fromIntegral argTypes)
              <> fieldVarint 5 (fromIntegral r)
    VarN v ->
      do i <- var v; pushType (oneofVarint 3 (fromIntegral i))
    AppN home n args ->
      do
        h <- moduleRef home
        nm <- name n
        as <- mapM typ args
        pushType $ fieldMsg 4 $ fieldVarint 1 (fromIntegral h) <> fieldVarint 2 (fromIntegral nm) <> packed 3 (map fromIntegral as)
    FunN a b ->
      do
        x <- typ a
        y <- typ b
        pushType $ fieldMsg 5 $ fieldVarint 1 (fromIntegral x) <> fieldVarint 2 (fromIntegral y)
    EmptyRecordN closure ->
      do c <- closureEnc closure; pushType (fieldMsg 6 c)
    RecordN fields ext ->
      do
        names <- mapM name (Map.keys fields)
        types <- mapM typ (Map.elems fields)
        e <- typ ext
        pushType $ fieldMsg 7 $ packed 1 (map fromIntegral names) <> packed 2 (map fromIntegral types) <> fieldVarint 3 (fromIntegral e)

closureEnc :: Closure -> Enc B.Builder
closureEnc closure =
  case closure of
    Born -> return (oneofVarint 1 1)
    Written -> return (oneofVarint 2 1)
    Refined home n ->
      do
        h <- moduleRef home
        nm <- name n
        return $ fieldMsg 3 $ fieldVarint 1 (fromIntegral h) <> fieldVarint 2 (fromIntegral nm)

pushCan :: B.Builder -> Enc Int
pushCan entry =
  do
    st <- get
    let bytes = BL.toStrict (B.toLazyByteString entry)
    case Map.lookup bytes (_canBytes st) of
      Just i -> return i
      Nothing ->
        do
          let i = _nCans st
          put st {_canList = B.byteString bytes : _canList st, _nCans = i + 1, _canBytes = Map.insert bytes i (_canBytes st)}
          return i

canType :: Can.Type -> Enc Int
canType t =
  do
    sn <- lift (makeStableName $! t)
    st <- get
    case lookup sn (IntMap.findWithDefault [] (hashStableName sn) (_canSeen st)) of
      Just i -> return i
      Nothing ->
        do
          i <- canWalk t
          modify' (\s -> s {_canSeen = IntMap.insertWith (++) (hashStableName sn) [(sn, i)] (_canSeen s)})
          return i

canWalk :: Can.Type -> Enc Int
canWalk t =
  case t of
    Can.TLambda a b ->
      do
        x <- canType a
        y <- canType b
        pushCan $ fieldMsg 1 $ fieldVarint 1 (fromIntegral x) <> fieldVarint 2 (fromIntegral y)
    Can.TVar n ->
      do i <- name n; pushCan (oneofVarint 2 (fromIntegral i))
    Can.TType home n args ->
      do
        h <- moduleRef home
        nm <- name n
        as <- mapM canType args
        pushCan $ fieldMsg 3 $ fieldVarint 1 (fromIntegral h) <> fieldVarint 2 (fromIntegral nm) <> packed 3 (map fromIntegral as)
    Can.TRecord fields ext ->
      do
        names <- mapM name (Map.keys fields)
        let orders = [fromIntegral o | Can.FieldType o _ <- Map.elems fields]
        types <- mapM (\(Can.FieldType _ ft) -> canType ft) (Map.elems fields)
        e <- maybeName ext
        pushCan $
          fieldMsg 4 $
            packed 1 (map fromIntegral names)
              <> packed 2 orders
              <> packed 3 (map fromIntegral types)
              <> fieldVarint 4 (fromIntegral e)
    Can.TAlias home n args aliasType ->
      do
        h <- moduleRef home
        nm <- name n
        argNames <- mapM (name . fst) args
        argTypes <- mapM (canType . snd) args
        let (filled, nominal, body) =
              case aliasType of
                Can.Holey nom b -> (False, nom, b)
                Can.Filled nom b -> (True, nom, b)
        b <- canType body
        pushCan $
          fieldMsg 5 $
            fieldVarint 1 (fromIntegral h)
              <> fieldVarint 2 (fromIntegral nm)
              <> packed 3 (map fromIntegral argNames)
              <> packed 4 (map fromIntegral argTypes)
              <> fieldBool 5 filled
              <> fieldBool 6 nominal
              <> fieldVarint 7 (fromIntegral b)

annotationEnc :: Can.Annotation -> Enc B.Builder
annotationEnc (Can.Forall freeVars t) =
  do
    vars <- forM (Map.toList freeVars) $ \(n, classes) ->
      do
        nm <- name n
        cs <- forM classes $ \(Can.Class home cn) ->
          do
            h <- moduleRef home
            c <- name cn
            return $ fieldMsg 2 $ fieldVarint 1 (fromIntegral h) <> fieldVarint 2 (fromIntegral c)
        return $ fieldMsg 1 $ fieldVarint 1 (fromIntegral nm) <> mconcat cs
    i <- canType t
    return $ mconcat vars <> fieldVarint 2 (fromIntegral i)

region :: A.Region -> B.Builder
region (A.Region (A.Position r1 c1) (A.Position r2 c2)) =
  fieldVarint 1 (fromIntegral r1) <> fieldVarint 2 (fromIntegral c1) <> fieldVarint 3 (fromIntegral r2) <> fieldVarint 4 (fromIntegral c2)

pushCon :: B.Builder -> Enc Int
pushCon entry =
  do
    st <- get
    let i = _nCons st
    put st {_conList = entry : _conList st, _nCons = i + 1}
    return i

con :: Constraint -> Enc Int
con c =
  case c of
    CTrue -> pushCon (oneofVarint 1 1)
    CSaveTheEnvironment -> pushCon (oneofVarint 2 1)
    CEqual r category t expected ->
      do
        cat <- categoryEnc category
        ti <- typ t
        ex <- expectedEnc expected
        pushCon $ fieldMsg 3 $ fieldMsg 1 (region r) <> fieldMsg 2 cat <> fieldVarint 3 (fromIntegral ti) <> fieldMsg 4 ex
    CLocal r n expected ->
      do
        nm <- name n
        ex <- expectedEnc expected
        pushCon $ fieldMsg 4 $ fieldMsg 1 (region r) <> fieldVarint 2 (fromIntegral nm) <> fieldMsg 3 ex
    CForeign r n annotation expected ->
      do
        nm <- name n
        an <- annotationEnc annotation
        ex <- expectedEnc expected
        pushCon $ fieldMsg 5 $ fieldMsg 1 (region r) <> fieldVarint 2 (fromIntegral nm) <> fieldMsg 3 an <> fieldMsg 4 ex
    CPattern r category t expected ->
      do
        cat <- pCategoryEnc category
        ti <- typ t
        ex <- pExpectedEnc expected
        pushCon $ fieldMsg 6 $ fieldMsg 1 (region r) <> fieldMsg 2 cat <> fieldVarint 3 (fromIntegral ti) <> fieldMsg 4 ex
    CNode (Can.NodeId nid) r t ->
      do
        ti <- typ t
        pushCon $ fieldMsg 7 $ fieldVarint 1 (fromIntegral nid) <> fieldMsg 2 (region r) <> fieldVarint 3 (fromIntegral ti)
    CLiteral site r value t ->
      do
        ti <- typ t
        pushCon $
          fieldMsg 8 $
            fieldBool 1 (site == InPattern) <> fieldMsg 2 (region r) <> fieldString 3 (show value) <> fieldVarint 4 (fromIntegral ti)
    CRestrict inner ->
      do i <- con inner; pushCon (oneofVarint 9 (fromIntegral i))
    CAnd cs ->
      do
        is <- mapM con cs
        pushCon $ fieldMsg 10 $ packed 1 (map fromIntegral is)
    CLet rigids flexes header headerCon bodyCon ->
      do
        rs <- mapM var rigids
        fs <- mapM var flexes
        hs <- forM (Map.toList header) $ \(n, A.At r t) ->
          do
            nm <- name n
            ti <- typ t
            return $ fieldMsg 3 $ fieldVarint 1 (fromIntegral nm) <> fieldMsg 2 (region r) <> fieldVarint 3 (fromIntegral ti)
        h <- con headerCon
        b <- con bodyCon
        pushCon $
          fieldMsg 11 $
            packed 1 (map fromIntegral rs)
              <> packed 2 (map fromIntegral fs)
              <> mconcat hs
              <> fieldVarint 4 (fromIntegral h)
              <> fieldVarint 5 (fromIntegral b)

expectedEnc :: E.Expected Type -> Enc B.Builder
expectedEnc expected =
  case expected of
    E.NoExpectation t ->
      do i <- typ t; return (oneofVarint 1 (fromIntegral i))
    E.FromContext r context t ->
      do
        cx <- contextEnc context
        i <- typ t
        return $ fieldMsg 2 $ fieldMsg 1 (region r) <> fieldMsg 2 cx <> fieldVarint 3 (fromIntegral i)
    E.FromAnnotation n arity sub t ->
      do
        nm <- name n
        i <- typ t
        let s =
              case sub of
                E.TypedIfBranch ix -> oneofVarint 1 (index ix)
                E.TypedCaseBranch ix -> oneofVarint 2 (index ix)
                E.TypedBody -> oneofVarint 3 1
        return $ fieldMsg 3 $ fieldVarint 1 (fromIntegral nm) <> fieldVarint 2 (fromIntegral arity) <> fieldMsg 3 s <> fieldVarint 4 (fromIntegral i)

index :: Index.ZeroBased -> Word64
index =
  fromIntegral . Index.toMachine

contextEnc :: E.Context -> Enc B.Builder
contextEnc context =
  case context of
    E.ArrayEntry ix -> return (oneofVarint 1 (index ix))
    E.Negate -> return (oneofVarint 2 1)
    E.OpLeft n -> oneofName 3 n
    E.OpRight n -> oneofName 4 n
    E.IfCondition -> return (oneofVarint 5 1)
    E.IfBranch ix -> return (oneofVarint 6 (index ix))
    E.CaseBranch ix -> return (oneofVarint 7 (index ix))
    E.CallArity callee arity ->
      do
        m <- maybeNameEnc callee
        return $ fieldMsg 8 $ fieldMsg 1 m <> fieldVarint 2 (fromIntegral arity)
    E.CallArg callee ix ->
      do
        m <- maybeNameEnc callee
        return $ fieldMsg 9 $ fieldMsg 1 m <> fieldVarint 2 (index ix)
    E.RecordAccess recordRegion record fieldRegion field ->
      do
        rec <- maybeName record
        f <- name field
        return $
          fieldMsg 10 $
            fieldMsg 1 (region recordRegion) <> fieldVarint 2 (fromIntegral rec) <> fieldMsg 3 (region fieldRegion) <> fieldVarint 4 (fromIntegral f)
    E.RecordUpdateKeys keys ->
      do
        names <- mapM name (Map.keys keys)
        let regions = [region r | Can.FieldUpdate r _ <- Map.elems keys]
        return $ fieldMsg 11 $ packed 1 (map fromIntegral names) <> mconcat (map (fieldMsg 2) regions)
    E.RecordUpdateValue n -> oneofName 12 n
    E.Destructure -> return (oneofVarint 13 1)
    E.Annotation -> return (oneofVarint 14 1)
    E.Refinement n -> oneofName 15 n

oneofName :: Word32 -> Name.Name -> Enc B.Builder
oneofName tag n =
  do i <- name n; return (oneofVarint tag (fromIntegral i))

maybeNameEnc :: E.MaybeName -> Enc B.Builder
maybeNameEnc m =
  case m of
    E.FuncName n -> oneofName 1 n
    E.CtorName n -> oneofName 2 n
    E.OpName n -> oneofName 3 n
    E.NoName -> return (oneofVarint 4 1)

categoryEnc :: E.Category -> Enc B.Builder
categoryEnc category =
  case category of
    E.Array -> return (oneofVarint 1 1)
    E.Number -> return (oneofVarint 2 1)
    E.Float -> return (oneofVarint 3 1)
    E.String -> return (oneofVarint 4 1)
    E.Char -> return (oneofVarint 5 1)
    E.If -> return (oneofVarint 6 1)
    E.Case -> return (oneofVarint 7 1)
    E.CallResult m -> fieldMsg 8 <$> maybeNameEnc m
    E.Lambda -> return (oneofVarint 9 1)
    E.Accessor n -> oneofName 10 n
    E.Access n -> oneofName 11 n
    E.Record -> return (oneofVarint 12 1)
    E.Effects -> return (oneofVarint 13 1)
    E.Local n -> oneofName 14 n
    E.Foreign n -> oneofName 15 n
    E.Annotated -> return (oneofVarint 16 1)

pExpectedEnc :: E.PExpected Type -> Enc B.Builder
pExpectedEnc expected =
  case expected of
    E.PNoExpectation t ->
      do i <- typ t; return (oneofVarint 1 (fromIntegral i))
    E.PFromContext r context t ->
      do
        cx <- pContextEnc context
        i <- typ t
        return $ fieldMsg 2 $ fieldMsg 1 (region r) <> fieldMsg 2 cx <> fieldVarint 3 (fromIntegral i)

pContextEnc :: E.PContext -> Enc B.Builder
pContextEnc context =
  case context of
    E.PTypedArg n ix -> named 1 n ix
    E.PCaseMatch ix -> return (oneofVarint 2 (index ix))
    E.PCtorArg n ix -> named 3 n ix
    E.PArrayEntry ix -> return (oneofVarint 4 (index ix))
  where
    named tag n ix =
      do
        nm <- name n
        return $ fieldMsg tag $ fieldVarint 1 (fromIntegral nm) <> fieldVarint 2 (index ix)

pCategoryEnc :: E.PCategory -> Enc B.Builder
pCategoryEnc category =
  case category of
    E.PRecord -> return (oneofVarint 1 1)
    E.PArray -> return (oneofVarint 2 1)
    E.PCtor n -> oneofName 3 n
    E.PInt -> return (oneofVarint 4 1)
    E.PStr -> return (oneofVarint 5 1)
    E.PChr -> return (oneofVarint 6 1)
    E.PBool -> return (oneofVarint 7 1)

-- PROTOBUF
--
-- Implicit-presence fields are left out at their default; a oneof member is
-- written whenever it is the one chosen; repeated scalars are packed.

varint :: Word64 -> B.Builder
varint n
  | n < 0x80 = B.word8 (fromIntegral n)
  | otherwise = B.word8 (fromIntegral (n .&. 0x7f) .|. 0x80) <> varint (n `shiftR` 7)

key :: Word32 -> Word64 -> B.Builder
key tag wire =
  varint ((fromIntegral tag * 8) .|. wire)

fieldVarint :: Word32 -> Word64 -> B.Builder
fieldVarint tag n
  | n == 0 = mempty
  | otherwise = oneofVarint tag n

oneofVarint :: Word32 -> Word64 -> B.Builder
oneofVarint tag n =
  key tag 0 <> varint n

fieldBool :: Word32 -> Bool -> B.Builder
fieldBool tag b =
  if b then oneofVarint tag 1 else mempty

lengthDelimited :: Word32 -> BL.ByteString -> B.Builder
lengthDelimited tag bytes =
  key tag 2 <> varint (fromIntegral (BL.length bytes)) <> B.lazyByteString bytes

-- | A message field, written even when the message is empty: a oneof member's
-- message is always written, and an implicit one only ever empty where the
-- reader's default is the same.
fieldMsg :: Word32 -> B.Builder -> B.Builder
fieldMsg tag inner =
  lengthDelimited tag (B.toLazyByteString inner)

fieldString :: Word32 -> String -> B.Builder
fieldString tag s =
  lengthDelimited tag (B.toLazyByteString (B.stringUtf8 s))

packed :: Word32 -> [Word64] -> B.Builder
packed tag ns =
  case ns of
    [] -> mempty
    _ -> lengthDelimited tag (B.toLazyByteString (foldMap varint ns))

-- THE RESULT

-- | The solve, timed, and what it made of the constraint, as 'renderResult'
-- writes it, in @<Module>.solved.txt@. The time is the Haskell's bar for the
-- solver in Geng (§SH12), in nanoseconds,
-- in @<Module>.solve.ns@: the solve, with the result's maps forced as far as
-- their sizes, as the Geng drivers time their solve. The text is not
-- counted.
solveTimed :: FilePath -> ModuleName.Canonical -> IO (Either (NE.List E.Error) Solve.Solved) -> IO (Either (NE.List E.Error) Solve.Solved)
solveTimed dir home solve =
  do
    start <- getMonotonicTimeNSec
    result <- solve
    _ <- evaluate (spine result)
    end <- getMonotonicTimeNSec
    when (not timesOnly) $
      do
        path <- fileOf dir home "solved.txt"
        BL.writeFile path (B.toLazyByteString (renderResult result))
    timePath <- fileOf dir home "solve.ns"
    writeFile timePath (show (end - start) ++ "\n")
    return result

-- | One line an entry, each map in key order:
--
-- > annotation <name> : <annotation>
-- > node <id> <canonical type>
-- > core <id> <Core type>
-- > default <name> <canonical type>
-- > literal <expression|pattern> <region> <value> <Basics type, or ->
--
-- or, when the solve failed, @error <error>@ for each error in order. Every
-- type is written in full, with each module as @author/project:Module@.
-- | The result's maps and list, as far as their sizes: what the clock counts
-- of a result built lazily.
spine :: Either (NE.List E.Error) Solve.Solved -> Int
spine result =
  case result of
    Left (NE.List _ es) -> length es
    Right (Solve.Solved annotations nodeTypes coreNodeTypes defaults widths) ->
      Map.size annotations + Map.size nodeTypes + Map.size coreNodeTypes + Map.size defaults + length widths

renderResult :: Either (NE.List E.Error) Solve.Solved -> B.Builder
renderResult result =
  case result of
    Left (NE.List e es) ->
      foldMap (\err -> "error " <> renderError err <> "\n") (e : es)
    Right (Solve.Solved annotations nodeTypes coreNodeTypes defaults widths) ->
      mconcat
        [ foldMap (\(n, a) -> "annotation " <> nameB n <> " : " <> renderAnnotation a <> "\n") (Map.toList annotations),
          foldMap (\(Can.NodeId i, t) -> "node " <> B.intDec i <> " " <> renderCan t <> "\n") (Map.toList nodeTypes),
          foldMap (\(Can.NodeId i, t) -> "core " <> B.intDec i <> " " <> renderCore t <> "\n") (Map.toList coreNodeTypes),
          foldMap (\(n, t) -> "default " <> nameB n <> " " <> renderCan t <> "\n") (Map.toList defaults),
          foldMap renderWidth widths
        ]
  where
    renderWidth (site, r, value, width) =
      "literal "
        <> (if site == InPattern then "pattern " else "expression ")
        <> renderRegion r
        <> " "
        <> B.integerDec value
        <> " "
        <> maybe "-" nameB width
        <> "\n"

nameB :: Name.Name -> B.Builder
nameB =
  B.stringUtf8 . Name.toChars

homeB :: ModuleName.Canonical -> B.Builder
homeB (ModuleName.Canonical pkg n) =
  B.stringUtf8 (Pkg.toChars pkg) <> ":" <> nameB n

qualB :: ModuleName.Canonical -> Name.Name -> B.Builder
qualB home n =
  homeB home <> "." <> nameB n

renderRegion :: A.Region -> B.Builder
renderRegion (A.Region (A.Position r1 c1) (A.Position r2 c2)) =
  B.word16Dec r1 <> ":" <> B.word16Dec c1 <> "-" <> B.word16Dec r2 <> ":" <> B.word16Dec c2

spaced :: [B.Builder] -> B.Builder
spaced =
  mconcat . List.intersperse " "

classB :: Class.Class -> B.Builder
classB c =
  case c of
    Class.Num -> "Num"
    Class.Integral -> "Integral"
    Class.Fractional -> "Fractional"
    Class.Bits -> "Bits"

-- | @forall a [C, D] b [] . T@, the variables in name order.
renderAnnotation :: Can.Annotation -> B.Builder
renderAnnotation (Can.Forall freeVars t) =
  "forall"
    <> foldMap (\(n, cs) -> " " <> nameB n <> " [" <> mconcat (List.intersperse ", " [qualB h c | Can.Class h c <- cs]) <> "]") (Map.toList freeVars)
    <> " . "
    <> renderCan t

-- | @(-> A B)@, @a@, @(home.Name A ...)@, @{f\@0: T, ... | r}@,
-- @(alias home.Name [a = T, ...] holey|filled nominal|plain T)@.
renderCan :: Can.Type -> B.Builder
renderCan t =
  case t of
    Can.TLambda a b -> "(-> " <> renderCan a <> " " <> renderCan b <> ")"
    Can.TVar n -> nameB n
    Can.TType home n args -> "(" <> spaced (qualB home n : map renderCan args) <> ")"
    Can.TRecord fields ext ->
      "{"
        <> mconcat (List.intersperse ", " [nameB f <> "@" <> B.word16Dec o <> ": " <> renderCan ft | (f, Can.FieldType o ft) <- Map.toList fields])
        <> maybe "" (\e -> " | " <> nameB e) ext
        <> "}"
    Can.TAlias home n args aliasType ->
      let (kind, nominal, body) =
            case aliasType of
              Can.Holey nom b -> ("holey" :: B.Builder, nom, b)
              Can.Filled nom b -> ("filled", nom, b)
       in "(alias "
            <> qualB home n
            <> " ["
            <> mconcat (List.intersperse ", " [nameB a <> " = " <> renderCan at | (a, at) <- args])
            <> "] "
            <> kind
            <> (if nominal then " nominal" else " plain")
            <> (if brief then "" else " " <> renderCan body)
            <> ")"

-- | @a@, @(home.Name A ...)@, @(fn A ... -> R)@, @{f: T, ... | r}\@home.Alias@,
-- @(forall [a ...] [home.C T, ...] T)@.
renderCore :: Core.Type -> B.Builder
renderCore t =
  case t of
    Core.TVar n -> nameB n
    Core.TCon (Core.QualName home n) args -> "(" <> spaced (qualB home n : map renderCore args) <> ")"
    Core.TFun args result -> "(fn " <> spaced (map renderCore args) <> " -> " <> renderCore result <> ")"
    Core.TRecord _ _
      | brief,
        Just (Core.QualName home n) <- Core.recordAlias t ->
          "@" <> qualB home n
    Core.TRecord fields row ->
      "{"
        <> mconcat (List.intersperse ", " [nameB f <> ": " <> renderCore ft | (f, ft) <- fields])
        <> maybe "" (\r -> " | " <> nameB r) row
        <> "}"
        <> maybe "" (\(Core.QualName home n) -> "@" <> qualB home n) (Core.recordAlias t)
    Core.TForall vars constraints body ->
      "(forall ["
        <> spaced (map nameB vars)
        <> "] ["
        <> mconcat (List.intersperse ", " [qualB home n <> " " <> renderCore ct | Core.CClass (Core.QualName home n) ct <- constraints])
        <> "] "
        <> renderCore body
        <> ")"

renderError :: E.Error -> B.Builder
renderError err =
  case err of
    E.BadExpr r category t expected ->
      "bad-expr " <> renderRegion r <> " " <> renderCategory category <> " " <> renderT t <> " " <> renderExpected expected
    E.BadPattern r category t expected ->
      "bad-pattern " <> renderRegion r <> " " <> renderPCategory category <> " " <> renderT t <> " " <> renderPExpected expected
    E.InfiniteType r n t ->
      "infinite " <> renderRegion r <> " " <> nameB n <> " " <> renderT t
    E.AnnotationTooGeneral r n v ->
      "too-general " <> renderRegion r <> " " <> nameB n <> " " <> nameB v
    E.ComputedTooGeneral r n v ->
      "computed-too-general " <> renderRegion r <> " " <> nameB n <> " " <> nameB v
    E.ComputedOpen r n t ->
      "computed-open " <> renderRegion r <> " " <> nameB n <> " " <> renderCan t
    E.Held n r inner ->
      "held " <> nameB n <> " " <> renderRegion r <> " " <> renderError inner

-- | An error's type: @(-> A B C ...)@, @infinite@, @error@, @?a@,
-- @?a[Num, ...]@, @!a@, @!a[...]@, @(home.Name A ...)@,
-- @{f: T, ... | ?r}@ (or @!r@, or nothing when closed),
-- @(alias home.Name [a = T, ...] T)@.
renderT :: T.Type -> B.Builder
renderT t =
  case t of
    T.Lambda a b cs -> "(-> " <> spaced (map renderT (a : b : cs)) <> ")"
    T.Infinite -> "infinite"
    T.Error -> "error"
    T.FlexVar n -> "?" <> nameB n
    T.FlexSuper (T.Super cs) n -> "?" <> nameB n <> supers cs
    T.RigidVar n -> "!" <> nameB n
    T.RigidSuper (T.Super cs) n -> "!" <> nameB n <> supers cs
    T.Type home n args -> "(" <> spaced (qualB home n : map renderT args) <> ")"
    T.Record fields ext ->
      "{"
        <> mconcat (List.intersperse ", " [nameB f <> ": " <> renderT ft | (f, ft) <- Map.toList fields])
        <> ( case ext of
               T.Closed -> ""
               T.FlexOpen e -> " | ?" <> nameB e
               T.RigidOpen e -> " | !" <> nameB e
           )
        <> "}"
    T.Alias home n args real ->
      "(alias " <> qualB home n <> " [" <> mconcat (List.intersperse ", " [nameB a <> " = " <> renderT at | (a, at) <- args]) <> "] " <> renderT real <> ")"
  where
    supers cs = "[" <> mconcat (List.intersperse ", " (map classB cs)) <> "]"

renderExpected :: E.Expected T.Type -> B.Builder
renderExpected expected =
  case expected of
    E.NoExpectation t -> "(no-expectation " <> renderT t <> ")"
    E.FromContext r context t -> "(from-context " <> renderRegion r <> " " <> renderContext context <> " " <> renderT t <> ")"
    E.FromAnnotation n arity sub t ->
      "(from-annotation "
        <> nameB n
        <> " "
        <> B.intDec arity
        <> " "
        <> ( case sub of
               E.TypedIfBranch ix -> "if-branch " <> ixB ix
               E.TypedCaseBranch ix -> "case-branch " <> ixB ix
               E.TypedBody -> "body"
           )
        <> " "
        <> renderT t
        <> ")"

ixB :: Index.ZeroBased -> B.Builder
ixB =
  B.intDec . Index.toMachine

renderContext :: E.Context -> B.Builder
renderContext context =
  case context of
    E.ArrayEntry ix -> "(array-entry " <> ixB ix <> ")"
    E.Negate -> "negate"
    E.OpLeft n -> "(op-left " <> nameB n <> ")"
    E.OpRight n -> "(op-right " <> nameB n <> ")"
    E.IfCondition -> "if-condition"
    E.IfBranch ix -> "(if-branch " <> ixB ix <> ")"
    E.CaseBranch ix -> "(case-branch " <> ixB ix <> ")"
    E.CallArity m arity -> "(call-arity " <> renderMaybeName m <> " " <> B.intDec arity <> ")"
    E.CallArg m ix -> "(call-arg " <> renderMaybeName m <> " " <> ixB ix <> ")"
    E.RecordAccess r1 record r2 field ->
      "(record-access " <> renderRegion r1 <> " " <> maybe "-" nameB record <> " " <> renderRegion r2 <> " " <> nameB field <> ")"
    E.RecordUpdateKeys keys ->
      "(record-update-keys" <> foldMap (\(n, Can.FieldUpdate r _) -> " " <> nameB n <> "@" <> renderRegion r) (Map.toList keys) <> ")"
    E.RecordUpdateValue n -> "(record-update-value " <> nameB n <> ")"
    E.Destructure -> "destructure"
    E.Annotation -> "annotation"
    E.Refinement n -> "(refinement " <> nameB n <> ")"

renderMaybeName :: E.MaybeName -> B.Builder
renderMaybeName m =
  case m of
    E.FuncName n -> "func:" <> nameB n
    E.CtorName n -> "ctor:" <> nameB n
    E.OpName n -> "op:" <> nameB n
    E.NoName -> "-"

renderCategory :: E.Category -> B.Builder
renderCategory category =
  case category of
    E.Array -> "array"
    E.Number -> "number"
    E.Float -> "float"
    E.String -> "string"
    E.Char -> "char"
    E.If -> "if"
    E.Case -> "case"
    E.CallResult m -> "(call-result " <> renderMaybeName m <> ")"
    E.Lambda -> "lambda"
    E.Accessor n -> "(accessor " <> nameB n <> ")"
    E.Access n -> "(access " <> nameB n <> ")"
    E.Record -> "record"
    E.Effects -> "effects"
    E.Local n -> "(local " <> nameB n <> ")"
    E.Foreign n -> "(foreign " <> nameB n <> ")"
    E.Annotated -> "annotated"

renderPExpected :: E.PExpected T.Type -> B.Builder
renderPExpected expected =
  case expected of
    E.PNoExpectation t -> "(no-expectation " <> renderT t <> ")"
    E.PFromContext r context t -> "(from-context " <> renderRegion r <> " " <> renderPContext context <> " " <> renderT t <> ")"

renderPContext :: E.PContext -> B.Builder
renderPContext context =
  case context of
    E.PTypedArg n ix -> "(typed-arg " <> nameB n <> " " <> ixB ix <> ")"
    E.PCaseMatch ix -> "(case-match " <> ixB ix <> ")"
    E.PCtorArg n ix -> "(ctor-arg " <> nameB n <> " " <> ixB ix <> ")"
    E.PArrayEntry ix -> "(array-entry " <> ixB ix <> ")"

renderPCategory :: E.PCategory -> B.Builder
renderPCategory category =
  case category of
    E.PRecord -> "record"
    E.PArray -> "array"
    E.PCtor n -> "(ctor " <> nameB n <> ")"
    E.PInt -> "int"
    E.PStr -> "str"
    E.PChr -> "chr"
    E.PBool -> "bool"

