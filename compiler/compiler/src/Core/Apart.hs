{-# OPTIONS_GHC -Wall #-}

-- | A variable bound within another of its name, given a name of its own
-- (geng-lang @docs/m4-refine-wrap.md@ §WR110).
--
-- A program has none: the front end refuses to shadow. A pass makes one when
-- it widens a @let@'s scope to take in what follows it, where a scope beside
-- it may have used the name:
--
-- > let rule = (let one = a in \m -> m + one) in (let one = b in …)
-- >     ⟹     let one = a in let rule = \m -> m + one in let one = b in …
--
-- That says the same thing in Core, but what reads Core by its names takes the
-- two for one: a fact kept of the outer by its name, and JavaScript, whose
-- @var@ is the whole function's.
--
-- A function's parameters are renamed as the others are. A join's keep their
-- names: a loop's are the function's own ("Core.Pass.TailCall").
module Core.Apart
  ( apart,
    written,
  )
where

import Core.AST qualified as Core
import Core.Pass.Specialize qualified as Specialize
import Data.Functor.Identity (Identity (..))
import Data.List qualified as List
import Data.Map.Strict (Map)
import Data.Map.Strict qualified as Map
import Data.Name (Name)
import Data.Name qualified as Name
import Data.Set (Set)
import Data.Set qualified as Set

-- | The names in scope, and what the renamed among them are called.
data Scope = Scope
  { _taken :: Set Name,
    _names :: Map Name Name
  }

apart :: Core.Expr -> Core.Expr
apart = within (Scope Set.empty Map.empty)

within :: Scope -> Core.Expr -> Core.Expr
within scope e =
  case Core._exprValue e of
    Core.EVar name ->
      case Map.lookup name (_names scope) of
        Just other -> e {Core._exprValue = Core.EVar other}
        Nothing -> e
    Core.ELam bs body ->
      let (scope', bs') = List.mapAccumL bound scope bs
       in e {Core._exprValue = Core.ELam bs' (within scope' body)}
    Core.EWitLam bs body ->
      let (scope', bs') = List.mapAccumL bound scope bs
       in e {Core._exprValue = Core.EWitLam bs' (within scope' body)}
    Core.ELet binds body ->
      let step s (Core.Bind b v) = let (s', b') = bound s b in (s', Core.Bind b' (within s v))
          (scope', binds') = List.mapAccumL step scope binds
       in e {Core._exprValue = Core.ELet binds' (within scope' body)}
    Core.ELetRec binds body ->
      let (scope', bs') = List.mapAccumL bound scope (map Core._bindBinder binds)
       in e {Core._exprValue = Core.ELetRec (zipWith (\b' (Core.Bind _ v) -> Core.Bind b' (within scope' v)) bs' binds) (within scope' body)}
    Core.EJoin binds body ->
      let inside = kept (map Core._bindBinder binds) scope
       in e {Core._exprValue = Core.EJoin [Core.Bind b (joined inside v) | Core.Bind b v <- binds] (within inside body)}
    Core.ECase scrutinee alts fallback ->
      e {Core._exprValue = Core.ECase (within scope scrutinee) (map (alternative scope) alts) (fmap (within scope) fallback)}
    _ -> runIdentity (Specialize.childrenA (Identity . within scope) e)

-- | A join's value: its parameters keep their names.
joined :: Scope -> Core.Expr -> Core.Expr
joined scope e =
  case Core._exprValue e of
    Core.ELam bs body -> e {Core._exprValue = Core.ELam bs (within (kept bs scope) body)}
    _ -> within scope e

alternative :: Scope -> Core.Alt -> Core.Alt
alternative scope (Core.Alt p body) =
  let (scope', p') = pattern_ scope p
   in Core.Alt p' (within scope' body)

pattern_ :: Scope -> Core.Pattern -> (Scope, Core.Pattern)
pattern_ scope p =
  case p of
    Core.PVar b -> Core.PVar <$> bound scope b
    Core.PWild -> (scope, p)
    Core.PLit _ -> (scope, p)
    Core.PCtor q tag subs -> Core.PCtor q tag <$> List.mapAccumL pattern_ scope subs
    Core.PRecord fields -> Core.PRecord <$> List.mapAccumL (\s (n, q) -> (,) n <$> pattern_ s q) scope fields
    Core.PArray items tail_ ->
      let (scope1, items') = List.mapAccumL pattern_ scope items
          (scope2, tail') = List.mapAccumL bound scope1 tail_
       in (scope2, Core.PArray items' tail')
    Core.PAs b inner ->
      let (scope1, b') = bound scope b
          (scope2, inner') = pattern_ scope1 inner
       in (scope2, Core.PAs b' inner')

-- | A binder, renamed when its name is one already in scope.
bound :: Scope -> Core.Binder -> (Scope, Core.Binder)
bound scope binder
  | Set.member name (_taken scope) =
      (Scope (Set.insert other (_taken scope)) (Map.insert name other (_names scope)), binder {Core._binderName = other})
  | otherwise = (scope {_taken = Set.insert name (_taken scope)}, binder)
  where
    name = Core._binderName binder
    other = free name (_taken scope)

-- | Binders that keep their names, whatever is around them.
kept :: [Core.Binder] -> Scope -> Scope
kept bs scope =
  let names = map Core._binderName bs
   in Scope (foldr Set.insert (_taken scope) names) (foldr Map.delete (_names scope) names)

free :: Name -> Set Name -> Name
free name taken = go (1 :: Int)
  where
    go n
      | Set.member made taken = go (n + 1)
      | otherwise = made
      where
        made = Name.fromChars (Name.toChars (written name) ++ mark ++ show n)

-- | The name in the source: what a source map says.
written :: Name -> Name
written name =
  case [before | (before, after) <- zip (List.inits chars) (List.tails chars), mark `List.isPrefixOf` after] of
    before : _ -> Name.fromChars before
    [] -> name
  where
    chars = Name.toChars name

-- | A Geng name has no @$@, so no other name is one of these.
mark :: String
mark = "$again"
