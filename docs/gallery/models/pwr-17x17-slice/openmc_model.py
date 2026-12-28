"""OpenMC model exported by RADIANT-Visual: 17×17 PWR fuel lattice.
The geometry is the drawn slice. Densities and compositions are TYPICAL VALUES, not from the papers: replace them before any calculation.
    python openmc_model.py        writes the model and draws the slice (needs OpenMC, docs.openmc.org)
"""
import openmc

m = {}
m["uo2"] = openmc.Material(name='UO2 fuel')
m["uo2"].set_density("g/cm3", 10.4)
m["uo2"].add_element("U", 1.0, enrichment=5.0)
m["uo2"].add_element("O", 2.0)
m["zircaloy"] = openmc.Material(name='Zircaloy-4')
m["zircaloy"].set_density("g/cm3", 6.56)
m["zircaloy"].add_element("Zr", 0.982, "wo")
m["zircaloy"].add_element("Sn", 0.0145, "wo")
m["zircaloy"].add_element("Fe", 0.0021, "wo")
m["zircaloy"].add_element("Cr", 0.001, "wo")
m["water"] = openmc.Material(name='Water, about 20 C')
m["water"].set_density("g/cm3", 0.998)
m["water"].add_element("H", 2, "ao")
m["water"].add_element("O", 1, "ao")
m["hot_water"] = openmc.Material(name='Water, PWR conditions')
m["hot_water"].set_density("g/cm3", 0.74)
m["hot_water"].add_element("H", 2, "ao")
m["hot_water"].add_element("O", 1, "ao")
m["water"].add_s_alpha_beta("c_H_in_H2O")
m["hot_water"].add_s_alpha_beta("c_H_in_H2O")


def pin(layers):
    """Universe of nested cylinders, coolant outside."""
    cells, inner = [], None
    for mat, r in layers:
        s = openmc.ZCylinder(r=r)
        cells.append(openmc.Cell(fill=m[mat], region=-s if inner is None else +inner & -s))
        inner = s
    cells.append(openmc.Cell(fill=m["hot_water"], region=+inner))
    return openmc.Universe(cells=cells)


pins = {
    'F': pin([('uo2', 0.4), ('zircaloy', 0.47)]),   # Fuel rod
    'G': pin([('water', 0.56), ('zircaloy', 0.61)]),   # Control rod guide tube
    'I': pin([('water', 0.56), ('zircaloy', 0.61)]),   # Instrument tube
    ".": openmc.Universe(cells=[openmc.Cell(fill=m["hot_water"])]),
}
rows = ["FFFFFFFFFFFFFFFFF", "FFFFFFFFGFFFFFFFF", "FFFGFFFFFFFFFGFFF", "FFFFFFFFFFFFFFFFF", "FFFFFFFFGFFFFFFFF", "FGFFFFFFFFFFFFFGF", "FFFFFFFFGFFFFFFFF", "FFFFFFFFFFFFFFFFF", "GFGFGFGFIFGFGFGFG", "FFFFFFFFFFFFFFFFF", "FFFFFFFFGFFFFFFFF", "FGFFFFFFFFFFFFFGF", "FFFFFFFFGFFFFFFFF", "FFFFFFFFFFFFFFFFF", "FFFGFFFFFFFFFGFFF", "FFFFFFFFGFFFFFFFF", "FFFFFFFFFFFFFFFFF"]
lattice = openmc.RectLattice()
lattice.lower_left = (-10.71, -10.71)
lattice.pitch = (1.26, 1.26)
lattice.universes = [[pins[c] for c in row] for row in rows]
lattice.outer = pins["."]

edge = openmc.model.RectangularPrism(21.42, 21.42, boundary_type="reflective")
root = openmc.Universe(cells=[openmc.Cell(fill=lattice, region=-edge)])

model = openmc.Model(geometry=openmc.Geometry(root), materials=openmc.Materials(m.values()))
plot = openmc.Plot()
plot.filename, plot.basis, plot.color_by = "slice", "xy", "material"
plot.origin, plot.width, plot.pixels = (0, 0, 0), (21.42, 21.42), (1000, 1000)
plot.colors = {m[k]: c for k, c in {'uo2': (217, 83, 74), 'zircaloy': (139, 151, 163), 'water': (191, 227, 247), 'hot_water': (159, 208, 238)}.items()}
model.plots = openmc.Plots([plot])

if __name__ == "__main__":
    model.plot_geometry()
