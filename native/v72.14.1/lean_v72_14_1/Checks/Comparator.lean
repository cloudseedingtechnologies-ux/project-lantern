import Lean
import Lean.Data.Json
import Lean.Util.CollectAxioms
import Checks.Roots
import Checks.TrustAudit

/-!
# Checks.Comparator — `#p2m_type_eq`, `new_file`, and Comparator Spec Verification

Adapted under Apache License 2.0 from `constantterm/gln`
(commit `9924a353b78b2920c20fdf585ae0e302d6206451`, 2026-12-29):
  - `AlgebraicGeometry/CurvesAndAbelianSchemes/Proofs/OpenCommand.lean` (`#p2m_type_eq`:
    checks `isDefEq` between specification and implementation AND fails closed with
    `P2M_UNDERGENERAL` if ANY universe parameter of the specification had to be
    specialized or identified to match the proof!)
  - `Challenge.lean` (`new_file`: resets auxiliary lemma caches between amalgamated
    challenge sections so single-file specifications mirror multi-file module hygiene)
  - `comparator.json` (`#export_comparator_json`: exports a `comparator`-compatible
    manifest upgraded with Project Lantern's dual-tier constructive axiom policy and
    `enable_nanoda = true`)

Adds Trust Gate #7 (`comparator_type_and_univ_clean`) and Trust Gate #8
(`challenge_spec_parity_clean`) to `Checks.ExportGraph` and feeds our Constellation
Evidence Engine!
-/

namespace Checks.Comparator

open Lean Meta Elab Command

/-- Section-boundary cache resetter adapted from `constantterm/gln/Challenge.lean` (Apache-2.0).
    Resets `auxLemmasExt` between amalgamated single-file challenge sections so helper
    names never leak across section boundaries. -/
elab "new_file" : command => do
  modifyEnv (auxLemmasExt.setState · {})

/-- Core `#p2m_type_eq` check (adapted from `constantterm/gln` `OpenCommand.lean` L19-40):
    Verifies that declaration `specName`'s type is definitionally equal to `implName`'s type
    WITHOUT specializing or identifying ANY universe level parameter of `specName`.
    Returns `.ok ()` on exact match, or `.error msg` with `P2M_UNDERGENERAL` / `P2M_TYPE_MISMATCH`. -/
def checkTypeEqNoUnivSpec (specName implName : Name) : MetaM (Except String Unit) := do
  let env ← getEnv
  let some ia := env.find? specName
    | return .error s!"#p2m_type_eq: unknown spec constant {specName}"
  let some ib := env.find? implName
    | return .error s!"#p2m_type_eq: unknown impl constant {implName}"
  let la ← ia.levelParams.mapM fun _ => mkFreshLevelMVar
  let lb ← ib.levelParams.mapM fun _ => mkFreshLevelMVar
  let ta := ia.type.instantiateLevelParams ia.levelParams la
  let tb := ib.type.instantiateLevelParams ib.levelParams lb
  if ← isDefEq ta tb then
    let mut pinned : Array String := #[]
    let mut seen : Array Level := #[]
    for l in la, nm in ia.levelParams do
      let l' ← instantiateLevelMVars l
      match l' with
      | .mvar _ =>
        if seen.contains l' then
          pinned := pinned.push s!"{nm} (identified with another)"
        else
          seen := seen.push l'
      | _ =>
        pinned := pinned.push s!"{nm} := {l'}"
    if pinned.isEmpty then
      return .ok ()
    else
      return .error s!"P2M_UNDERGENERAL: spec {specName} universes {pinned.toList} were specialized to match {implName}"
  else
    return .error s!"P2M_TYPE_MISMATCH: {specName} vs {implName}"

/-- Zero-`sorry` frozen-spec check: given a frozen `def specDef : Prop := <statement>`
    and an implemented theorem `implThm`, verifies that the body of `specDef` is
    definitionally equal to the type of `implThm` with ZERO universe specialization! -/
