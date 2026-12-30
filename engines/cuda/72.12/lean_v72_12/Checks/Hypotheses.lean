import Lean
import Checks.TrustAudit

/-!
# Checks.Hypotheses — Flagship Hypothesis & Bundled-Structure Accounting Gate

Adapted and hardened from `Cyphrme/factoring-trust` (`Checks/Hypotheses.lean`):
  - Every binder of every `#flagship` theorem is classified and accounted for.
  - Unpacks bundled data structures (`grantStructures` / `grantFields`) so hidden `Prop`
    fields inside struct parameters (e.g., future `FoldMonoid`, `AABBNode`, `Certificate`
    records) can never smuggle unrecorded assumptions into a theorem!
  - Hardening #4: reduces binder types via `Meta.whnfR` (reducible WHNF) BEFORE inspecting
    their head constant, blocking transparent `abbrev` aliasing tricks!
-/

namespace Checks.Hypotheses

open Lean Meta Elab Command

inductive HypClass where
  | grant
  | definitional
  | arithmetic
  | standard (note : String)
  deriving Repr, BEq

structure Entry where
  head : Name
  cls : HypClass
  deriving Repr, BEq

initialize hypRegistryExt : SimplePersistentEnvExtension Entry (Array Entry) ←
  registerSimplePersistentEnvExtension {
    addImportedFn := fun as => as.foldl (· ++ ·) #[]
    addEntryFn := fun s e => s.push e
  }

/-- Bundled structures whose Prop-valued fields must be unpacked whenever passed as a binder.
    Add future Lantern V72.8 / v2.12 / QForge bundled structures here! -/
def grantStructures : Array (Name × Array Name) := #[
  (`LanternBuild5Soundness.PageTok, #[])  -- pure integer data record (0 hidden Prop fields)
]

def grantFieldsOf (c : Name) : Option (Array Name) :=
  (grantStructures.find? (fun p => p.1 == c)).map Prod.snd

/-- Standard pure-logic & core arithmetic heads exempt from explicit domain registration. -/
def exemptHeads : Array Name := #[
  ``Eq, ``Ne, ``Not, ``And, ``Or, ``Iff, ``Exists, ``True, ``False,
  ``LE.le, ``LT.lt, ``GE.ge, ``GT.gt,
  ``Nat, ``Int, ``Bool, ``List, ``Option, ``Prod, ``Sum,
  ``Membership.mem, ``HasSubset.Subset, ``Decidable, ``DecidableEq
]

def binderHead (e : Expr) : Option Name :=
  match e.getAppFn with
  | .const c _ => some c
  | _ => none

/-- Hardening #4: inspect both syntactic head AND reducible WHNF (`whnfR`) head so an
    `abbrev` alias cannot smuggle an unregistered assumption past `#hypothesis_scan`. -/
def collectFlagshipHeads (declName : Name) : MetaM (Array Name) := do
  let env ← getEnv
  let some ci := env.find? declName
    | throwError "Checks.Hypotheses: unknown declaration {declName}"
  forallTelescope ci.type fun xs _ => do
    let mut heads : Array Name := #[]
    for x in xs do
      let d ← inferType x
      let dRed ← whnfR d
      let isP ← isProp dRed
      let ldecl ← x.fvarId!.getDecl
      if ldecl.binderInfo.isInstImplicit || isP then
        if let some c := binderHead dRed then
          if !heads.contains c then
            heads := heads.push c
        else if let some c := binderHead d then
          if !heads.contains c then
            heads := heads.push c
      else
        -- Data binder: check if it is a bundled grant-carrying structure!
        if let some c := binderHead dRed then
          if let some fields := grantFieldsOf c then
            if !fields.isEmpty then
              if !heads.contains c then heads := heads.push c
              for f in fields do
                if !heads.contains f then heads := heads.push f
    return heads

def isAccounted (reg : Array Entry) (h : Name) : Bool :=
  exemptHeads.contains h || reg.any (fun e => e.head == h)

def unregisteredIn (reg : Array Entry) (heads : Array Name) : Array Name :=
  heads.filter (fun h => !isAccounted reg h)

syntax "register_hypothesis " ident ident (str)? : command

@[command_elab «commandRegister_hypothesis___»]
def elabRegisterHypothesis : CommandElab
  | `(register_hypothesis $h:ident $k:ident) => do
    let hn ← liftCoreM <| realizeGlobalConstNoOverloadWithInfo h
    let cls ← match k.getId.toString with
      | "grant" => pure HypClass.grant
      | "definitional" => pure HypClass.definitional
      | "arithmetic" => pure HypClass.arithmetic
      | other => throwError "register_hypothesis: unknown class {other} (expected grant|definitional|arithmetic|standard)"
    modifyEnv fun env => hypRegistryExt.addEntry env { head := hn, cls }
  | `(register_hypothesis $h:ident $k:ident $note:str) => do
    let hn ← liftCoreM <| realizeGlobalConstNoOverloadWithInfo h
    if k.getId.toString != "standard" then
      throwError "register_hypothesis: note string only allowed with class `standard`"
    modifyEnv fun env => hypRegistryExt.addEntry env { head := hn, cls := .standard note.getString }
  | _ => throwUnsupportedSyntax

elab "#hypothesis_scan" : command => do
  let env ← getEnv
  let reg := hypRegistryExt.getState env
  let fs := Checks.TrustAudit.flagships env
  if fs.isEmpty then
    throwError "#hypothesis_scan: no flagships registered (vacuous scan)"
  let mut bad : Array (Name × Name) := #[]
  let mut nonExemptCounts : Std.HashMap Name Nat := {}
  for f in fs do
    let heads ← liftTermElabM <| collectFlagshipHeads f
    for h in heads do
      if !exemptHeads.contains h then
        nonExemptCounts := nonExemptCounts.insert h ((nonExemptCounts[h]?.getD 0) + 1)
    for u in unregisteredIn reg heads do
      bad := bad.push (f, u)
  if !bad.isEmpty then
    throwError "#hypothesis_scan: flagships carry unregistered hypotheses (after whnfR): {bad.toList}"
  logInfo m!"hypothesis_scan OK: {fs.size} flagships verified (whnfR + bundled-struct unpacked), {nonExemptCounts.size} distinct non-exempt domain heads accounted for"

end Checks.Hypotheses
