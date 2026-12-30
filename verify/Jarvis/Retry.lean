/-! Khi nào được làm lại: gọi model (`chat.rs`) và giao lại việc cho agent (`manager.py`). -/
namespace Jarvis.Retry

/-- Gọi lại được khi lỗi cho phép, lần gọi này chưa in chữ nào và người dùng chưa dừng. -/
def retry (allowed emittedNow cancelled : Bool) : Bool := allowed && !emittedNow && !cancelled

/-- Lỗi cũ: tính cả chữ của các bước trước. -/
def oldRetry (allowed emittedBefore emittedNow cancelled : Bool) : Bool :=
  allowed && !(emittedBefore || emittedNow) && !cancelled

/-- Chữ không bao giờ bị in lặp, và đã dừng thì không gọi nữa. -/
theorem retry_safe : ∀ a e c, retry a e c = true → e = false ∧ c = false := by decide

/-- Bước trước đã in chữ thì mã cũ bỏ cuộc dù còn đường đi: đây là lỗi HTTP 404. -/
theorem old_gives_up : ∃ a b e c, retry a e c = true ∧ oldRetry a b e c = false :=
  ⟨true, true, false, false, by decide⟩

inductive Outcome
  | ok
  | refused
  | failed
deriving DecidableEq

/-- Một cửa sổ qua hai đợt. `ask` là quản lý có đòi làm lại không. Trả về số lần chạy. -/
def runs (first : Outcome) (ask : Bool) : Nat := if ask && first == .failed then 2 else 1

/-- Việc đã xong không bị làm lần hai; việc bị từ chối không bị thử cách khác. -/
theorem once : ∀ ask, runs .ok ask = 1 ∧ runs .refused ask = 1 := by decide

theorem at_most_twice (o : Outcome) (ask : Bool) : runs o ask ≤ 2 := by
  cases o <;> cases ask <;> decide

end Jarvis.Retry
