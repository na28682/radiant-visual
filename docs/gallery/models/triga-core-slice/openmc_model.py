"""OpenMC model exported by RADIANT-Visual: TRIGA fuel and control slice.
The geometry is the drawn slice. Densities and compositions are TYPICAL VALUES, not from the papers: replace them before any calculation.
    python openmc_model.py        writes the model and draws the slice (needs OpenMC, docs.openmc.org)
"""
import openmc

m = {}
m["uzrh"] = openmc.Material(name='U-ZrH fuel (TRIGA type, 8.5 wt% U)')
m["uzrh"].set_density("g/cm3", 6.0)
m["uzrh"].add_element("U", 0.085, "wo", enrichment=70)
m["uzrh"].add_element("Zr", 0.899, "wo")
m["uzrh"].add_element("H", 0.016, "wo")
m["ss304"] = openmc.Material(name='Stainless steel 304')
m["ss304"].set_density("g/cm3", 7.94)
m["ss304"].add_element("Fe", 0.695, "wo")
m["ss304"].add_element("Cr", 0.19, "wo")
m["ss304"].add_element("Ni", 0.095, "wo")
m["ss304"].add_element("Mn", 0.02, "wo")
m["water"] = openmc.Material(name='Water, about 20 C')
m["water"].set_density("g/cm3", 0.998)
m["water"].add_element("H", 2, "ao")
m["water"].add_element("O", 1, "ao")
m["aluminum"] = openmc.Material(name='Aluminium')
m["aluminum"].set_density("g/cm3", 2.7)
m["aluminum"].add_element("Al", 1, "ao")
m["water"].add_s_alpha_beta("c_H_in_H2O")


def pin(layers):
    """Universe of nested cylinders, coolant outside."""
    cells, inner = [], None
    for mat, r in layers:
        s = openmc.ZCylinder(r=r)
        cells.append(openmc.Cell(fill=m[mat], region=-s if inner is None else +inner & -s))
        inner = s
    cells.append(openmc.Cell(fill=m["water"], region=+inner))
    return openmc.Universe(cells=cells)


pins = {
    'F': pin([('uzrh', 1.778), ('ss304', 1.8288)]),   # Standard TRIGA fuel element
    'C': pin([('uzrh', 1.6637), ('ss304', 1.7145)]),   # Fuel-follower control rod
    ".": openmc.Universe(cells=[openmc.Cell(fill=m["water"])]),
}
rings = ["F", "FFFFFF", "FFFFFCFFFFFF"]      # from the centre outwards, clockwise from the top
lattice = openmc.HexLattice()
lattice.center = (0.0, 0.0)
lattice.pitch = (4.2,)
lattice.orientation = "y"
lattice.universes = [[pins[c] for c in ring] for ring in reversed(rings)]
lattice.outer = pins["."]

inside = openmc.ZCylinder(r=13)
edge = openmc.ZCylinder(r=13.5, boundary_type="vacuum")
root = openmc.Universe(cells=[openmc.Cell(fill=lattice, region=-inside), openmc.Cell(fill=m["aluminum"], region=+inside & -edge)])

model = openmc.Model(geometry=openmc.Geometry(root), materials=openmc.Materials(m.values()))
plot = openmc.Plot()
plot.filename, plot.basis, plot.color_by = "slice", "xy", "material"
plot.origin, plot.width, plot.pixels = (0, 0, 0), (27, 27), (1000, 1000)
plot.colors = {m[k]: c for k, c in {'uzrh': (201, 96, 58), 'ss304': (109, 123, 136), 'water': (191, 227, 247), 'aluminum': (184, 194, 204)}.items()}
model.plots = openmc.Plots([plot])

if __name__ == "__main__":
    model.plot_geometry()