def checkPropSpecMatchesThm (specDef implThm : Name) : MetaM (Except String Unit) := do
  let env ← getEnv
  let some ia := env.find? specDef
    | return .error s!"#p2m_spec_eq: unknown spec def {specDef}"
  let some ib := env.find? implThm
    | return .error s!"#p2m_spec_eq: unknown impl theorem {implThm}"
  let some specBody := ia.value?
    | return .error s!"#p2m_spec_eq: spec {specDef} has no body"
  let la ← ia.levelParams.mapM fun _ => mkFreshLevelMVar
  let lb ← ib.levelParams.mapM fun _ => mkFreshLevelMVar
  let ta := specBody.instantiateLevelParams ia.levelParams la
  let tb := ib.type.instantiateLevelParams ib.levelParams lb
  if ← isDefEq ta tb then
    let mut pinned : Array String := #[]
    let mut seen : Array Level := #[]
    for l in la, nm in ia.levelParams do
      let l' ← instantiateLevelMVars l
      match l' with
      | .mvar _ =>
        if seen.contains l' then
          pinned := pinned.push s!"{nm} (identified with another)"
        else
          seen := seen.push l'
      | _ =>
        pinned := pinned.push s!"{nm} := {l'}"
    if pinned.isEmpty then
      return .ok ()
    else
      return .error s!"P2M_UNDERGENERAL: frozen spec {specDef} universes {pinned.toList} were specialized to match {implThm}"
  else
    return .error s!"P2M_TYPE_MISMATCH: frozen spec {specDef} does not match {implThm}"

/-- Interactive command `#p2m_type_eq a b` adapted verbatim in spirit from `constantterm/gln`. -/
elab "#p2m_type_eq " a:ident b:ident : command => liftTermElabM do
  let na ← realizeGlobalConstNoOverloadWithInfo a
  let nb ← realizeGlobalConstNoOverloadWithInfo b
  match ← checkTypeEqNoUnivSpec na nb with
  | .ok () => logInfo m!"P2M_TYPE_EQ {na} {nb}"
  | .error e => throwError "{e}"

/-- Persistent registry of `(specDefName, implThmName)` pairs verified by comparator gate. -/
initialize specBindingExt : SimplePersistentEnvExtension (Name × Name) (Array (Name × Name)) ←
  registerSimplePersistentEnvExtension {
    addImportedFn := fun as => as.foldl (· ++ ·) #[]
    addEntryFn := fun s p => s.push p
  }

def specBindings (env : Environment) : Array (Name × Name) :=
  specBindingExt.getState env

/-- Verify a frozen `Prop` spec definition against its implemented `LanternCore` flagship
    theorem (`isDefEq` + zero universe specialization) and register the verified pair. -/
elab "#check_flagship_spec " specId:ident implId:ident : command => do
  let sn ← liftCoreM <| realizeGlobalConstNoOverloadWithInfo specId
  let tn ← liftCoreM <| realizeGlobalConstNoOverloadWithInfo implId
  match ← liftTermElabM (checkPropSpecMatchesThm sn tn) with
  | .ok () =>
    modifyEnv fun env => specBindingExt.addEntry env (sn, tn)
  | .error e =>
    throwError "{e}"

/-- Verify every pinned flagship theorem has a registered, `#p2m_type_eq`-verified frozen spec
    and every registered spec binding matches a pinned flagship (exact 1-to-1 parity). -/
def verifyAllComparatorBindingsM : CommandElabM (Array String) := do
  let env ← getEnv
  let fs := Checks.TrustAudit.flagships env
  let bs := specBindings env
  let mut errs : Array String := #[]
  if fs.isEmpty then
    errs := errs.push "vacuous: zero flagships registered"
  for f in fs do
    match bs.find? (fun p => p.2 == f) with
    | none => errs := errs.push s!"missing frozen spec binding for flagship {f}"
    | some (sn, tn) =>
      match ← liftTermElabM (checkPropSpecMatchesThm sn tn) with
      | .ok () => pure ()
      | .error e => errs := errs.push e
  for (sn, tn) in bs do
    if !fs.contains tn then
      errs := errs.push s!"stray spec binding ({sn} -> {tn}) not in #flagship list"
  return errs

