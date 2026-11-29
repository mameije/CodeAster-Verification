# -*- coding: utf-8 -*-
"""C03 mesh checks that do not invoke Code_Aster."""
import math
import tempfile
from pathlib import Path
from generate_mesh import generate_mesh


def parse_mesh(path):
    sections={}
    current=None
    for line in path.read_text(encoding="ascii").splitlines():
        s=line.strip()
        if s.startswith("GROUP_NO NOM="):
            current=s.split("=",1)[1]
            sections[current]=[]
        elif s in ("COOR_3D","QUAD9"):
            current=s
            sections[current]=[]
        elif s=="FINSF":
            current=None
        elif current in sections and s:
            sections[current].append(s)
    return sections


def check(model, mesh_size):
    g={"radius_m":2.54,"length_m":0.508,"half_angle_rad":0.1}
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/"shell.mail"
        stats=generate_mesh(path,g,mesh_size,model)
        content=parse_mesh(path)
        coords={}
        for line in content["COOR_3D"]:
            name,*xyz=line.split()
            coords[name]=tuple(map(float,xyz))
        groups={key: " ".join(content[key]).split()
                for key in ("CENTER","HINGE","PILOT_NODES",
                             "FREE_EDGE_MID")}
        center=groups["CENTER"][0]
        assert center in groups["PILOT_NODES"]
        assert len(groups["CENTER"])==1
        assert len(groups["PILOT_NODES"])==stats["pilot_nodes"]
        assert len(coords)==stats["nodes"]
        assert math.isclose(coords[center][0],0.,abs_tol=1e-14)
        assert math.isclose(coords[center][1],0.,abs_tol=1e-14)
        assert math.isclose(coords[center][2],
            g["radius_m"]*(1-math.cos(g["half_angle_rad"])),
            abs_tol=1e-13)
        assert len(groups["HINGE"])==((2 if model=="full" else 1)*
                                     (2*stats["axial_elements"]+1))
        # Internal QUAD9 nodes must not appear in the arc-length control group.
        elements=[]
        lines=content["QUAD9"]
        for k in range(0,len(lines),2):
            first=lines[k].split()
            second=lines[k+1].split()
            elements.append(first[1:]+second)
        assert len(elements)==stats["QUAD9"]
        assert all(len(el)==9 for el in elements)
        internals={el[8] for el in elements}
        assert center not in internals
        # The loaded point must be a structural QUAD9 corner, not node 9.
        assert any(center in el[:4] for el in elements)
        assert internals.isdisjoint(groups["PILOT_NODES"])
        assert model=="quarter" or "SYM_AXIAL" not in content
        if model=="quarter":
            assert "SYM_AXIAL" in content and "SYM_CIRC" in content
        print(f"OK {model} MeshSize={mesh_size:g} m: {stats['QUAD9']} QUAD9, "
              f"{stats['pilot_nodes']} controllable nodes")


if __name__=="__main__":
    for variant in ("full","quarter"):
        for mesh_size in (0.05,0.025):
            check(variant,mesh_size)
