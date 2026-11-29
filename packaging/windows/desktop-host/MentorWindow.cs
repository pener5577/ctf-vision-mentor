// WinForms is the top-level window; the only embedded page is this launcher's loopback workbench.
// Build as x64 /target:winexe, referencing Microsoft.Web.WebView2.Core and .WinForms (net462).
using System;
using System.Drawing;
using System.Globalization;
using System.IO;
using System.Net;
using System.Runtime.InteropServices;
using System.Text.RegularExpressions;
using System.Threading.Tasks;
using System.Windows.Forms;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;

internal sealed class MentorWindow : Form
{
    private const string AppTitle = "CTF 视觉导师 · 桌面工作台";
    private readonly Uri home;
    private readonly bool test;
    private readonly WebView2 view = new WebView2();
    private readonly Label loading = new Label();
    private readonly Timer deadline = new Timer();
    private readonly TaskCompletionSource<bool> testExport = new TaskCompletionSource<bool>();
    private bool ready, allowClose, checkingClose, failed;
    private int result = 1;

    [DllImport("user32.dll")] private static extern bool SetProcessDPIAware();

    [STAThread]
    public static int Main(string[] args)
    {
        if (args.Length < 1 || args.Length > 2 || (args.Length == 2 && args[1] != "--self-test"))
            return 2;
        Match endpoint = Regex.Match(args[0], @"\Ahttp://127\.0\.0\.1:([1-9][0-9]{0,4})/\z");
        int port;
        if (!endpoint.Success || !int.TryParse(endpoint.Groups[1].Value, NumberStyles.None,
            CultureInfo.InvariantCulture, out port) || port > 65535) return 2;
        SetProcessDPIAware();
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        using (MentorWindow window = new MentorWindow(new Uri(args[0]), args.Length == 2))
        {
            Application.Run(window);
            return window.result;
        }
    }

    private MentorWindow(Uri url, bool selfTest)
    {
        home = url;
        test = selfTest;
        Text = "正在载入 · CTF 视觉导师";
        AutoScaleMode = AutoScaleMode.Dpi;
        StartPosition = FormStartPosition.CenterScreen;
        Rectangle screen = Screen.FromPoint(Cursor.Position).WorkingArea;
        Size = new Size(Math.Min(1250, screen.Width), Math.Min(850, screen.Height));
        MinimumSize = new Size(Math.Min(420, screen.Width), Math.Min(380, screen.Height));
        BackColor = SystemInformation.HighContrast ? SystemColors.Window : Color.FromArgb(16, 25, 31);
        Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        if (test) { ShowInTaskbar = false; Opacity = 0; }

        MenuStrip menu = new MenuStrip();
        ToolStripMenuItem file = new ToolStripMenuItem("工作区(&W)");
        file.DropDownItems.Add("我的路径设置…", null, delegate { Signal("SETTINGS"); });
        file.DropDownItems.Add("打开示例文件夹", null, delegate { Signal("EXAMPLES"); });
        file.DropDownItems.Add("打开个人练习目录", null, delegate { Signal("PRACTICE"); });
        file.DropDownItems.Add(new ToolStripSeparator());
        file.DropDownItems.Add("退出", null, delegate { Close(); });
        menu.Items.Add(file);
        if (!SystemInformation.HighContrast)
        {
            menu.Renderer = new ToolStripProfessionalRenderer(new MenuColors());
            menu.BackColor = file.DropDown.BackColor = MenuColors.Panel;
            menu.ForeColor = file.ForeColor = Color.FromArgb(239, 244, 241);
            foreach (ToolStripItem item in file.DropDownItems) item.ForeColor = menu.ForeColor;
        }
        MainMenuStrip = menu;
        loading.Text = "正在载入本地工作台…";
        loading.ForeColor = SystemInformation.HighContrast ? SystemColors.WindowText : Color.FromArgb(175, 192, 195);
        loading.TextAlign = ContentAlignment.MiddleCenter;
        loading.Dock = DockStyle.Fill;
        view.Dock = DockStyle.Fill;
        view.DefaultBackgroundColor = BackColor;
        Controls.Add(view);
        Controls.Add(loading);
        Controls.Add(menu);
        loading.BringToFront();
        menu.BringToFront();
        Shown += async delegate { await StartWorkbench(); };
        FormClosing += RequestClose;
        FormClosed += delegate { deadline.Dispose(); };
        deadline.Interval = 35000;
        deadline.Tick += delegate { Fail("载入本地工作台超时。"); };
    }

