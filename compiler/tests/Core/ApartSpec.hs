{-# LANGUAGE OverloadedStrings #-}

-- | A variable bound within another of its name gets one of its own
-- (geng-lang @docs/m4-refine-wrap.md@ §WR110).
module Core.ApartSpec where

import Core.AST qualified as Core
import Core.Apart qualified as Apart
import Helpers.Core
import Test.Hspec

spec :: Spec
spec = do
  describe "what it renames" $ do
    it "a let's name bound again, and only the reads of the second" $
      apart (let_ [("a", one), ("b", var "a"), ("a", int 2)] (call (var "a") [var "b"]))
        `shouldBe` "let a = 1; b = a; a$again1 = 2 in a$again1(b)"

    it "a value that reads the first, bound to the name again" $
      apart (let_ [("a", one)] (let_ [("a", call (var "a") [one])] (var "a")))
        `shouldBe` "let a = 1 in let a$again1 = a(1) in a$again1"

    it "a lambda's parameter, and a third by another name still" $
      apart (lam ["a"] (lam ["a"] (lam ["a"] (var "a"))))
        `shouldBe` "\\a -> \\a$again1 -> \\a$again2 -> a$again2"

    it "a recursive function's name, in itself too" $
      apart (let_ [("go", one)] (letRec [bind "go" (lam ["k"] (call (var "go") [var "k"]))] (var "go")))
        `shouldBe` "let go = 1 in letrec go$again1 = \\k -> go$again1(k) in go$again1"

    it "a pattern's binder" $
      apart (let_ [("a", one)] (node (Core.ECase (var "a") [Core.Alt (Core.PVar (binder "a")) (var "a")] Nothing)))
        `shouldBe` "let a = 1 in case a of a$again1 -> a$again1"

  describe "what it leaves" $ do
    it "one name in two scopes beside each other" $
      let body = call (let_ [("a", one)] (var "a")) [let_ [("a", int 2)] (var "a")]
       in Apart.apart body `shouldBe` body

    it "a join's parameters, which are the function's own" $
      let loop = lam ["i"] (node (Core.EJoin [bind "$t0" (lam ["i"] (node (Core.EJump "$t0" [var "i"])))] (node (Core.EJump "$t0" [var "i"]))))
       in Apart.apart loop `shouldBe` loop

  describe "the name in the source" $
    it "is what it was before it was renamed" $
      map Apart.written ["one$again1", "one", "$n3"] `shouldBe` ["one", "one", "$n3"]

apart :: Core.Expr -> String
apart = render . Apart.apart
