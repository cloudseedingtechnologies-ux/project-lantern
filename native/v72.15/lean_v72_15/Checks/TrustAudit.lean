import Lean
import Lean.Util.CollectAxioms
import Lean.Compiler.ExternAttr
import Lean.Compiler.ImplementedByAttr
import Lean.Compiler.CSimpAttr
import Checks.Roots

/-!
# Checks.TrustAudit — Hardened Axiom, Trust-Escape & Flagship Pinning Gates

Builds on `Cyphrme/factoring-trust` (`Checks/AxiomScan.lean`) with our hardening upgrades:
  - Hardening #1: `#trust_escape_scan` filters strictly by **module root**
    (`env.getModuleIdxFor? n`), NEVER declaration namespace root (`n.getRoot`), so a
    math file cannot evade scanning by entering `namespace Checks`.
  - Hardening #2: Checks `ci.isUnsafe` across ALL `ConstantInfo` kinds (catching
    `unsafe inductive`, `unsafe structure`, `unsafe opaque`, `unsafe def`), PLUS
    `.opaqueInfo _`, `@[implemented_by]`, `@[extern]`, and `@[csimp]`.
  - Dual axiom ceilings: `#axiom_scan_constructive` (`[propext, Quot.sound]`, forbidding
    even `Classical.choice` on constructive Lantern arithmetic proofs!) and `#axiom_scan`
    (`[propext, Classical.choice, Quot.sound]`), both forbidding `sorryAx`, `Lean.ofReduceBool`,
    `Lean.trustCompiler` (`native_decide`), and all custom axioms.
-/

namespace Checks.TrustAudit

open Lean Elab Command

def constructiveAllowedAxioms : Array Name := #[``propext, ``Quot.sound]
def standardAllowedAxioms : Array Name := #[``propext, ``Classical.choice, ``Quot.sound]

/-- Returns the module root owning declaration `n`, or `none` if defined in the currently
    elaborating file (which is treated as belonging to the invoking module). -/
def moduleRootOf (env : Environment) (n : Name) : Option Name :=
  match env.getModuleIdxFor? n with
  | some idx => some env.header.moduleNames[idx]!.getRoot
  | none => none

/-- True iff declaration `n` belongs to a project module (or the currently elaborating file). -/
def ownedByProject (env : Environment) (n : Name) : Bool :=
  match moduleRootOf env n with
  | some r => Checks.Roots.projectRoots.contains r
  | none => true

/-- True iff declaration `n` belongs to a math (non-`Checks`) project module.
    Hardening #1: checks MODULE root, never namespace root! -/
