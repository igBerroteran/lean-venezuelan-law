/-
  VeLaw.Basic — Core data structures and kernel-checkable predicates for
  Venezuelan law and Official Gazette structural integrity.

  Kernel-performance design (following lean-dutch-law):
    - Lookup indexes (`ArtTree`, `GTree`) are balanced binary search trees so
      every membership/date lookup runs in O(log n) steps inside the Lean 4
      kernel (`<= 13` steps for 7,247 gazettes), avoiding O(n) list scans.
    - Ordering/completeness checks recurse structurally over `List` in O(n).
    - Every theorem is proved purely by kernel reduction (`by decide`).
-/

namespace VeLaw

/-- An article of a consolidated Venezuelan statute (e.g., Constitution of 1999). -/
structure Article where
  num     : Nat
  title   : String
  chapter : String
  deriving Repr, DecidableEq

/-- Balanced BST of article numbers for O(log n) kernel lookups. -/
inductive ArtTree where
  | leaf
  | node (num : Nat) (left : ArtTree) (right : ArtTree)
  deriving Repr, DecidableEq

def ArtTree.contains : ArtTree → Nat → Bool
  | .leaf, _ => false
  | .node k l r, target =>
      if target == k then true
      else if target < k then l.contains target
      else r.contains target

def ArtTree.toListAux : ArtTree → List Nat → List Nat
  | .leaf, acc => acc
  | .node k l r, acc => l.toListAux (k :: r.toListAux acc)

def ArtTree.toList (t : ArtTree) : List Nat := t.toListAux []

/-- An internal cross-reference between two articles of the same instrument. -/
structure InternalRef where
  fromArt  : Nat
  target   : Nat
  resolved : Bool
  quote    : String
  deriving Repr, DecidableEq

def internalRefValid (idx : ArtTree) (r : InternalRef) : Bool :=
  idx.contains r.target == r.resolved

def allInternalRefsChecked (idx : ArtTree) (refs : List InternalRef) : Bool :=
  refs.all (internalRefValid idx)

def danglingInternalRefs (refs : List InternalRef) : List (Nat × Nat) :=
  refs.filterMap fun r => if r.resolved then none else some (r.fromArt, r.target)

/-- Verify a list of `Article`s has exact sequential numbers `1..expectedCount`. -/
def articlesCompleteAux : List Article → Nat → Nat → Bool
  | [], cur, limit => cur == limit + 1
  | a :: rest, cur, limit => a.num == cur && articlesCompleteAux rest (cur + 1) limit

def articlesComplete (articles : List Article) (expectedCount : Nat) : Bool :=
  articlesCompleteAux articles 1 expectedCount

def listEqNat : List Nat → List Nat → Bool
  | [], [] => true
  | a :: as, b :: bs => a == b && listEqNat as bs
  | _, _ => false

/-- Check that `ArtTree` contains the exact same numbers (in order) as `articles`. -/
def artTreeMatches (articles : List Article) (t : ArtTree) : Bool :=
  listEqNat (articles.map (·.num)) t.toList

/-! ### Official Gazette Index (1999–2026) — Public Metadata Only -/

inductive GazetteKind where
  | ordinaria
  | extraordinaria
  deriving Repr, DecidableEq

inductive RefRelation where
  | deroga
  | reforma
  | corrige
  | cita
  deriving Repr, DecidableEq

/-- Balanced BST mapping unique numeric Gazette issue -> earliest publication date (YYYY-MM-DD). -/
inductive GTree where
  | leaf
  | node (num : Nat) (date : String) (left : GTree) (right : GTree)
  deriving Repr, DecidableEq

def GTree.lookup : GTree → Nat → Option String
  | .leaf, _ => none
  | .node k d l r, target =>
      if target == k then some d
      else if target < k then l.lookup target
      else r.lookup target

def GTree.size : GTree → Nat
  | .leaf => 0
  | .node _ _ l r => 1 + l.size + r.size

def GTree.isBSTBounded : GTree → Option Nat → Option Nat → Bool
  | .leaf, _, _ => true
  | .node k _ l r, lo, hi =>
      (match lo with | none => true | some a => a < k) &&
      (match hi with | none => true | some b => k < b) &&
      l.isBSTBounded lo (some k) &&
      r.isBSTBounded (some k) hi

def GTree.isValidBST (t : GTree) : Bool :=
  t.isBSTBounded none none

