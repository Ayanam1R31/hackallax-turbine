using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Runtime.InteropServices;
using System.Runtime.InteropServices.ComTypes;
using System.Threading;
using SolidWorks.Interop.sldworks;
using SolidWorks.Interop.swconst;

class P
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

    // args: mode(dump|build) stepPath outDir [mapFile]
    static int Main(string[] a)
    {
        string mode = a[0], step = a[1], outDir = a[2];
        Directory.CreateDirectory(outDir);
        var psi = new ProcessStartInfo(@"C:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\SLDWORKS.exe");
        var proc = Process.Start(psi);
        Log("SW_PID " + proc.Id);
        SldWorks sw = null;
        for (int i = 0; i < 240 && sw == null; i++)
        {
            Thread.Sleep(1000);
            try { sw = FromRot("SolidWorks_PID_" + proc.Id) as SldWorks; } catch { }
        }
        if (sw == null) { Log("NO_ROT"); return 2; }
        Thread.Sleep(5000);
        try
        {
            sw.Visible = true;
            sw.CloseAllDocuments(true);
            int err = 0;
            var imp = (ImportStepData)sw.GetImportFileData(step);
            Log("importing...");
            var doc = (ModelDoc2)sw.LoadFile4(step, "r", imp, ref err);
            Log("load err " + err + " doc " + (doc == null ? "null" : doc.GetTitle() + " type " + doc.GetType()));
            if (doc == null) return 3;
            var asm = doc as AssemblyDoc;
            object[] all = (object[])asm.GetComponents(false);
            var comps = new List<Component2>();
            foreach (object o in all) { var c = (Component2)o; object[] ch = (object[])c.GetChildren(); if (ch == null || ch.Length == 0) comps.Add(c); }
            Log("leaf components " + comps.Count);

            var map = new Dictionary<string, string>();
            if (mode == "build")
                foreach (var line in File.ReadAllLines(a[3]))
                { var p = line.Split('\t'); if (p.Length == 2) map[p[0]] = p[1]; }

            foreach (var c in comps)
            {
                object bo = c.GetBox(false, false);
                if (!(bo is double[])) { Log("COMP	" + c.Name2 + "	NO GEOMETRY"); continue; }
                double[] box = (double[])bo;
                double vol = 0;
                try
                {
                    object[] bodies = (object[])c.GetBodies3((int)swBodyType_e.swSolidBody, out _dummy);
                    if (bodies != null) foreach (object b in bodies) { double[] mp = (double[])((Body2)b).GetMassProperties(0); vol += mp[3]; }
                }
                catch { }
                Log(string.Format("COMP\t{0}\tx {1:F2}..{2:F2}\ty {3:F2}..{4:F2}\tz {5:F2}..{6:F2}\tvol {7:F0}",
                    c.Name2, box[0]*1000, box[3]*1000, box[1]*1000, box[4]*1000, box[2]*1000, box[5]*1000, vol*1e9));
            }

            if (mode == "build")
            {
                var saved = new List<string>();
                foreach (var c in comps)
                {
                    string nm;
                    if (!map.TryGetValue(c.Name2, out nm)) { Log("UNMAPPED " + c.Name2); continue; }
                    var md = (ModelDoc2)c.GetModelDoc2();
                    string path = Path.Combine(outDir, nm + ".SLDPRT");
                    int e2 = 0, w2 = 0;
                    bool ok = md.Extension.SaveAs(path, (int)swSaveAsVersion_e.swSaveAsCurrentVersion,
                        (int)swSaveAsOptions_e.swSaveAsOptions_Silent | (int)swSaveAsOptions_e.swSaveAsOptions_Copy, null, ref e2, ref w2);
                    if (!ok || !File.Exists(path)) { bool ok2 = c.SaveVirtualComponent(path); ok = ok2 && File.Exists(path); Log("  virtual save " + ok2); }
                    Log("PART " + nm + " " + ok + " e" + e2 + " w" + w2);
                    if (ok) saved.Add(path);
                }
                sw.CloseAllDocuments(true);

                string tmpl = sw.GetUserPreferenceStringValue((int)swUserPreferenceStringValue_e.swDefaultTemplateAssembly);
                var nd = (ModelDoc2)sw.NewDocument(tmpl, 0, 0, 0);
                int ae = 0;
                sw.ActivateDoc3(nd.GetTitle(), false, 0, ref ae);
                var na = (AssemblyDoc)nd;
                var mu = (MathUtility)sw.GetMathUtility();
                double[] ident = new double[] { 1,0,0, 0,1,0, 0,0,1, 0,0,0, 1, 0,0,0 };
                foreach (var path in saved)
                {
                    int oe = 0, ow = 0;
                    sw.OpenDoc6(path, (int)swDocumentTypes_e.swDocPART, (int)swOpenDocOptions_e.swOpenDocOptions_Silent, "", ref oe, ref ow);
                    sw.ActivateDoc3(nd.GetTitle(), false, 0, ref ae);
                    var comp = (Component2)na.AddComponent5(path, 0, "", false, "", 0, 0, 0);
                    if (comp == null) { Log("ADD FAIL " + path); continue; }
                    comp.Transform2 = (MathTransform)mu.CreateTransform(ident);
                    nd.ClearSelection2(true);
                    comp.Select4(false, null, false);
                    na.FixComponent();
                }
                nd.ClearSelection2(true);
                nd.EditRebuild3();
                nd.ShowNamedView2("*Isometric", 7);
                nd.ViewZoomtofit2();
                string apath = Path.Combine(outDir, "TRB_3stage_turbine_ASM.SLDASM");
                int e = 0, w = 0;
                bool aok = nd.Extension.SaveAs(apath, (int)swSaveAsVersion_e.swSaveAsCurrentVersion,
                    (int)swSaveAsOptions_e.swSaveAsOptions_Silent, null, ref e, ref w);
                Log("ASM " + aok + " e" + e + " w" + w + " comps " + ((object[])na.GetComponents(true)).Length);
                double[] bb = (double[])na.GetBox(0);
                Log(string.Format("ASM BOX x {0:F1}..{1:F1} y {2:F1}..{3:F1} z {4:F1}..{5:F1}", bb[0]*1000, bb[3]*1000, bb[1]*1000, bb[4]*1000, bb[2]*1000, bb[5]*1000));
                nd.Extension.SaveAs(Path.Combine(outDir, "TRB_3stage_turbine_iso.png"), 0, 1, null, ref e, ref w);
            }
            sw.CloseAllDocuments(true);
        }
        catch (Exception ex) { Log("EX " + ex); }
        finally { try { sw.ExitApp(); } catch { } }
        Thread.Sleep(3000);
        try { if (!proc.HasExited) proc.Kill(); } catch { }
        return 0;
    }
    static object _dummy;
}
