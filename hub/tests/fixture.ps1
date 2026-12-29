param([string]$Title, [int]$Index = 0)
Add-Type -ReferencedAssemblies System.Windows.Forms, System.Drawing -TypeDefinition @'
using System; using System.Drawing; using System.Windows.Forms;
public class FixtureForm : Form {
  protected override bool ShowWithoutActivation { get { return true; } }
  TextBox name = new TextBox(); TextBox pass = new TextBox(); Label status = new Label(); int clicks = 0;
  void Add(Control c, string n, int y) { c.Name = "id" + n; c.SetBounds(20, y, 240, 26); Controls.Add(c); }
  public FixtureForm(string title, int index) {
    Text = title; StartPosition = FormStartPosition.Manual; ShowInTaskbar = false;
    SetBounds(40 + (index % 4) * 300, 40 + (index / 4) * 370, 290, 360);
    name.AccessibleName = "Tên"; Add(name, "Name", 15);
    pass.AccessibleName = "Mật mã"; pass.UseSystemPasswordChar = true; pass.Text = "bi-mat-123"; Add(pass, "Pass", 50);
    status.AutoSize = false; status.Text = "chưa lưu"; Add(status, "Status", 85);
    Button save = new Button(); save.Text = "&Lưu"; save.Click += delegate { status.Text = "đã lưu " + name.Text + " lần " + (++clicks); }; Add(save, "Save", 115);
    Button del = new Button(); del.Text = "Xóa"; del.Click += delegate { status.Text = "đã xóa"; }; Add(del, "Delete", 150);
    Button dlg = new Button(); dlg.Text = "Hộp thoại"; dlg.Click += delegate { MessageBox.Show(this, "chờ", title + " hộp"); }; Add(dlg, "Dialog", 185);
    Panel canvas = new Panel(); canvas.BackColor = Color.LightSteelBlue; canvas.MouseDown += delegate(object s, MouseEventArgs e) { status.Text = "bấm " + e.X + "," + e.Y; }; Add(canvas, "Canvas", 220);
    ListBox list = new ListBox(); for (int i = 0; i < 100; i++) list.Items.Add("dòng " + i); Add(list, "List", 255); list.Height = 60;
  }
}
'@
[System.Windows.Forms.Application]::EnableVisualStyles()
[System.Windows.Forms.Application]::Run((New-Object FixtureForm $Title, $Index))