    private static void Signal(string fixedCommand)
    {
        try { Console.Out.WriteLine(fixedCommand); Console.Out.Flush(); }
        catch (IOException) { /* Parent has exited. No fallback to shell/URL handlers. */ }
    }

    private bool Local(string url, out Uri uri)
    {
        return Uri.TryCreate(url, UriKind.Absolute, out uri) && uri.Scheme == Uri.UriSchemeHttp
            && uri.Host == "127.0.0.1" && uri.Port == home.Port && uri.UserInfo.Length == 0;
    }

    private bool LocalBlob(string url)
    {
        Uri source;
        return url != null && url.StartsWith("blob:", StringComparison.Ordinal) && Local(url.Substring(5), out source);
    }

    private async Task StartWorkbench()
    {
        deadline.Start();
        try
        {
            string local = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
            if (String.IsNullOrEmpty(local) || !Path.IsPathRooted(local)) throw new IOException();
            string data = Path.Combine(local, "CTFVisionMentor", "WebView2");
            CoreWebView2Environment env = await CoreWebView2Environment.CreateAsync(null, data, null);
            if (IsDisposed || failed) return;
            await view.EnsureCoreWebView2Async(env);
            if (IsDisposed || failed) return;
            CoreWebView2 core = view.CoreWebView2;
            core.Settings.AreHostObjectsAllowed = false;
            core.Settings.IsWebMessageEnabled = false;
            core.Settings.AreDevToolsEnabled = false;
            core.Settings.AreDefaultContextMenusEnabled = false;
            core.Settings.IsPasswordAutosaveEnabled = false;
            core.Settings.IsGeneralAutofillEnabled = false;
            core.Settings.IsStatusBarEnabled = false;
            core.ProcessFailed += delegate(object s, CoreWebView2ProcessFailedEventArgs e)
            {
                if (e.ProcessFailedKind == CoreWebView2ProcessFailedKind.BrowserProcessExited ||
                    e.ProcessFailedKind == CoreWebView2ProcessFailedKind.RenderProcessExited)
                    BeginInvoke(new Action(delegate { Fail("桌面渲染进程已退出。请关闭窗口后重新打开。"); }));
            };
            core.LaunchingExternalUriScheme += delegate(object s, CoreWebView2LaunchingExternalUriSchemeEventArgs e) { e.Cancel = true; };
            core.NavigationStarting += delegate(object s, CoreWebView2NavigationStartingEventArgs e)
            {
                Uri target;
                if (!Local(e.Uri, out target) || target.AbsolutePath != "/" || target.Query.Length != 0) e.Cancel = true;
            };
            core.FrameNavigationStarting += delegate(object s, CoreWebView2NavigationStartingEventArgs e) { e.Cancel = true; };
            core.PermissionRequested += delegate(object s, CoreWebView2PermissionRequestedEventArgs e)
            {
                // The built-in screen/window picker for getDisplayMedia is separate: never pregrant capture.
                e.State = CoreWebView2PermissionState.Deny;
            };
            core.AddWebResourceRequestedFilter("*", CoreWebView2WebResourceContext.All);
            core.WebResourceRequested += delegate(object s, CoreWebView2WebResourceRequestedEventArgs e)
            {
                string url = e.Request.Uri;
                Uri target;
                if (!Local(url, out target) && !LocalBlob(url)
                    && !(e.ResourceContext == CoreWebView2WebResourceContext.Image && url.StartsWith("data:image/", StringComparison.OrdinalIgnoreCase)))
                    e.Response = env.CreateWebResourceResponse(null, 403, "Forbidden", "Content-Length: 0");
            };
            core.NewWindowRequested += delegate(object s, CoreWebView2NewWindowRequestedEventArgs e)
            {
                e.Handled = true;
                Uri image;
                if (e.IsUserInitiated && Local(e.Uri, out image) && image.Query.Length == 0
                    && Regex.IsMatch(image.AbsolutePath, @"\A/practice/evidence/[-a-zA-Z0-9_.]+\.png\z"))
                    BeginInvoke(new Action(delegate { ShowEvidence(image); }));
            };
            core.DownloadStarting += SaveDownload;
            core.NavigationCompleted += async delegate(object s, CoreWebView2NavigationCompletedEventArgs e)
            {
                if (!e.IsSuccess) { if (!ready) Fail("无法载入本地工作台。"); return; }
                if (ready || failed) return;
                ready = true;
                Text = AppTitle;
                loading.Hide();
                if (!test) { deadline.Stop(); result = 0; view.Focus(); return; }
                try
                {
                    // A visible DOM node plus a live JS-controlled mode change, not just HTTP success.
                    string ok = await core.ExecuteScriptAsync(
                        "(function(){var b=document.getElementById('plan-build'),w=document.getElementById('entry-wp');" +
                        "if(!b||!b.getBoundingClientRect().width||!w||w.getAttribute('aria-pressed')!=='false')return false;" +
                        "w.click();if(w.getAttribute('aria-pressed')!=='true'||" +
                        "document.getElementById('entry-challenge').getAttribute('aria-pressed')!=='false')return false;" +
                        "document.getElementById('plan-example').click();" +
                        "var dirty=!window.dispatchEvent(new Event('beforeunload',{cancelable:true}));" +
                        "document.getElementById('plan-export').click();return dirty;})()");
                    if (ok != "true") { Fail("工作台控件自检失败。"); return; }
                    if (await Task.WhenAny(testExport.Task, Task.Delay(5000)) != testExport.Task || !testExport.Task.Result)
                    { Fail("本地笔记导出自检失败。"); return; }
                    Signal("WEBVIEW2_OK");
                    deadline.Stop(); result = 0; allowClose = true; Close();
                }
                catch (Exception) { Fail("桌面窗口自检失败。"); }
            };
            core.Navigate(home.AbsoluteUri);
        }
        catch (Exception)
        {
            Fail("无法初始化桌面窗口。请检查是否已安装 Microsoft Edge WebView2 运行时，以及当前账户是否可以写入本地应用数据。");
        }
    }

