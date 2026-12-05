import cadquery as cq, os, itertools
N="../step/new_parts/"; C="../../cad_full/cnc/"   # run from cad_v2_assembly/source
sh={}
for f in os.listdir(N):
    if f.endswith(".step") and "tie_rod" not in f and "nut_M8" not in f: sh[f[:-5]]=cq.importers.importStep(N+f).val()
for n in ["exhaust_plate","inlet_plate_stage1_nozzles","plenum_cover","shaft"]:
    sh["CNC_"+n]=cq.importers.importStep(C+n+".step").val()
rod=cq.importers.importStep(N+"TRB_tie_rod_M8x125.step").val(); rods=cq.importers.importStep(N+"TRB_tie_rod_M8x116.step").val(); nut=cq.importers.importStep(N+"TRB_nut_M8.step").val()
for row in open(N+"manifest.tsv"):
    p=row.split("\t"); n=p[0]; tx,ty,tz=map(float,p[2:5])
    if n.startswith("TRB_tie_rod_"): sh[n]=(rods if "x116" in p[1] else rod).translate(cq.Vector(tx,ty,tz))
    if n.startswith("TRB_nut_"): sh[n]=nut.translate(cq.Vector(tx,ty,tz))
ok={("REF_parallax_spline_hub","TRB_pulley_96T_HTD5M_spline_socket")}
bad=0
for a,b in itertools.combinations(sorted(sh),2):
    if a.startswith("CNC_") and b.startswith("CNC_"): continue
    if a.startswith("TRB_nut") and b.startswith("TRB_tie_rod"): continue
    if a.startswith("TRB_tie_rod") and b.startswith("TRB_tie_rod"): continue
    ba,bb=sh[a].BoundingBox(),sh[b].BoundingBox()
    if ba.xmax<bb.xmin or bb.xmax<ba.xmin or ba.ymax<bb.ymin or bb.ymax<ba.ymin or ba.zmax<bb.zmin or bb.zmax<ba.zmin: continue
    try: v=sh[a].intersect(sh[b]).Volume()
    except Exception as e: v=-1
    if abs(v)>0.5: print("INTERFERE %-40s %-40s %.1f mm3"%(a,b,v)); bad+=1
print("done, interferences:",bad)
