/-! Tệp đính kèm trong ô chat (`main.ts`): đọc tệp chạy nền, xen kẽ với bỏ tệp, gửi lỗi và đổi cuộc trò chuyện. -/
namespace Jarvis.Attach

structure File where
  images : Nat
  text : Nat
deriving DecidableEq, Repr

structure Limits where
  files : Nat
  images : Nat
  text : Nat

def images (fs : List File) : Nat := (fs.map File.images).sum
def text (fs : List File) : Nat := (fs.map File.text).sum

def Fits (l : Limits) (fs : List File) : Prop :=
  fs.length ≤ l.files ∧ images fs ≤ l.images ∧ text fs ≤ l.text

instance (l : Limits) (fs : List File) : Decidable (Fits l fs) := inferInstanceAs (Decidable (_ ∧ _ ∧ _))

structure State where
  files : List File
  epoch : Nat
deriving DecidableEq

inductive Event
  /-- Đọc xong một tệp; `since` là số hiệu lúc bắt đầu đọc. -/
  | finish (f : File) (since : Nat)
  | remove (i : Nat)
  /-- Gửi tin hoặc đổi cuộc trò chuyện. -/
  | clear
  /-- Gửi lỗi: trả lại các tệp đã gắn trước đó. -/
  | restore (fs : List File)

def step (l : Limits) (s : State) : Event → State
  | .finish f since =>
    if since = s.epoch ∧ Fits l (s.files ++ [f]) then { s with files := s.files ++ [f] } else s
  | .remove i => { s with files := s.files.eraseIdx i }
  | .clear => { files := [], epoch := s.epoch + 1 }
  | .restore fs => if s.files = [] ∧ Fits l fs then { s with files := fs } else s

theorem sum_eraseIdx_le (l : List Nat) (i : Nat) : (l.eraseIdx i).sum ≤ l.sum := by
  induction l generalizing i with
  | nil => simp
  | cons x xs ih =>
    cases i with
    | zero => simp
    | succ i => have := ih i; simp only [List.eraseIdx_cons_succ, List.sum_cons]; omega

theorem map_eraseIdx' (g : File → Nat) (fs : List File) (i : Nat) :
    (fs.eraseIdx i).map g = (fs.map g).eraseIdx i := by
  induction fs generalizing i with
  | nil => simp
  | cons x xs ih => cases i <;> simp [ih]

theorem fits_eraseIdx (l : Limits) (fs : List File) (i : Nat) (h : Fits l fs) : Fits l (fs.eraseIdx i) := by
  obtain ⟨a, b, c⟩ := h
  refine ⟨Nat.le_trans (List.length_eraseIdx_le fs i) a, ?_, ?_⟩
  · unfold images at *; rw [map_eraseIdx']; exact Nat.le_trans (sum_eraseIdx_le _ _) b
  · unfold text at *; rw [map_eraseIdx']; exact Nat.le_trans (sum_eraseIdx_le _ _) c

theorem step_fits (l : Limits) (s : State) (e : Event) (h : Fits l s.files) : Fits l (step l s e).files := by
  cases e with
  | finish f since => simp only [step]; split <;> simp_all
  | remove i => exact fits_eraseIdx l s.files i h
  | clear => simp [step, Fits, images, text]
  | restore fs => simp only [step]; split <;> simp_all

/-- Người dùng làm gì, theo thứ tự nào, thì tin nhắn cũng không vượt giới hạn. -/
theorem always_fits (l : Limits) (es : List Event) (s : State) (h : Fits l s.files) :
    Fits l (es.foldl (step l) s).files := by
  induction es generalizing s with
  | nil => exact h
  | cons e es ih => exact ih _ (step_fits l s e h)

/-- Bỏ một tệp không làm mất tệp khác đang đọc dở. -/
theorem remove_keeps_reading (l : Limits) (s : State) (i : Nat) : (step l s (.remove i)).epoch = s.epoch := rfl

theorem epoch_mono (l : Limits) (s : State) (e : Event) : s.epoch ≤ (step l s e).epoch := by
  cases e <;> simp only [step] <;> (try split) <;> simp

theorem epoch_mono_all (l : Limits) (es : List Event) (s : State) : s.epoch ≤ (es.foldl (step l) s).epoch := by
  induction es generalizing s with
  | nil => simp
  | cons e es ih => exact Nat.le_trans (epoch_mono l s e) (ih _)

/-- Tệp chọn ở cuộc trò chuyện cũ không bao giờ rơi vào cuộc trò chuyện mới, dù đọc xong muộn đến đâu. -/
theorem late_file_ignored (l : Limits) (s : State) (es : List Event) (f : File) :
    let later := es.foldl (step l) (step l s .clear)
    step l later (.finish f s.epoch) = later := by
  intro later
  have h : s.epoch + 1 ≤ later.epoch := epoch_mono_all l es (step l s .clear)
  have : s.epoch ≠ later.epoch := by omega
  simp [step, this]

/-! Mã trước khi sửa, để ghi lại vì sao nó sai. -/

/-- Bỏ tệp cuối cùng cũng tăng số hiệu; đọc xong thì không kiểm tra lại giới hạn. -/
def oldStep (l : Limits) (s : State) : Event → State
  | .finish f since => if since = s.epoch then { s with files := s.files ++ [f] } else s
  | .remove i =>
    let rest := s.files.eraseIdx i
    { files := rest, epoch := if rest = [] then s.epoch + 1 else s.epoch }
  | .clear => { files := [], epoch := s.epoch + 1 }
  | .restore fs => if s.files = [] then { s with files := fs } else s

def limits : Limits := ⟨10, 10, 100000⟩

/-- Lỗi cũ 1: bỏ tệp A trong lúc đang đọc tệp B thì B biến mất. -/
theorem old_loses_file :
    ([Event.remove 0, .finish ⟨0, 5⟩ 0].foldl (oldStep limits) ⟨[⟨1, 0⟩], 0⟩).files = [] := by decide

theorem new_keeps_file :
    ([Event.remove 0, .finish ⟨0, 5⟩ 0].foldl (step limits) ⟨[⟨1, 0⟩], 0⟩).files = [⟨0, 5⟩] := by decide

/-- Lỗi cũ 2: gửi lỗi trong lúc đang đọc thêm tệp thì thành 11 tệp. -/
theorem old_exceeds_limit :
    ¬ Fits limits ([Event.restore (List.replicate 10 ⟨0, 1⟩), .finish ⟨0, 1⟩ 0].foldl (oldStep limits) ⟨[], 0⟩).files := by
  decide

end Jarvis.Attach
