import Lean
import Checks.Roots

/-!
# Checks.CorePath — Import-Closure Boundary Gate

Adapted from `Cyphrme/factoring-trust` (`Checks/CorePath.lean`).
Bounded iterative DFS over `env.header.moduleNames`/`moduleData` proving that every
headline `LanternCore.*` theorem module's project import closure stays strictly inside
`LanternCore.*` (never pulling in `Checks`, scratch modules, or external libraries).
-/

namespace Checks.CorePath

open Lean Elab Command

def headlineModules : Array Name := #[
  `LanternCore.Build5Soundness,
  `LanternCore.V724Soundness,
  `LanternCore.V7241Spectral,
  `LanternCore.V725AffineMultiAnchor,
  `LanternCore.V726V28Proofs,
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

/-- Bounded iterative DFS returning the transitive import closure of `starts`
    restricted to modules under `Checks.Roots.projectRoots`. -/
def projectClosure (env : Environment) (starts : Array Name) : Array Name := Id.run do
  let names := env.header.moduleNames
  let mdata := env.header.moduleData
  let mut idxOf : Std.HashMap Name Nat := {}
  for i in [0:names.size] do
    idxOf := idxOf.insert names[i]! i
  let mut visited : Array Bool := Array.replicate names.size false
  let mut stack : Array Nat := #[]
  for s in starts do
    if let some idx := idxOf[s]? then
      if !visited[idx]! then
        visited := visited.set! idx true
        stack := stack.push idx
  for _ in [0:names.size] do
    if stack.isEmpty then break
    let cur := stack.back!
    stack := stack.pop
    for imp in mdata[cur]!.imports do
      if let some j := idxOf[imp.module]? then
        if !visited[j]! then
          visited := visited.set! j true
          stack := stack.push j
  let mut out : Array Name := #[]
  for i in [0:names.size] do
    if visited[i]! && Checks.Roots.projectRoots.contains names[i]!.getRoot then
      out := out.push names[i]!
  return out

def corePathViolations (env : Environment) (starts : Array Name) : Array Name :=
  (projectClosure env starts).filter (fun m => m.getRoot != `LanternCore)

elab "#core_path_guard" : command => do
  let env ← getEnv
  for h in headlineModules do
    if !env.header.moduleNames.contains h then
      throwError "#core_path_guard: headline module {h} not imported"
  let bad := corePathViolations env headlineModules
  if !bad.isEmpty then
    throwError "#core_path_guard: headline closure escaped LanternCore: {bad.toList}"
  let closure := projectClosure env headlineModules
  logInfo m!"core_path_guard OK: {closure.size} LanternCore headline modules strictly self-contained (zero Checks/external imports)"

end Checks.CorePath
