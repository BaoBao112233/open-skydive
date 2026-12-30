import Jarvis
/-! Chạy chính các định nghĩa đã chứng minh trên dữ liệu từ `check.py`, mỗi dòng một ca. -/
open Jarvis

def nums (s : String) (sep : String) : List Nat := ((s.splitOn sep).filter (· ≠ "")).map String.toNat!
def show' (l : List Nat) : String := String.join (l.map toString)
def digits (s : String) : List Nat := s.toList.map fun c => c.toNat - 48

def part : Char → Images.Part
  | 'i' => .image 0
  | 'n' => .note
  | _ => .text 0

def partText : Images.Part → String
  | .image _ => "i"
  | .note => "n"
  | .text _ => "t"

/-- `ảnh.chữ`, nhiều tệp cách nhau bằng dấu phẩy. -/
def file (s : String) : Attach.File := match nums s "." with
  | [i, t] => ⟨i, t⟩
  | _ => ⟨0, 0⟩

def event (s : String) : Attach.Event := match s.splitOn ":" with
  | ["f", f, e] => .finish (file f) e.toNat!
  | ["r", i] => .remove i.toNat!
  | ["b", fs] => .restore ((fs.splitOn ",").map file)
  | _ => .clear

def answer (line : String) : String := match line.splitOn " " with
  | ["S", tag, chunks] =>
    let r := Stream.run (digits tag) ((chunks.splitOn "/").map digits)
    s!"{show' r.1}|{show' r.2}"
  | ["I", k, ms] =>
    let msgs := (ms.splitOn "/").map fun m => m.toList.map part
    String.intercalate "/" ((Images.keep k.toNat! msgs.reverse).reverse.map fun m => String.join (m.map partText))
  | ["T", n, s] => toString (Text.truncate n.toNat! (Text.encode ((digits s).map fun d => (d == 1, 0)))).length
  | ["C", n] => String.ofList ((Sheet.encode n.toNat!).map fun d => Char.ofNat (64 + d))
  | ["A", es] =>
    let r := ((es.splitOn ";").map event).foldl (Attach.step ⟨2, 2, 3⟩) ⟨[], 0⟩
    s!"{r.epoch}|" ++ String.intercalate "," (r.files.map fun f => s!"{f.images}.{f.text}")
  | ["R", o, ask] =>
    toString (Retry.runs (if o == "ok" then .ok else if o == "refused" then .refused else .failed) (ask == "1"))
  | _ => "?"

partial def loop (input output : IO.FS.Stream) : IO Unit := do
  let line ← input.getLine
  if line.isEmpty then return
  output.putStrLn (answer line.trimAscii.toString)
  loop input output

def main : IO Unit := do loop (← IO.getStdin) (← IO.getStdout)