    // New-window links are only packaged evidence PNGs. Display them without replacing the user's notes
    // or launching a browser; never follow redirects or run the content as a document.
    private async void ShowEvidence(Uri uri)
    {
        try
        {
            Bitmap bmp = await Task.Run(delegate
            {
                HttpWebRequest request = (HttpWebRequest)WebRequest.Create(uri);
                request.Proxy = null; request.AllowAutoRedirect = false;
                request.Timeout = request.ReadWriteTimeout = 5000;
                using (HttpWebResponse response = (HttpWebResponse)request.GetResponse())
                {
                    if (response.StatusCode != HttpStatusCode.OK || response.ContentLength <= 0
                        || response.ContentLength > 24 * 1024 * 1024) throw new IOException();
                    using (Stream body = response.GetResponseStream())
                    using (Image original = Image.FromStream(body))
                        return new Bitmap(original);
                }
            });
            if (IsDisposed) { bmp.Dispose(); return; }
            Form preview = new Form { Text = "实测截图 · CTF 视觉导师", Size = new Size(900, 640),
                StartPosition = FormStartPosition.CenterParent, Icon = Icon };
            preview.Controls.Add(new PictureBox { Dock = DockStyle.Fill, Image = bmp,
                SizeMode = PictureBoxSizeMode.Zoom, BackColor = BackColor });
            preview.FormClosed += delegate { bmp.Dispose(); };
            preview.Show(this);
        }
        catch (Exception) { if (!IsDisposed) MessageBox.Show(this, "无法打开随附截图。", AppTitle); }
    }

