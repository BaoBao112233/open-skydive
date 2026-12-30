/-! Cắt chữ dài (`files.ts`) và giới hạn dung lượng ở phía Rust (`check_files`). -/
namespace Jarvis.Text

/-- Đơn vị UTF-16: ký tự thường, hoặc nửa đầu và nửa sau của một ký tự như 😀. -/
inductive CodeUnit
  | one (c : Nat)
  | high (c : Nat)
  | low (c : Nat)
deriving DecidableEq, Repr

/-- `true` là ký tự cần hai đơn vị. -/
abbrev Symbol := Bool × Nat

def encode1 : Symbol → List CodeUnit
  | (false, c) => [.one c]
  | (true, c) => [.high c, .low c]

def encode (s : List Symbol) : List CodeUnit := s.flatMap encode1

/-- Bỏ nửa đầu ký tự bị cắt rời ở cuối. -/
def trim : List CodeUnit → List CodeUnit
  | [] => []
  | [.high _] => []
  | x :: xs => x :: trim xs

def truncate (n : Nat) (u : List CodeUnit) : List CodeUnit := trim (u.take n)

theorem trim_cons_one (c : Nat) (u : List CodeUnit) : trim (.one c :: u) = .one c :: trim u := by
  cases u <;> simp [trim]

theorem trim_cons_low (c : Nat) (u : List CodeUnit) : trim (.low c :: u) = .low c :: trim u := by
  cases u <;> simp [trim]

/-- Kết quả cắt luôn là một đoạn đầu nguyên vẹn, không bao giờ còn nửa ký tự. -/
theorem truncate_whole (s : List Symbol) (n : Nat) : ∃ k, truncate n (encode s) = encode (s.take k) := by
  induction s generalizing n with
  | nil => exact ⟨0, by simp [truncate, encode, trim]⟩
  | cons x xs ih =>
    obtain ⟨wide, c⟩ := x
    cases wide with
    | false =>
      cases n with
      | zero => exact ⟨0, by simp [truncate, encode, trim]⟩
      | succ n =>
        obtain ⟨k, hk⟩ := ih n
        refine ⟨k + 1, ?_⟩
        simp only [truncate, encode, encode1, List.flatMap_cons, List.cons_append, List.nil_append,
          List.take_succ_cons, trim_cons_one] at hk ⊢
        rw [hk]
    | true =>
      match n with
      | 0 => exact ⟨0, by simp [truncate, encode, trim]⟩
      | 1 => exact ⟨0, by simp [truncate, encode, encode1, trim]⟩
      | n + 2 =>
        obtain ⟨k, hk⟩ := ih n
        refine ⟨k + 1, ?_⟩
        simp only [truncate, encode, encode1, List.flatMap_cons, List.cons_append, List.nil_append,
          List.take_succ_cons] at hk ⊢
        rw [show trim (CodeUnit.high c :: CodeUnit.low c :: List.take n (List.flatMap encode1 xs))
          = CodeUnit.high c :: trim (CodeUnit.low c :: List.take n (List.flatMap encode1 xs)) from by simp [trim],
          trim_cons_low, hk]

theorem trim_length (u : List CodeUnit) : (trim u).length ≤ u.length := by
  fun_induction trim u <;> simp_all <;> omega

theorem truncate_length (n : Nat) (u : List CodeUnit) : (truncate n u).length ≤ n :=
  Nat.le_trans (trim_length _) (by simp; omega)

/-- Số đơn vị UTF-16 của một ký tự. -/
def utf16Size (c : Char) : Nat := if c.val ≤ 0xFFFF then 1 else 2

theorem utf8_le (c : Char) : c.utf8Size ≤ 3 * utf16Size c := by
  unfold Char.utf8Size utf16Size
  dsimp only
  repeat' split
  all_goals first
    | omega
    | (exfalso; rename_i a b; exact absurd b a)
    | (exfalso; rename_i a b; exact absurd a b)
    | (exfalso; simp_all)

theorem utf8_le_all (s : List Char) : (s.map Char.utf8Size).sum ≤ 3 * (s.map utf16Size).sum := by
  induction s with
  | nil => simp
  | cons c cs ih => have := utf8_le c; simp only [List.map_cons, List.sum_cons]; omega

/-- Chữ mà giao diện cho qua (100.000 đơn vị) thì phía Rust (400.000 byte) không bao giờ từ chối. -/
theorem accepted_by_rust (s : List Char) (h : (s.map utf16Size).sum ≤ 100000) :
    (s.map Char.utf8Size).sum ≤ 400000 := by
  have := utf8_le_all s; omega

end Jarvis.Text
