"""The visual styles offered for FLUX pictures.

Each has words for a free picture (`scene`, used for concepts) and for a labelled one (`sheet`, used for diagrams, charts,
tables and redrawn figures, where the labels must stay readable). The first look is the default.
"""


def _look(name, group, hint, scene, sheet):
    return {"name": name, "group": group, "hint": hint, "scene": scene, "sheet": sheet}


LOOKS = {
    "general": _look("General", "General", "Clear and simple, for any reader",
                     "Clean modern editorial illustration, simple recognisable shapes, soft light, calm colours, uncluttered background.",
                     "Clean modern explanatory graphic, simple shapes, plenty of white space, calm blue and warm accent colours, white background."),
    "diagram": _look("Diagram", "General", "Boxes, arrows and flow",
                     "Clear conceptual diagram: the main elements as simple shapes joined by arrows that show how it works, flat colours, white background.",
                     "Clear flat diagram with evenly aligned boxes, thin connectors and arrows, two or three flat colours, white background."),
    "sketch": _look("Sketch", "General", "Hand-drawn, like a notebook",
                    "Hand-drawn pencil and ink sketch in an engineer's notebook, confident lines, light hatching, off-white paper.",
                    "Hand-drawn ink sketch in an engineer's notebook on off-white paper, confident lines, neat and fully legible hand lettering."),
    "infographic": _look("Infographic", "General", "Bold icons for slides and posters",
                         "Bold flat infographic picture, large icons and shapes, strong colour blocks, high contrast.",
                         "Bold flat infographic for a slide or poster, large icons, strong colour blocks, high contrast, big readable lettering."),
    "photo": _look("Realistic", "General", "As if photographed",
                   "Photorealistic image in its real setting, realistic materials, natural light, high detail.",
                   "Photorealistic exhibition panel on a wall showing this graphic, evenly lit, seen straight on, lettering sharp and readable."),
    "cad": _look("CAD model", "Technical", "Shaded 3D assembly",
                 "Shaded 3D CAD model of a mechanical assembly as seen in SolidWorks or CATIA, isometric view, visible part edges, each part a "
                 "distinct matte colour, machined surfaces with fillets, chamfers, flanges, bolts and welds, plain light grey background.",
                 "Graphic built from shaded 3D CAD solids in isometric view, visible edges, matte colours, light grey background, labels flat and facing the viewer."),
    "exploded": _look("Exploded view", "Technical", "Parts pulled apart in order",
                      "Exploded-view 3D CAD model, isometric, parts separated along their assembly axis in the right order with thin dashed "
                      "alignment lines, visible edges, bolts and seals shown, plain light grey background.",
                      "Exploded isometric graphic: each element a separate layer or solid, spaced along thin dashed alignment lines, light grey background, labels facing the viewer."),
    "cutaway": _look("Cutaway", "Technical", "Sliced open to show the inside",
                     "3D CAD model with a clean quarter section cut away to show the inside, cut faces hatched and coloured by part, wall "
                     "thicknesses and internal flow paths visible, plain light grey background.",
                     "Section-view technical graphic, elements shown as cut solids with hatched faces, light grey background, clear labels with leader lines."),
    "drawing": _look("Engineering drawing", "Technical", "Front, top and side views",
                     "2D mechanical engineering drawing on a white sheet: front, top, side and section views in aligned orthographic projection "
                     "plus a small isometric view, black linework, centre lines, hidden lines and section hatching.",
                     "Engineering drawing sheet: thin exact black linework, consistent line weights, squared alignment, thin border, white background."),
    "blueprint": _look("Blueprint", "Technical", "White lines on blue",
                       "Engineering blueprint, fine white linework on deep blue paper, orthographic and section views.",
                       "Engineering blueprint, fine white linework and white lettering on deep blue paper with a faint grid."),
    "schematic": _look("Process schematic", "Technical", "Pipes, valves and equipment",
                       "Process schematic in the style of a piping and instrumentation diagram: vessels, pumps, valves and heat exchangers as standard "
                       "symbols joined by straight pipe runs with flow arrows, white background.",
                       "Process schematic in the style of a piping and instrumentation diagram, standard equipment symbols, straight right-angled lines, white background."),
    "wireframe": _look("Analysis mesh", "Technical", "Simulation look, not a real analysis",
                       "3D assembly shown as a finite element mesh, clean regular elements, smooth stress-style colour contours as a visual "
                       "effect only, plain light grey background.",
                       "Graphic drawn over a fine finite element mesh, blue to red contour colours as decoration only, light grey background, clear labels."),
}
DEFAULT = next(iter(LOOKS))
HARDWARE = {"cad", "exploded", "cutaway", "drawing", "blueprint", "wireframe"}      # looks that show an assembly


def get(key):
    return LOOKS.get(key) or LOOKS[DEFAULT]
