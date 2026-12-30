/-! `macros.key`: khóa để tìm lại macro đã học. Hai việc khác nhau phải có khóa khác nhau. -/
namespace Jarvis.Keys

variable {α : Type}

def join (sep : α) (a b c : List α) : List α := a ++ sep :: (b ++ sep :: c)

theorem split_unique {sep : α} {a a' b b' : List α} (h : a ++ sep :: b = a' ++ sep :: b')
    (ha : sep ∉ a) (ha' : sep ∉ a') : a = a' ∧ b = b' := by
  induction a generalizing a' with
  | nil =>
    cases a' with
    | nil => simpa using h
    | cons y ys => simp at h ha'; exact absurd h.1 ha'.1
  | cons x xs ih =>
    cases a' with
    | nil => simp at h ha; exact absurd h.1.symm ha.1
    | cons y ys =>
      simp only [List.cons_append, List.cons.injEq] at h
      simp only [List.mem_cons, not_or] at ha ha'
      obtain ⟨p, q⟩ := ih h.2 ha.2 ha'.2
      exact ⟨by rw [h.1, p], q⟩

/-- Trùng chuỗi trước khi băm thì đúng là cùng ứng dụng, cùng loại cửa sổ, cùng câu lệnh. -/
theorem join_injective {sep : α} {a b c a' b' c' : List α} (h : join sep a b c = join sep a' b' c')
    (ha : sep ∉ a) (ha' : sep ∉ a') (hb : sep ∉ b) (hb' : sep ∉ b') : a = a' ∧ b = b' ∧ c = c' := by
  obtain ⟨p, q⟩ := split_unique h ha ha'
  obtain ⟨r, s⟩ := split_unique q hb hb'
  exact ⟨p, r, s⟩

/-- Lỗi cũ: đổi sang chữ thường trước khi băm làm "ABC" và "abc" chung một macro. -/
theorem lowercase_collides : ∃ a b : List Char, a ≠ b ∧ a.map Char.toLower = b.map Char.toLower :=
  ⟨['A'], ['a'], by decide, by decide⟩

end Jarvis.Keys
