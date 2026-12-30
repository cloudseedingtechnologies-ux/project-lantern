import Std
namespace SixStars
/- Reals in the report. These lemmas use built-in exact Rat arithmetic. A tail
   is a list of (projection difference, remaining credit, sign bit) triples. -/
abbrev Pair := Rat × Rat
def signed (s : Bool) (x : Rat) := if s then x else -x
def val : List (Pair × Bool) → Rat
 | [] => 0
 | ((d,_),s)::xs => signed s d + val xs
def credit : List (Pair × Bool) → Rat
 | [] => 0
 | ((_,c),s)::xs => signed s c + credit xs
def tax (l : Rat) : List (Pair × Bool) → Rat
 | [] => 0
 | ((d,c),_)::xs => max (d - l*c) (l*c - d) + tax l xs

theorem conditioned (xs : List (Pair × Bool)) (l : Rat) :
    val xs ≤ l * credit xs + tax l xs := by
  induction xs with
  | nil => simp [credit,val,tax] <;> grind
  | cons x xs ih =>
    rcases x with ⟨⟨d,c⟩,s⟩
    cases s <;> simp [credit,val,tax,signed] <;> grind

theorem interval (l a b r : Rat) (ha : a ≤ r) (hb : r ≤ b) :
    l*r ≤ max (l*a) (l*b) := by
  by_cases h : 0 ≤ l
  · have step := Rat.mul_le_mul_of_nonneg_left hb h
    grind
  · have step := Rat.mul_le_mul_of_nonneg_left ha (show 0 ≤ -l by grind)
    grind

theorem band (xs : List (Pair × Bool)) (l a b : Rat)
    (ha : a ≤ credit xs) (hb : credit xs ≤ b) :
    val xs ≤ max (l*a) (l*b) + tax l xs := by
  have first := conditioned xs l
  have second := interval l a b (credit xs) ha hb
  grind

theorem merge (xs : List (Pair × Bool)) (l a b p rep common : Rat)
    (ha : a ≤ credit xs) (hb : credit xs ≤ b)
    (safe : p + 2 * (max (l*a) (l*b) + tax l xs) ≤ rep) :
    p + 2*val xs + common ≤ rep + common := by
  have step := band xs l a b ha hb
  grind

def shift (a : Rat) : List (Pair × Bool) → List (Pair × Bool)
  | [] => []
  | ((u,c),s)::xs => ((u-c*a,c),s)::shift a xs

theorem commonComponent (xs : List (Pair × Bool)) (a : Rat) :
    val xs = val (shift a xs) + credit xs * a := by
  induction xs with
  | nil => simp [credit,val,shift] <;> grind
  | cons x xs ih =>
    rcases x with ⟨⟨u,c⟩,s⟩
    cases s <;> simp [val,shift,credit,signed] <;> grind

theorem commonSquare (x v q a : Rat) (hx : x = v+q*a) :
    x*x = v*v+2*q*a*v+q*q*(a*a) := by
  subst x
  grind

theorem keepBound (target old fresh : Rat)
    (h : target ≤ old) (k : target ≤ fresh) :
    target ≤ min old fresh ∧ min old fresh ≤ old := by grind

/- For one exact path and a chain of representative substitutions, the
   common suffix term is implicit. Propagate coverage through arbitrary depth. -/
inductive Tracks : Rat → Rat → Prop
  | start (p : Rat) : Tracks p p
  | step {p v w trueDelta repDelta : Rat} (prev : Tracks p v)
      (covered : v + trueDelta ≤ w + repDelta) :
      Tracks (p+trueDelta) (w+repDelta)
theorem invariant {p v : Rat} (h : Tracks p v) : p ≤ v := by
  induction h with
  | start => grind
  | step => grind

/- Optional graph certificate edge loss and local dominance. -/
theorem dominance (f r s : Rat) (bound : -r ≤ s) (big : r ≤ f) :
    -(f+s) ≤ f+s := by grind

theorem edgePacking (x y e w : Rat) (h0 : 0 ≤ w) (hx : w ≤ x)
    (hy : w ≤ y) (he : w ≤ e) (s t : Bool) :
    signed s x + signed t y - signed (s == t) e ≤ x+y+e-2*w := by
  cases s <;> cases t <;> simp [signed] <;> grind
end SixStars
#print axioms SixStars.conditioned
#print axioms SixStars.interval
#print axioms SixStars.band
#print axioms SixStars.merge
#print axioms SixStars.commonComponent
#print axioms SixStars.commonSquare
#print axioms SixStars.keepBound
#print axioms SixStars.invariant
#print axioms SixStars.dominance
#print axioms SixStars.edgePacking

