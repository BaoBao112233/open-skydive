/-! Tên cột Excel (`A`, `Z`, `AA`, ...) đổi sang số thứ tự. Chữ cái là 1..26. -/
namespace Jarvis.Sheet

def decode (l : List Nat) : Nat := l.foldl (fun sum d => sum * 26 + d) 0

def encode (n : Nat) : List Nat :=
  if _h : n = 0 then [] else encode ((n - 1) / 26) ++ [(n - 1) % 26 + 1]
termination_by n
decreasing_by omega

/-- Mọi cột đều đọc đúng, không giới hạn ở XFD. -/
theorem decode_encode (n : Nat) : decode (encode n) = n := by
  induction n using Nat.strongRecOn with
  | ind n ih =>
    unfold encode
    split
    · simp_all [decode]
    · rename_i h
      have := ih ((n - 1) / 26) (by omega)
      simp only [decode, List.foldl_append, List.foldl_cons, List.foldl_nil] at this ⊢
      omega

theorem encode_injective {m n : Nat} (h : encode m = encode n) : m = n := by
  rw [← decode_encode m, ← decode_encode n, h]

end Jarvis.Sheet
