import cadquery as cq, sys, collections
P="../../cad_full/cnc/"   # repo-relative: the designer CNC STEPs
for name in ["exhaust_plate","inlet_plate_stage1_nozzles","shaft","casing_ring","plenum_cover"]:
    s=cq.importers.importStep(P+name+".step")
    bb=s.val().BoundingBox()
    print(name,"bbox x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f"%(bb.xmin,bb.xmax,bb.ymin,bb.ymax,bb.zmin,bb.zmax))
    cyl=collections.Counter()
    for f in s.faces().vals():
        if f.geomType()=="CYLINDER":
            g=f._geomAdaptor().Cylinder(); r=g.Radius(); l=g.Location(); d=g.Axis().Direction()
            cyl[(round(r,2),round(l.Y(),1),round(l.Z(),1),round(d.X(),2))]+=1
    for k,v in sorted(cyl.items()): print("   cyl r=%s at y=%s z=%s axisX=%s"%k)
