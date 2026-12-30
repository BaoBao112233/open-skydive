/-! `toolproto.TextStream`: chữ của AI hiện ra ngay, nhưng thẻ gọi công cụ không bao giờ lọt ra màn hình. -/
namespace Jarvis.Stream

set_option linter.unusedSectionVars false

variable {α : Type} [DecidableEq α]

/-- Từ đây trở đi là một thẻ, hoặc có thể thành thẻ khi có thêm chữ. -/
def Danger (tag s : List α) : Prop := tag <+: s ∨ s <+: tag

instance (tag s : List α) : Decidable (Danger tag s) := inferInstanceAs (Decidable (_ ∨ _))

/-- (phần cho hiện, phần giữ lại). -/
def cut (tag : List α) : List α → List α × List α
  | [] => ([], [])
  | x :: xs =>
    if Danger tag (x :: xs) then ([], x :: xs)
    else (x :: (cut tag xs).1, (cut tag xs).2)

/-- Trạng thái là (đã hiện, đang giữ). -/
def feed (tag : List α) (st : List α × List α) (chunk : List α) : List α × List α :=
  (st.1 ++ (cut tag (st.2 ++ chunk)).1, (cut tag (st.2 ++ chunk)).2)

def run (tag : List α) (chunks : List (List α)) : List α × List α :=
  chunks.foldl (feed tag) ([], [])

theorem danger_of_append {tag s t : List α} (h : Danger tag (s ++ t)) : Danger tag s := by
  rcases h with h | h
  · exact List.prefix_or_prefix_of_prefix h (List.prefix_append s t)
  · exact Or.inr ((List.prefix_append s t).trans h)

theorem cut_append (tag b c : List α) :
    cut tag (b ++ c) = ((cut tag b).1 ++ (cut tag ((cut tag b).2 ++ c)).1, (cut tag ((cut tag b).2 ++ c)).2) := by
  induction b with
  | nil => simp [cut]
  | cons x xs ih =>
    by_cases h : Danger tag (x :: xs)
    · simp [cut, h]
    · have h' : ¬ Danger tag (x :: (xs ++ c)) := fun d => h (danger_of_append (s := x :: xs) (t := c) d)
      simp [cut, h, h', ih]

theorem foldl_feed (tag : List α) (chunks : List (List α)) (b : List α) :
    chunks.foldl (feed tag) (cut tag b) = cut tag (b ++ chunks.flatten) := by
  induction chunks generalizing b with
  | nil => simp
  | cons c cs ih =>
    have : feed tag (cut tag b) c = cut tag (b ++ c) := (cut_append tag b c).symm
    simp [this, ih, List.append_assoc]

/-- Mạng chia câu trả lời thành mẩu kiểu gì thì kết quả cũng y hệt nhận một lần. -/
theorem run_eq_cut (tag : List α) (chunks : List (List α)) : run tag chunks = cut tag chunks.flatten := by
  have := foldl_feed tag chunks []
  simpa [run, cut] using this

/-- Không mất và không thêm chữ nào. -/
theorem cut_conserves (tag s : List α) : (cut tag s).1 ++ (cut tag s).2 = s := by
  induction s with
  | nil => simp [cut]
  | cons x xs ih => by_cases h : Danger tag (x :: xs) <;> simp [cut, h, ih]

theorem run_conserves (tag : List α) (chunks : List (List α)) :
    (run tag chunks).1 ++ (run tag chunks).2 = chunks.flatten := by
  rw [run_eq_cut]; exact cut_conserves ..

/-- Mọi thẻ trong câu trả lời đều bắt đầu sau phần đã hiện: không một ký tự nào của thẻ bị lộ. -/
theorem no_leak (tag pre suf : List α) :
    (cut tag (pre ++ tag ++ suf)).1.length ≤ pre.length := by
  induction pre with
  | nil =>
    cases hs : ([] ++ tag ++ suf) with
    | nil => simp [cut]
    | cons x xs =>
      have : Danger tag (x :: xs) := Or.inl ⟨suf, by simpa using hs⟩
      simp [cut, this]
  | cons x xs ih =>
    by_cases h : Danger tag (x :: xs ++ tag ++ suf)
    · have h' : Danger tag (x :: (xs ++ (tag ++ suf))) := by simpa [List.append_assoc] using h
      simp [cut, h']
    · have h' : ¬ Danger tag (x :: (xs ++ (tag ++ suf))) := by simpa [List.append_assoc] using h
      simpa [cut, h', List.append_assoc] using ih

/-- Phần giữ lại luôn có lý do: hoặc là thẻ thật, hoặc là đầu một thẻ. Chữ thường không bị kẹt. -/
theorem held_is_danger (tag s : List α) (h : (cut tag s).2 ≠ []) : Danger tag (cut tag s).2 := by
  induction s with
  | nil => simp [cut] at h
  | cons x xs ih =>
    by_cases d : Danger tag (x :: xs)
    · simp [cut, d]
    · simp only [cut, d, ite_false] at h ⊢
      exact ih h

end Jarvis.Stream
