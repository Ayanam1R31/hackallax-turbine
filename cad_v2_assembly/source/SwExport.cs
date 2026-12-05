using System;
using System.Diagnostics;
using System.IO;
using System.Runtime.InteropServices;
using System.Runtime.InteropServices.ComTypes;
using System.Threading;
using SolidWorks.Interop.sldworks;
using SolidWorks.Interop.swconst;

class E
{
    [DllImport("ole32.dll")] static extern int GetRunningObjectTable(int r, out IRunningObjectTable t);
    [DllImport("ole32.dll")] static extern int CreateBindCtx(int r, out IBindCtx c);
    static object FromRot(string name)
    {
        IRunningObjectTable rot; GetRunningObjectTable(0, out rot);
        IEnumMoniker en; rot.EnumRunning(out en);
        IMoniker[] m = new IMoniker[1];
        while (en.Next(1, m, IntPtr.Zero) == 0)
        {
            IBindCtx ctx; CreateBindCtx(0, out ctx);
            string dn; m[0].GetDisplayName(ctx, null, out dn);
            if (dn != null && dn.Contains(name)) { object o; rot.GetObject(m[0], out o); return o; }
        }
        return null;
    }
    // args: outDir asm1 [asm2 ...]  -> outDir\<name>.step
    static int Main(string[] a)
    {
        var proc = Process.Start(new ProcessStartInfo(@"C:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\SLDWORKS.exe"));
        Console.WriteLine("SW_PID " + proc.Id);
        SldWorks sw = null;
        for (int i = 0; i < 240 && sw == null; i++) { Thread.Sleep(1000); try { sw = FromRot("SolidWorks_PID_" + proc.Id) as SldWorks; } catch { } }
        if (sw == null) { Console.WriteLine("NO_ROT"); return 2; }
        Thread.Sleep(5000);
        try
        {
            sw.Visible = true;
            sw.CloseAllDocuments(true);
            sw.SetUserPreferenceIntegerValue((int)swUserPreferenceIntegerValue_e.swStepAP, 214);
            for (int k = 1; k < a.Length; k++)
            {
                int oe = 0, ow = 0;
                var d = (ModelDoc2)sw.OpenDoc6(a[k], (int)swDocumentTypes_e.swDocASSEMBLY,
                    (int)(swOpenDocOptions_e.swOpenDocOptions_Silent | swOpenDocOptions_e.swOpenDocOptions_ReadOnly), "", ref oe, ref ow);
                if (d == null) { Console.WriteLine("OPEN FAIL " + a[k] + " e" + oe); continue; }
                int ae = 0; sw.ActivateDoc3(d.GetTitle(), false, 0, ref ae);
                string outp = Path.Combine(a[0], Path.GetFileNameWithoutExtension(a[k]) + ".step");
                int e = 0, w = 0;
                bool ok = d.Extension.SaveAs(outp, (int)swSaveAsVersion_e.swSaveAsCurrentVersion,
                    (int)(swSaveAsOptions_e.swSaveAsOptions_Silent | swSaveAsOptions_e.swSaveAsOptions_Copy), null, ref e, ref w);
                Console.WriteLine("STEP " + outp + " " + ok + " e" + e + " w" + w + " size " + (File.Exists(outp) ? new FileInfo(outp).Length : 0));
                sw.CloseAllDocuments(true);
            }
        }
        catch (Exception ex) { Console.WriteLine("EX " + ex); }
        Console.Out.Flush();
        try { proc.Kill(); } catch { }
        return 0;
    }
}