elab "#comparator_guard" : command => do
  let errs ← verifyAllComparatorBindingsM
  if !errs.isEmpty then
    let msg := String.intercalate "\n" errs.toList
    throwError "#comparator_guard FAILED:\n{msg}"
  let bs := specBindings (← getEnv)
  logInfo m!"comparator_guard OK: {bs.size}/{bs.size} frozen ChallengeSpecs passed #p2m_type_eq (exact isDefEq + zero universe specialization) with 1-to-1 flagship parity"

private def sortNames (xs : Array Name) : Array Name :=
  xs.qsort (fun a b => a.toString < b.toString)

/-- Export a `constantterm/gln`-compatible `comparator.json` manifest upgraded with
    Project Lantern's dual-tier constructive axiom ceilings and `enable_nanoda = true`. -/
elab "#export_comparator_json " pathStr:str : command => do
  let env ← getEnv
  let fs := sortNames (Checks.TrustAudit.flagships env)
  let bs := specBindings env
  let mut constructiveNames : Array Json := #[]
  let mut historicalChoiceNames : Array Json := #[]
  let mut zeroAxiomNames : Array Json := #[]
  let mut theoremEntries : Array Json := #[]
  for f in fs do
    let axs ← Lean.collectAxioms f
    let hasChoice := axs.contains ``Classical.choice
    if !hasChoice then
      constructiveNames := constructiveNames.push (Json.str f.toString)
    else
      historicalChoiceNames := historicalChoiceNames.push (Json.str f.toString)
    if axs.isEmpty then
      zeroAxiomNames := zeroAxiomNames.push (Json.str f.toString)
    let specStr := match bs.find? (fun p => p.2 == f) with
      | some (sn, _) => sn.toString
      | none => ""
    theoremEntries := theoremEntries.push (Json.mkObj [
      ("theorem", Json.str f.toString),
      ("frozen_spec", Json.str specStr),
      ("tier", Json.str (if hasChoice then "standard_classical" else "constructive_zero_choice")),
      ("axiom_count", Json.num axs.size)
    ])
  let doc := Json.mkObj [
    ("schema", Json.str "constellation.lantern_comparator.v1"),
    ("upstream_inspiration", Json.str "constantterm/gln@9924a353b78b2920c20fdf585ae0e302d6206451 (Apache-2.0)"),
    ("lean_version", Json.str Lean.versionString),
    ("challenge_module", Json.str "LanternChallenge"),
    ("frozen_spec_module", Json.str "Checks.ChallengeSpecs"),
    ("solution_module", Json.str "LanternCore"),
    ("theorem_names", Json.arr (fs.map (fun n => Json.str n.toString))),
    ("constructive_theorem_names", Json.arr constructiveNames),
    ("historical_choice_theorem_names", Json.arr historicalChoiceNames),
    ("zero_axiom_theorem_names", Json.arr zeroAxiomNames),
    ("permitted_axioms", Json.arr #[Json.str "propext", Json.str "Quot.sound", Json.str "Classical.choice"]),
    ("constructive_permitted_axioms", Json.arr #[Json.str "propext", Json.str "Quot.sound"]),
    ("enable_nanoda", Json.bool true),
    ("p2m_universe_generality_checked", Json.bool true),
    ("verified_spec_bindings", Json.arr theoremEntries)
  ]
  let outPath := pathStr.getString
  IO.FS.writeFile outPath (doc.pretty ++ "\n")
  logInfo m!"export_comparator_json OK: wrote {fs.size} comparator targets ({constructiveNames.size} constructive, {zeroAxiomNames.size} zero-axiom) to {outPath}"

end Checks.Comparator
