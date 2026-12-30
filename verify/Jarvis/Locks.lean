/-! Khóa trong `lanes.py`. Thứ tự lấy: khóa cửa sổ (0), rồi khóa hộp thoại hỏi (1).
Khóa mở ứng dụng được lấy một mình. Vì mọi làn theo cùng thứ tự nên không thể khóa chết. -/
namespace Jarvis.Locks

structure World (Lane Lock : Type) where
  holds : Lane → Lock → Prop
  wants : Lane → Lock → Prop
  rank : Lock → Nat

variable {Lane Lock : Type}

/-- Khóa đang chờ luôn đứng sau mọi khóa đang giữ. -/
def Ordered (w : World Lane Lock) : Prop :=
  ∀ lane held wanted, w.holds lane held → w.wants lane wanted → w.rank held < w.rank wanted

/-- Làn `a` chờ một khóa mà làn `b` đang giữ, và `b` cũng đang chờ. -/
def Blocks (w : World Lane Lock) (a b : Lane) : Prop :=
  ∃ lock, w.wants a lock ∧ w.holds b lock ∧ ∃ next, w.wants b next

theorem chain_rank {w : World Lane Lock} (o : Ordered w) {a b : Lane} (h : Relation.TransGen (Blocks w) a b) :
    ∃ x, w.wants a x ∧ ∀ y, w.wants b y → w.rank x < w.rank y := by
  induction h with
  | single h =>
    obtain ⟨x, wa, hb, _⟩ := h
    exact ⟨x, wa, fun y wy => o _ _ _ hb wy⟩
  | tail _ h ih =>
    obtain ⟨x, wa, rest⟩ := ih
    obtain ⟨z, wz, hz, _⟩ := h
    exact ⟨x, wa, fun y wy => Nat.lt_trans (rest z wz) (o _ _ _ hz wy)⟩

/-- Với bao nhiêu làn cũng vậy: không có vòng chờ nhau. -/
theorem no_deadlock {w : World Lane Lock} (o : Ordered w) (a : Lane) : ¬ Relation.TransGen (Blocks w) a a := by
  intro h
  obtain ⟨x, wx, rest⟩ := chain_rank o h
  exact Nat.lt_irrefl _ (rest x wx)

end Jarvis.Locks