/-- A consecutive block of unpublished extraordinary gazette numbers `[startNum..stopNum]`
    bounded by two consecutive published extraordinary issues `(prevNum, nextNum)`. -/
structure ExtraordinaryGap where
  prevNum  : Nat
  nextNum  : Nat
  startNum : Nat
  stopNum  : Nat
  deriving Repr, DecidableEq

/-- Check strictly increasing `List Nat` in O(n). -/
def sortedStrict : List Nat → Bool
  | a :: b :: rest => a < b && sortedStrict (b :: rest)
  | _              => true

/-- Compute the exact list of unpublished extraordinary gaps (`1 < b - a <= 60`)
    directly from a strictly sorted list of published extraordinary gazette numbers. -/
def computeGaps : List Nat → List ExtraordinaryGap
  | a :: b :: rest =>
      let tail := computeGaps (b :: rest)
      if 1 < b - a && b - a <= 60 then
        { prevNum := a, nextNum := b, startNum := a + 1, stopNum := b - 1 } :: tail
      else
        tail
  | _ => []

def totalMissingInGaps (gaps : List ExtraordinaryGap) : Nat :=
  gaps.foldl (fun acc g => acc + (g.stopNum - g.startNum + 1)) 0

/-- Balanced BST of unpublished extraordinary numbers for O(log n) kernel lookups. -/
inductive GapTree where
  | leaf
  | node (startNum : Nat) (stopNum : Nat) (left : GapTree) (right : GapTree)
  deriving Repr, DecidableEq

def GapTree.contains : GapTree → Nat → Bool
  | .leaf, _ => false
  | .node s e l r, n =>
      if n < s then l.contains n
      else if n > e then r.contains n
      else true

def GapTree.toListAux : GapTree → List (Nat × Nat) → List (Nat × Nat)
  | .leaf, acc => acc
  | .node s e l r, acc => l.toListAux ((s, e) :: r.toListAux acc)

def GapTree.matchesGaps (gaps : List ExtraordinaryGap) (t : GapTree) : Bool :=
  gaps.map (fun g => (g.startNum, g.stopNum)) == t.toListAux []

/-- Classification of a summary-level cross-reference between Gazette numbers. -/
inductive GazetteRefStatus where
  | resolved
  | futureDate
  | unpublishedExt
  | pre1999
  | missingSince1999
  deriving Repr, DecidableEq

structure GazetteRef where
  originNum  : Nat
  originDate : String
  targetNum  : Nat
  targetKind : GazetteKind
  relation   : RefRelation
  status     : GazetteRefStatus
  deriving Repr, DecidableEq

def minOrd1999 : Nat := 36615
def minExt1999 : Nat := 5290

def classifyGazetteRef
    (idx : GTree)
    (gapTree : GapTree)
    (originDate : String)
    (targetNum : Nat)
    (targetKind : GazetteKind) : GazetteRefStatus :=
  match idx.lookup targetNum with
  | some targetDate =>
      if originDate < targetDate then .futureDate else .resolved
  | none =>
      if gapTree.contains targetNum then .unpublishedExt
      else
        match targetKind with
        | .ordinaria      => if targetNum < minOrd1999 then .pre1999 else .missingSince1999
        | .extraordinaria => if targetNum < minExt1999 then .pre1999 else .missingSince1999

def gazetteRefValid (idx : GTree) (gapTree : GapTree) (r : GazetteRef) : Bool :=
  r.originNum != r.targetNum &&
  classifyGazetteRef idx gapTree r.originDate r.targetNum r.targetKind == r.status

def allGazetteRefsValid (idx : GTree) (gapTree : GapTree) (refs : List GazetteRef) : Bool :=
  idx.isValidBST && refs.all (gazetteRefValid idx gapTree)

def countByStatus (refs : List GazetteRef) (st : GazetteRefStatus) : Nat :=
  refs.foldl (fun acc r => if r.status == st then acc + 1 else acc) 0

def unpublishedTargets (refs : List GazetteRef) : List (Nat × Nat) :=
  refs.filterMap fun r =>
    if r.status == .unpublishedExt then some (r.originNum, r.targetNum) else none

def futureDateTargets (refs : List GazetteRef) : List (Nat × Nat) :=
  refs.filterMap fun r =>
    if r.status == .futureDate then some (r.originNum, r.targetNum) else none

end VeLaw
