using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Runtime.InteropServices;
using System.Runtime.InteropServices.ComTypes;
using System.Threading;
using SolidWorks.Interop.sldworks;
using SolidWorks.Interop.swconst;

class B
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
    static void Log(string s) { Console.WriteLine(s); Console.Out.Flush(); }

    static double[] Color(string n)
    {
        // r,g,b, ambient, diffuse, specular, shininess, transparency, emission
        if (n.StartsWith("TRB_rotor")) return C(0.16, 0.45, 0.75);
        if (n.StartsWith("TRB_nozzle_block")) return C(0.85, 0.70, 0.15);
        if (n.StartsWith("TRB_shaft")) return C(0.25, 0.27, 0.30);
        if (n.StartsWith("TRB_bearing")) return C(0.80, 0.20, 0.15);
        if (n.StartsWith("TRB_lip_seal")) return C(0.90, 0.45, 0.10);
        if (n.StartsWith("TRB_spacer")) return C(0.60, 0.30, 0.70);
        if (n.StartsWith("TRB_pulley")) return C(0.15, 0.15, 0.15);
        if (n.StartsWith("TRB_belt_HTD")) return C(0.10, 0.55, 0.30);
        if (n.StartsWith("TRB_belt_guard")) return T(0.95, 0.80, 0.10, 0.55);
        if (n.StartsWith("TRB_exhaust_deflector")) return C(0.20, 0.70, 0.75);
        if (n.StartsWith("TRB_foot") || n.StartsWith("TRB_base")) return C(0.35, 0.45, 0.60);
        if (n.StartsWith("TRB_tie_rod") || n.StartsWith("TRB_nut")) return C(0.45, 0.45, 0.45);
        if (n.StartsWith("REF_")) return T(0.85, 0.20, 0.55, 0.45);
        if (n.StartsWith("TRB_casing_ring")) return C(0.70, 0.72, 0.75);
        return null;
    }
    static double[] C(double r, double g, double b) { return new double[] { r, g, b, 1, 1, 0.5, 0.4, 0, 0 }; }
    static double[] T(double r, double g, double b, double t) { return new double[] { r, g, b, 1, 1, 0.5, 0.4, t, 0 }; }

    // args: newPartsDir swDir manifest
    static int Main(string[] a)
    {
        string npDir = a[0], swDir = a[1], manifest = a[2];
        var proc = Process.Start(new ProcessStartInfo(@"C:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\SLDWORKS.exe"));
        Log("SW_PID " + proc.Id);
        SldWorks sw = null;
        for (int i = 0; i < 240 && sw == null; i++) { Thread.Sleep(1000); try { sw = FromRot("SolidWorks_PID_" + proc.Id) as SldWorks; } catch { } }
        if (sw == null) { Log("NO_ROT"); return 2; }
        Thread.Sleep(5000);
        try
        {
            sw.Visible = true;
            sw.CloseAllDocuments(true);
            // 1) STEP -> SLDPRT for the new parts
            foreach (var step in Directory.GetFiles(npDir, "*.step"))
            {
                string nm = Path.GetFileNameWithoutExtension(step);
                string outp = Path.Combine(swDir, nm + ".SLDPRT");
                int err = 0;
                var imp = (ImportStepData)sw.GetImportFileData(step);
                var d = (ModelDoc2)sw.LoadFile4(step, "r", imp, ref err);
                if (d == null) { Log("IMPORT FAIL " + nm + " err " + err); continue; }
                int e = 0, w = 0;
                bool ok = d.Extension.SaveAs(outp, (int)swSaveAsVersion_e.swSaveAsCurrentVersion, (int)swSaveAsOptions_e.swSaveAsOptions_Silent, null, ref e, ref w);
                Log("PART " + nm + " type " + d.GetType() + " saved " + ok + " e" + e);
                sw.CloseDoc(d.GetTitle());
            }
            sw.CloseAllDocuments(true);

            // 2) assemblies from the manifest
            var rows = new List<string[]>();
            foreach (var line in File.ReadAllLines(manifest)) { var p = line.Split('\t'); if (p.Length >= 8) rows.Add(p); }
            string tmpl = sw.GetUserPreferenceStringValue((int)swUserPreferenceStringValue_e.swDefaultTemplateAssembly);
            var mu = (MathUtility)sw.GetMathUtility();
            foreach (var mode in new[] { "v2", "EXPLODED" })
            {
                var nd = (ModelDoc2)sw.NewDocument(tmpl, 0, 0, 0);
                int ae = 0;
                sw.ActivateDoc3(nd.GetTitle(), false, 0, ref ae);
                var na = (AssemblyDoc)nd;
                var opened = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
                int added = 0;
                foreach (var p in rows)
                {
                    string name = p[0], path = p[1];
                    int off = mode == "v2" ? 2 : 5;
                    double tx = double.Parse(p[off]) / 1000.0, ty = double.Parse(p[off + 1]) / 1000.0, tz = double.Parse(p[off + 2]) / 1000.0;
                    if (!File.Exists(path)) { Log("MISSING " + path); continue; }
                    if (!opened.Contains(path))
                    {
                        int oe = 0, ow = 0;
                        sw.OpenDoc6(path, (int)swDocumentTypes_e.swDocPART, (int)swOpenDocOptions_e.swOpenDocOptions_Silent, "", ref oe, ref ow);
                        opened.Add(path);
                        sw.ActivateDoc3(nd.GetTitle(), false, 0, ref ae);
                    }
                    var comp = (Component2)na.AddComponent5(path, 0, "", false, "", 0, 0, 0);
                    if (comp == null) { Log("ADD FAIL " + name); continue; }
                    comp.Transform2 = (MathTransform)mu.CreateTransform(new double[] { 1, 0, 0, 0, 1, 0, 0, 0, 1, tx, ty, tz, 1, 0, 0, 0 });
                    var col = Color(name);
                    if (col != null) comp.SetMaterialPropertyValues2(col, (int)swInConfigurationOpts_e.swAllConfiguration, null);
                    nd.ClearSelection2(true);
                    comp.Select4(false, null, false);
                    na.FixComponent();
                    added++;
                }
                nd.ClearSelection2(true);
                nd.EditRebuild3();
                nd.ShowNamedView2("*Isometric", 7);
                nd.ViewZoomtofit2();
                string apath = Path.Combine(swDir, mode == "v2" ? "TRB_3stage_turbine_ASM_v2.SLDASM" : "TRB_3stage_turbine_EXPLODED.SLDASM");
                int e = 0, w = 0;
                bool ok = nd.Extension.SaveAs(apath, (int)swSaveAsVersion_e.swSaveAsCurrentVersion, (int)swSaveAsOptions_e.swSaveAsOptions_Silent, null, ref e, ref w);
                double[] bb = (double[])na.GetBox(0);
                Log(string.Format("ASM {0} saved {1} e{2} comps {3} box x {4:F0}..{5:F0} y {6:F0}..{7:F0} z {8:F0}..{9:F0}", mode, ok, e, added,
                    bb[0] * 1000, bb[3] * 1000, bb[1] * 1000, bb[4] * 1000, bb[2] * 1000, bb[5] * 1000));
                nd.Extension.SaveAs(Path.ChangeExtension(apath, null) + "_iso.png", 0, 1, null, ref e, ref w);
                if (mode == "EXPLODED")
                {
                    nd.ShowNamedView2("*Front", 1);
                    nd.ViewZoomtofit2();
                    nd.Extension.SaveAs(Path.ChangeExtension(apath, null) + "_front.png", 0, 1, null, ref e, ref w);
                }
                sw.CloseAllDocuments(true);
            }
        }
        catch (Exception ex) { Log("EX " + ex); }
        finally { try { sw.ExitApp(); } catch { } }
        Thread.Sleep(3000);
        try { if (!proc.HasExited) proc.Kill(); } catch { }
        return 0;
    }
}
