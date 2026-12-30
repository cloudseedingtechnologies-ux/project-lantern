import Lean
import Lean.Data.Json
import Lean.Util.CollectAxioms
import Checks.Roots
import Checks.TrustAudit
import Checks.Hypotheses
import Checks.CorePath
import Checks.Comparator

/-!
# Checks.ExportGraph — Compiler-Verified Formal Evidence Graph Exporter for Evidence Engine v2.1

Bridge between Lean 4's kernel and Constellation's Evidence Engine v2.1:
Emits a deterministic, canonical JSON file at compile time (`lake build`) recording, for
EVERY pinned `#flagship` theorem:
  - exact qualified name and owning module,
  - exact kernel-collected axiom footprint (`CollectAxioms.collect`),
  - exact `whnfR`-normalized binder hypotheses & bundled-struct `Prop` fields,
  - direct project-owned dependencies (`uses_project_decls`, feeding automatic shared-assumption
    discovery in Evidence Engine v2.1 without fragile regex scraping!),
  - overall build-gate pass status (`roots_guard`, `no_project_axioms`, `axiom_scan_constructive`,
    `trust_escape_scan`, `core_path_guard`).
-/

namespace Checks.ExportGraph

open Lean Meta Elab Command

def sortNames (xs : Array Name) : Array Name :=
  xs.qsort (fun a b => a.toString < b.toString)

def dedupSortedNames (xs : Array Name) : Array Name := Id.run do
  let s := sortNames xs
  let mut out : Array Name := #[]
  for n in s do
    if out.isEmpty || out.back! != n then
      out := out.push n
  return out

elab "#export_formal_graph " pathStr:str : command => do
  let env ← getEnv
  let fs := sortNames (Checks.TrustAudit.flagships env)
  let bs := Checks.Comparator.specBindings env
  let mut thmObjs : Array Json := #[]
  for f in fs do
    let modName := match env.getModuleIdxFor? f with
      | some idx => env.header.moduleNames[idx]!.toString
      | none => "<current>"
    let axs ← Lean.collectAxioms f
    let axNames := dedupSortedNames axs
    let heads ← liftTermElabM <| Checks.Hypotheses.collectFlagshipHeads f
    let headNames := dedupSortedNames heads
    let mut usesProj : Array Name := #[]
    if let some ci := env.find? f then
      let used := ci.type.getUsedConstants ++ (ci.value?.map (·.getUsedConstants)).getD #[]
      for c in used do
        if c != f && Checks.TrustAudit.ownedByMathModule env c then
          usesProj := usesProj.push c
    let usesSorted := dedupSortedNames usesProj
    let (specStr, p2mOk) ← match bs.find? (fun p => p.2 == f) with
      | none => pure ("", false)
      | some (sn, tn) =>
        match ← liftTermElabM (Checks.Comparator.checkPropSpecMatchesThm sn tn) with
        | .ok () => pure (sn.toString, true)
        | .error _ => pure (sn.toString, false)
    let obj := Json.mkObj [
      ("name", Json.str f.toString),
      ("module", Json.str modName),
      ("frozen_spec", Json.str specStr),
      ("p2m_type_eq_verified", Json.bool p2mOk),
      ("axioms", Json.arr (axNames.map (fun n => Json.str n.toString))),
      ("uses_classical_choice", Json.bool (axNames.contains ``Classical.choice)),
      ("uses_sorryAx", Json.bool (axNames.contains ``sorryAx)),
      ("binder_heads_whnfR", Json.arr (headNames.map (fun n => Json.str n.toString))),
      ("uses_project_decls", Json.arr (usesSorted.map (fun n => Json.str n.toString)))
    ]
    thmObjs := thmObjs.push obj

  let badDeps := Checks.Roots.forbiddenDepsReached env
  let badAx := Checks.TrustAudit.projectAxiomDecls env
  let badStandard ← Checks.TrustAudit.mathAxiomViolationsM Checks.TrustAudit.standardAllowedAxioms none
  let badConstructive ← Checks.TrustAudit.mathAxiomViolationsM Checks.TrustAudit.constructiveAllowedAxioms (some Checks.TrustAudit.constructiveModules)
  let badEscapes := Checks.TrustAudit.trustEscapeViolations env
  let badCore := Checks.CorePath.corePathViolations env Checks.CorePath.headlineModules
  let badComp ← Checks.Comparator.verifyAllComparatorBindingsM
  let parityOk := !fs.isEmpty && bs.size == fs.size && badComp.isEmpty

  let root := Json.mkObj [
    ("schema", Json.str "constellation.lean_checks_graph.v2"),
    ("lean_version", Json.str Lean.versionString),
    ("flagship_count", Json.num fs.size),
    ("gates", Json.mkObj [
      ("roots_guard_init_only_clean", Json.bool badDeps.isEmpty),
      ("no_project_axioms_clean", Json.bool badAx.isEmpty),
      ("axiom_scan_standard_clean", Json.bool badStandard.isEmpty),
      ("axiom_scan_constructive_modules_clean", Json.bool badConstructive.isEmpty),
      ("trust_escape_scan_clean", Json.bool badEscapes.isEmpty),
      ("core_path_guard_clean", Json.bool badCore.isEmpty),
      ("comparator_type_and_univ_clean", Json.bool badComp.isEmpty),
      ("challenge_spec_parity_clean", Json.bool parityOk)
    ]),
    ("flagships", Json.arr thmObjs)
  ]
  let outPath := pathStr.getString
  IO.FS.writeFile outPath (root.pretty ++ "\n")
  logInfo m!"export_formal_graph OK: wrote {fs.size} compiler-verified flagships to {outPath}"

end Checks.ExportGraph