def ownedByMathModule (env : Environment) (n : Name) : Bool :=
  match moduleRootOf env n with
  | some r => Checks.Roots.projectRoots.contains r && r != `Checks
  | none => false

/-- Pure core check for explicit `axiom` declarations in project modules. -/
def projectAxiomDecls (env : Environment) : Array Name := Id.run do
  let mut out : Array Name := #[]
  for (n, ci) in env.constants.toList do
    if ci.isAxiom && ownedByProject env n then
      out := out.push n
  return out

/-- Axiom audit over math (non-`Checks`) project modules (optionally restricted to `onlyModules`).
    Uses `Lean.collectAxioms` directly in `CommandElabM` (portable across Lean 4.29–4.36+). -/
def mathAxiomViolationsM (allowed : Array Name) (onlyModules : Option (Array Name) := none)
    : CommandElabM (Array (Name × Name)) := do
  let env ← getEnv
  let mut bad : Array (Name × Name) := #[]
  for (n, ci) in env.constants.toList do
    if ownedByMathModule env n then
      let modOk := match onlyModules with
        | none => true
        | some ms =>
          match env.getModuleIdxFor? n with
          | some idx => ms.contains env.header.moduleNames[idx]!
          | none => false
      if modOk then
        match ci with
        | .defnInfo _ | .thmInfo _ | .opaqueInfo _ =>
          let axs ← Lean.collectAxioms n
          for a in axs do
            if !allowed.contains a then
              bad := bad.push (n, a)
        | _ => pure ()
  return bad

/-- Pure trust-escape audit over ALL constants owned by math (non-`Checks`) modules.
    Hardening #1 (module-root filter) + Hardening #2 (all `ConstantInfo` kinds for `isUnsafe`,
    plus `opaque`, `@[implemented_by]`, `@[extern]`, and `@[csimp]`). -/
def trustEscapeViolations (env : Environment) : Array (Name × String) := Id.run do
  let mut bad : Array (Name × String) := #[]
  for (n, ci) in env.constants.toList do
    if ownedByMathModule env n then
      if ci.isUnsafe then
        bad := bad.push (n, "unsafe")
      if let .opaqueInfo _ := ci then
        bad := bad.push (n, "opaque/partial")
      if (Lean.Compiler.getImplementedBy? env n).isSome then
        bad := bad.push (n, "@[implemented_by]")
      if Lean.isExtern env n then
        bad := bad.push (n, "@[extern]")
      if Lean.Compiler.CSimp.ext.getState env |>.map.contains n then
        bad := bad.push (n, "@[csimp]")
  return bad

/-- Persistent registry of pinned flagship declarations. -/
initialize flagshipExt : SimplePersistentEnvExtension Name (Array Name) ←
  registerSimplePersistentEnvExtension {
    addImportedFn := fun as => as.foldl (· ++ ·) #[]
    addEntryFn := fun s n => s.push n
  }

def flagships (env : Environment) : Array Name :=
  flagshipExt.getState env

elab "#register_flagship " n:ident : command => do
  let declName ← liftCoreM <| realizeGlobalConstNoOverloadWithInfo n
  modifyEnv fun env => flagshipExt.addEntry env declName

macro "#flagship " n:ident : command =>
  `(#check @$n
    #print axioms $n
    #register_flagship $n)

elab "#no_project_axioms" : command => do
  let env ← getEnv
  let bad := projectAxiomDecls env
  if !bad.isEmpty then
    throwError "#no_project_axioms: custom axiom declarations found in project: {bad.toList}"
  logInfo "no_project_axioms OK: zero custom axiom declarations in project modules"

def constructiveModules : Array Name := #[
  `LanternCore.V724Soundness,
  `LanternCore.V7241Spectral,
  `LanternCore.V725AffineMultiAnchor,
  `LanternCore.V727V210V211Proofs,
  `LanternCore.V728AdaptiveMmrTree,
  `LanternCore.V729CrossPageCancellation,
  `LanternCore.V7291CrewSynergyProofs,
  `LanternCore.AbelPrefix,
  `LanternCore.OutwardInterval,
  `LanternCore.HistogramNesting,
  `LanternCore.V7212SuperPageAndTick127,
  `LanternCore.V26AdaptiveMoments,
  `LanternCore.V7213SlayerSoundness,
  `LanternCore.V7214HbmBreakerSoundness,
  `LanternCore.ConstantTermGems,
  `LanternCore.V7215Gqa8HbmCrusherSoundness
]

elab "#axiom_scan_constructive_modules" : command => do
  let bad ← mathAxiomViolationsM constructiveAllowedAxioms (some constructiveModules)
  if !bad.isEmpty then
    throwError "#axiom_scan_constructive_modules: disallowed axioms (incl. Classical.choice): {bad.toList}"
  logInfo m!"axiom_scan_constructive_modules OK: all declarations in {constructiveModules.toList} use at most propext, Quot.sound (ZERO Classical.choice, ZERO sorryAx, ZERO native_decide)"

elab "#axiom_scan" : command => do
  let bad ← mathAxiomViolationsM standardAllowedAxioms none
  if !bad.isEmpty then
    throwError "#axiom_scan: disallowed axioms (must be subset of propext, Classical.choice, Quot.sound): {bad.toList}"
  logInfo "axiom_scan OK: every LanternCore declaration uses at most propext, Classical.choice, Quot.sound (ZERO sorryAx, ZERO native_decide)"

elab "#trust_escape_scan" : command => do
  let env ← getEnv
  let bad := trustEscapeViolations env
  if !bad.isEmpty then
    throwError "#trust_escape_scan: trust escapes detected in math modules: {bad.toList}"
  logInfo "trust_escape_scan OK: zero unsafe/opaque/partial/@[implemented_by]/@[extern]/@[csimp] escapes in LanternCore"

end Checks.TrustAudit
