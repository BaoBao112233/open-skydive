/-! `gateway.drop_old_images`: chỉ ảnh của `k` tin nhắn mới nhất được giữ. Danh sách xếp mới trước. -/
namespace Jarvis.Images

inductive Part
  | image (id : Nat)
  | text (id : Nat)
  | note
deriving DecidableEq, Repr

abbrev Msg := List Part

def Part.isImage : Part → Bool
  | .image _ => true
  | _ => false

def hasImage (m : Msg) : Bool := m.any Part.isImage

def strip (m : Msg) : Msg := m.map fun p => if p.isImage then .note else p

def keep : Nat → List Msg → List Msg
  | _, [] => []
  | k, m :: ms =>
    if hasImage m then
      match k with
      | 0 => strip m :: keep 0 ms
      | k + 1 => m :: keep k ms
    else m :: keep k ms

theorem strip_no_image (m : Msg) : hasImage (strip m) = false := by
  simp only [hasImage, strip, List.any_map, List.any_eq_false]
  intro p _
  cases p <;> simp [Part.isImage]

/-- Không tin nhắn nào biến mất. -/
theorem keep_length (k : Nat) (ms : List Msg) : (keep k ms).length = ms.length := by
  induction ms generalizing k with
  | nil => simp [keep]
  | cons m ms ih => cases h : hasImage m <;> cases k <;> simp [keep, h, ih]

/-- Còn nhiều nhất `k` tin nhắn có ảnh. -/
theorem keep_bound (k : Nat) (ms : List Msg) : ((keep k ms).filter hasImage).length ≤ k := by
  induction ms generalizing k with
  | nil => simp [keep]
  | cons m ms ih =>
    cases h : hasImage m
    · simpa [keep, h] using ih k
    · cases k with
      | zero => simpa [keep, h, strip_no_image] using ih 0
      | succ k => simpa [keep, h] using ih k

/-- Khi số tin nhắn có ảnh chưa quá `k` thì không ảnh nào bị động tới, dù một tin có bao nhiêu ảnh. -/
theorem keep_all (k : Nat) (ms : List Msg) (h : (ms.filter hasImage).length ≤ k) : keep k ms = ms := by
  induction ms generalizing k with
  | nil => simp [keep]
  | cons m ms ih =>
    cases hm : hasImage m
    · have : (ms.filter hasImage).length ≤ k := by simpa [hm] using h
      simp [keep, hm, ih k this]
    · cases k with
      | zero => simp [hm] at h
      | succ k =>
        have : (ms.filter hasImage).length ≤ k := by simpa [hm] using h
        simp [keep, hm, ih k this]

end Jarvis.Images
