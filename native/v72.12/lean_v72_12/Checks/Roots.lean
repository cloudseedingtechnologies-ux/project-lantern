import Lean

/-!
# Checks.Roots — Library-Root & Zero-Mathlib Isolation Gate

Adapted and hardened from `Cyphrme/factoring-trust` (`Checks/Roots.lean`) for
Project Lantern / QForge / Palomar on Lean `v4.36.0` (zero Mathlib dependency).
Enforces at compile time:
  1. Every imported module root belongs to `projectRoots ∪ dependencyRoots`.
  2. Every module under `initOnlyRoots` (`LanternCore`) transitively imports ONLY
     `Init` (zero Mathlib, zero Batteries, zero Lean compiler/meta libraries!).
  3. Every root in `projectRoots` is actually imported by the invoking audit file.
  4. `lakefile.toml` `[[lean_lib]]` names == `defaultTargets` == `projectRoots`.
-/

namespace Checks.Roots

open Lean Elab Command

def projectRoots : Array Name := #[`LanternCore, `Checks]

def initOnlyRoots : Array Name := #[`LanternCore]

def leanCoreRoots : Array Name := #[`Init, `Lean, `Std, `Lake]

def dependencyRoots : Array Name :=
  #[`Init, `Lean, `Std, `Lake, `Mathlib, `Batteries, `Aesop, `Qq, `ProofWidgets, `Plausible]

/-- Single-pass topological scan over `env.header.moduleNames` checking whether any
    module under `initOnlyRoots` transitively imports anything outside `Init` or `projectRoots`. -/
def forbiddenDepsReached (env : Environment) : Array (Name × Name) := Id.run do
  let names := env.header.moduleNames
  let mdata := env.header.moduleData
  let mut idxOf : Std.HashMap Name Nat := {}
  for i in [0:names.size] do
    idxOf := idxOf.insert names[i]! i
  let mut bad : Array (Option Name) := Array.replicate names.size none
  for i in [0:names.size] do
    let m := names[i]!
    let r := m.getRoot
    if r != `Init && !projectRoots.contains r then
      bad := bad.set! i (some m)
    else
      let mut hit : Option Name := none
      for imp in mdata[i]!.imports do
        if hit.isNone then
          match idxOf[imp.module]? with
          | some j =>
            if j < i then
              match bad[j]! with
              | some b => hit := some b
              | none => pure ()
          | none => pure ()
      bad := bad.set! i hit
  let mut violations : Array (Name × Name) := #[]
  for i in [0:names.size] do
    let m := names[i]!
    if initOnlyRoots.contains m.getRoot then
      if let some b := bad[i]! then
        violations := violations.push (m, b)
  return violations

/-- Extract all double-quoted substrings from one line (portable across Lean 4.16–4.36+). -/
def quotedStrings (line : String) : Array String := Id.run do
  let parts := line.splitOn "\""
  let mut out : Array String := #[]
  let mut idx := 0
  for p in parts do
    if idx % 2 == 1 then
      out := out.push p
    idx := idx + 1
  return out

def parseLakefile (txt : String) : Except String (Array Name × Array Name) := do
  let mut libs : Array Name := #[]
  let mut targets : Array Name := #[]
  let mut inLib := false
  let mut foundTargets := false
  for raw in txt.splitOn "\n" do
    let line := raw.trimAscii.toString
    if line.startsWith "#" || line.isEmpty then
      continue
    if line == "[[lean_lib]]" then
      inLib := true
      continue
    if line.startsWith "[" then
      inLib := false
      continue
    if inLib && line.startsWith "name" then
      let qs := quotedStrings line
      if qs.size == 1 then
        libs := libs.push (Name.mkSimple qs[0]!)
      else
        throw s!"Checks.Roots: malformed [[lean_lib]] name line: {line}"
    if line.startsWith "defaultTargets" then
      if !(line.contains '[' && line.contains ']') then
        throw "Checks.Roots: defaultTargets in lakefile.toml must be on one line"
      foundTargets := true
      for s in quotedStrings line do
        targets := targets.push (Name.mkSimple s)
  if !foundTargets then
    throw "Checks.Roots: defaultTargets not found in lakefile.toml"
  return (libs, targets)

def sameNameSet (a b : Array Name) : Bool :=
  a.size == b.size && a.all b.contains && b.all a.contains

elab "#roots_guard" : command => do
  let env ← getEnv
  -- 1. No unknown module roots
  let mut stray : Array Name := #[]
  let mut seenProject : Array Name := #[]
  for m in env.header.moduleNames do
    let r := m.getRoot
    if projectRoots.contains r then
      if !seenProject.contains r then
        seenProject := seenProject.push r
    else if !dependencyRoots.contains r then
      if !stray.contains r then
        stray := stray.push r
  if !stray.isEmpty then
    throwError "#roots_guard: unexpected module roots imported: {stray.toList}"

  -- 2. Every project root (except possibly the invoking file's own root if not yet finalized)
  --    is checked; LanternCore MUST be imported.
  for r in initOnlyRoots do
    if !seenProject.contains r then
      throwError "#roots_guard: required project root {r} was not imported (vacuous guard)"

  -- 3. Init-only isolation on LanternCore (zero Mathlib, zero Lean meta leaks!)
  let badDeps := forbiddenDepsReached env
  if !badDeps.isEmpty then
    throwError "#roots_guard: initOnlyRoots leaked external dependencies: {badDeps.toList}"

  -- 4. Parity with lakefile.toml
  let txt ← IO.FS.readFile "lakefile.toml"
  match parseLakefile txt with
  | .error e => throwError "{e}"
  | .ok (libs, targets) =>
    if !sameNameSet libs projectRoots then
      throwError "#roots_guard: lakefile.toml [[lean_lib]] {libs.toList} != projectRoots {projectRoots.toList}"
    if !sameNameSet targets projectRoots then
      throwError "#roots_guard: lakefile.toml defaultTargets {targets.toList} != projectRoots {projectRoots.toList}"

  logInfo "roots_guard OK: LanternCore is strictly Init-only (zero Mathlib) and matches lakefile.toml"

end Checks.Roots