    private async void SaveDownload(object sender, CoreWebView2DownloadStartingEventArgs e)
    {
        e.Handled = true;
        string url = e.DownloadOperation.Uri;
        Uri local;
        if (test)
        {
            // Exercise the actual export without saving test data to the user's disk.
            bool expected = LocalBlob(url) && Path.GetFileName(e.ResultFilePath).EndsWith(".json", StringComparison.OrdinalIgnoreCase);
            e.Cancel = true; testExport.TrySetResult(expected); return;
        }
        if (!LocalBlob(url) && (!Local(url, out local) ||
            !local.AbsolutePath.StartsWith("/practice/files/", StringComparison.Ordinal)))
        { e.Cancel = true; return; }
        CoreWebView2Deferral deferral = e.GetDeferral();
        try
        {
            // Show the native dialog after returning from WebView2's callback (avoid reentrancy).
            await Task.Yield();
            using (SaveFileDialog save = new SaveFileDialog())
            {
                save.Title = "保存到本机";
                save.FileName = Path.GetFileName(e.ResultFilePath);
                save.RestoreDirectory = true; save.OverwritePrompt = true;
                if (!IsDisposed && save.ShowDialog(this) == DialogResult.OK) e.ResultFilePath = save.FileName;
                else e.Cancel = true;
            }
        }
        catch (Exception) { e.Cancel = true; }
        finally { deferral.Complete(); }
    }

    private async void RequestClose(object sender, FormClosingEventArgs e)
    {
        if (allowClose || test || !ready || e.CloseReason == CloseReason.WindowsShutDown) return;
        e.Cancel = true;
        if (checkingClose) return;
        checkingClose = true;
        bool dirty = true;
        try
        {
            // Existing planner and coach both use cancelable beforeunload listeners for unexported work.
            Task<string> probe = view.CoreWebView2.ExecuteScriptAsync(
                "window.dispatchEvent(new Event('beforeunload',{cancelable:true}))");
            if (await Task.WhenAny(probe, Task.Delay(2000)) == probe) dirty = await probe != "true";
        }
        catch (Exception) { /* On renderer failure give the user the same explicit choice. */ }
        if (IsDisposed) return;
        checkingClose = false;
        if (!dirty || MessageBox.Show(this, "可能有尚未备份的练习记录。仍要退出吗？", AppTitle,
            MessageBoxButtons.YesNo, MessageBoxIcon.Warning, MessageBoxDefaultButton.Button2) == DialogResult.Yes)
        { allowClose = true; BeginInvoke(new Action(Close)); }
    }

    private void Fail(string message)
    {
        if (failed || IsDisposed) return;
        failed = true; deadline.Stop(); result = 1; allowClose = true;
        if (!test) MessageBox.Show(this, message, AppTitle, MessageBoxButtons.OK, MessageBoxIcon.Error);
        Close();
    }

    private sealed class MenuColors : ProfessionalColorTable
    {
        public static readonly Color Panel = Color.FromArgb(24, 38, 45);
        private static readonly Color Hover = Color.FromArgb(48, 73, 83);
        public override Color MenuStripGradientBegin { get { return Panel; } }
        public override Color MenuStripGradientEnd { get { return Panel; } }
        public override Color ToolStripDropDownBackground { get { return Panel; } }
        public override Color MenuItemSelected { get { return Hover; } }
        public override Color MenuItemSelectedGradientBegin { get { return Hover; } }
        public override Color MenuItemSelectedGradientEnd { get { return Hover; } }
        public override Color MenuItemPressedGradientBegin { get { return Hover; } }
        public override Color MenuItemPressedGradientMiddle { get { return Hover; } }
        public override Color MenuItemPressedGradientEnd { get { return Hover; } }
        public override Color ImageMarginGradientBegin { get { return Panel; } }
        public override Color ImageMarginGradientMiddle { get { return Panel; } }
        public override Color ImageMarginGradientEnd { get { return Panel; } }
        public override Color MenuItemBorder { get { return Color.FromArgb(148, 221, 207); } }
        public override Color MenuBorder { get { return Hover; } }
    }
}
