"""Writes the hand-authored sample spec for paper 1167010 (every quote is copied from the parsed text)."""
import json

def ev(q, page, figure=None):
    d = {"quote": q, "page": page}
    if figure:
        d["figure"] = figure
    return d

spec = {
 "paper": {"source": "1167010.pdf",
           "title": "Application of Framework for Integrating Safety, Security and Safeguards (3Ss) into the Design Of Used Nuclear Fuel Storage Facility",
           "authors": ["Badwan, Faris M.", "Demuth, Scott F"], "year": "2015", "report_number": "LA-UR-14-27045",
           "keywords": ["Safety", "Security", "Safeguards", "3Ss", "Used Nuclear Fuel", "Storage Facility"]},
 "summary": "This report proposes building safety, security and safeguards (the 3Ss) into the design of a used nuclear fuel storage facility from the start. It applies the idea to safeguards and security, picks the exit and entry control system as a system that serves both, and sets out its design requirements and a design workflow.",
 "generated_by": {"provider": "hand-authored sample", "model": "Claude", "date": "2026-12-27"},
 "key_facts": [
  {"label": "Pu-239 doorway monitor", "value": "0.5 g", "note": "behind 3 mm of brass, 90% confidence",
   "evidence": [ev("capable of detecting a minimum of 0.5 gram of Pu-239 encased in a minimum of 3 mm of brass at a 90% confidence limit", 16)]},
  {"label": "Maximum false alarm rate, SNM doorway monitors", "value": "< 0.1%", "note": "Pu-239, U-233 and U-235",
   "evidence": [ev("The false alarm rate should be less than 0.1%", 16)]},
  {"label": "Firearm and explosive detection rate", "value": "85% / 90%", "note": "explosives: at least 200 g",
   "evidence": [ev("should be capable of detecting with least an 85% effective detection rate", 17),
                ev("in a minimum amount of 200 grams least a 90% effective detection rate", 17)]},
  {"label": "Steps in the integration framework", "value": "5", "note": "from regulations to benefit assessment",
   "evidence": [ev("and 5) assessment of the integration and potential benefit", 6)]},
 ],
 "panels": [
  {"id": "framework", "type": "steps", "title": "The integration framework in five steps",
   "caption": "Safeguards and security requirements are brought together early in the design, before the layout is fixed.",
   "items": [
     {"title": "Find the rules", "text": "Identify the applicable regulatory requirements."},
     {"title": "Pick a shared system", "text": "Select a common system with both safeguards and security functions."},
     {"title": "Set criteria", "text": "Develop functional design criteria and design requirements for that system."},
     {"title": "Integrate", "text": "Identify and combine the dual safeguards and security design requirements."},
     {"title": "Assess", "text": "Assess the integration and its potential benefit."}],
   "evidence": [ev("1) identification of applicable regulatory requirements, 2) selection of a common system that share dual safeguard and security functions, 3) development of functional design criteria and design requirements for the selected system, 4) identification and integration of the dual safeguards and security design requirements, and 5) assessment of the integration and potential benefit", 6)]},

  {"id": "venn", "type": "venn3", "title": "Where safety, security and safeguards overlap (Figure 1)",
   "caption": "Each circle has its own goal. Functions in the overlaps serve more than one goal; the same six appear in all three.",
   "sets": [{"label": "Safety", "note": "Protection of Health, Safety of the Public and Environment", "color": "red"},
            {"label": "Safeguards", "note": "Deter, Theft, Misuse, Diversion", "color": "green"},
            {"label": "Security", "note": "Protect Against Sabotage, Malicious Acts and External Attacks", "color": "blue"}],
   "regions": {
     "center": ["Detection", "Monitoring", "MAAs", "VAs", "Operational Safety", "Locks & Keys"],
     "top_left": ["Process Monitoring", "Criticality Safety", "MAAs", "VAs", "Containment", "Radiation Detection", "Operational Safety", "Sampling", "Locks & Keys"],
     "top_right": ["Process Monitoring", "Radiation Monitoring and Detection", "Fire Protection", "Emergency Operation", "Operational Safety", "MAAs", "VAs", "Locks & Keys"],
     "bottom": ["Access Control", "Detection", "Monitoring", "Alarms", "Surveillance", "MAAs", "VAs", "Locks & Keys"]},
   "evidence": [
     ev("top circle is red/pink labeled Safety; left circle is green labeled Safeguards; right circle is blue/purple labeled Security", 24, "Figure 1"),
     ev("Protection of Health, Safety of the Public and Environment", 24, "Figure 1"),
     ev("Protect Against, Sabotage, Malicious Acts and External Attacks", 24, "Figure 1"),
     ev("Detection, Monitoring, MAAs, VAs, Operational Safety, Locks & Keys", 24, "Figure 1"),
     ev("Access Control, Detection, Monitoring, Alarms, Surveillance, MAAs, VAs, Locks & Keys", 24, "Figure 1"),
     ev("Process Monitoring, Criticality Safety, MAAs, VAs, Containment, Radiation Detection, Operational Safety, Sampling, Locks& Keys", 24, "Figure 1"),
     ev("Process Monitoring, Radiation Monitoring and Detection, Fire Protection, Emergency Operation, Operational Safety, MAAs, VAs, Locks &Keys", 24, "Figure 1")]},

  {"id": "regs", "type": "flow", "title": "From regulation to a system that serves both goals",
   "caption": "Two federal rules set the goals. A review of the regulatory guides led the authors to the access control system.",
   "nodes": [
     {"id": "r73", "label": "10 CFR 73: Physical Protection", "sub": "Security design features, minimal reliance on operational programs", "color": "blue", "layer": 0, "order": 0},
     {"id": "r74", "label": "10 CFR 74: Material Control and Accounting", "sub": "Safeguards features to deter, prevent and detect loss or theft", "color": "green", "layer": 0, "order": 1},
     {"id": "rg53", "label": "Regulatory Guide 5.53", "sub": "Guides that apply to an independent spent fuel storage installation", "layer": 0, "order": 2},
     {"id": "acs", "label": "Exit and Entry Control System", "sub": "For protected areas, vital areas and material access areas. Shared safeguards and security function.", "kind": "output", "layer": 1, "order": 0},
     {"id": "rg527", "label": "RG 5.27: SNM Doorway Monitors", "layer": 1, "order": 1},
     {"id": "rg57", "label": "RG 5.7: Entry/Exit Control", "layer": 1, "order": 2},
     {"id": "rad", "label": "Radiation detection", "sub": "SNM doorway monitors", "kind": "input", "layer": 2, "order": 1},
     {"id": "met", "label": "Metal and explosive detection", "kind": "input", "layer": 2, "order": 2}],
   "edges": [{"from": "r73", "to": "acs", "label": "security goal"}, {"from": "r74", "to": "acs", "label": "safeguards goal"},
             {"from": "rg53", "to": "rg527"}, {"from": "rg53", "to": "rg57"},
             {"from": "acs", "to": "rad"}, {"from": "acs", "to": "met"},
             {"from": "rg527", "to": "rad"}, {"from": "rg57", "to": "met"}],
   "evidence": [
     ev("to analyze and establish the security design features that provide minimal reliance on operational program to protect against the design basis threats of theft or diversion of strategic special nuclear materials and radiological sabotage at an early stage", 13),
     ev("to analyze and establish, at early stage, safeguard features that provide minimal reliance on operational programs to deter, prevent, detect loss or theft or sabotage, or unlawful diversion or unauthorized production of special nuclear materials", 13),
     ev("Exit and Entry Control System for Protected Areas, (PAs), VAs, and MAAs was selected. The system shares safeguards and security function", 13),
     ev("Regulatory Guide 5.53 identifies the following regulatory guides as applicable to the Access Control System", 14),
     ev("The system consists of two separate systems: radiation detection and metal and explosive detection system", 14)]},

  {"id": "fig4", "type": "flow", "title": "The design workflow (Figure 4)",
   "caption": "Both branches share the same three early steps, merge into one set of dual-function requirements, and are revised until the performance assessment is passed.",
   "nodes": [
     {"id": "phys", "label": "Physical Security", "sub": "10 CFR 73", "color": "blue", "layer": 0, "order": 0},
     {"id": "safe", "label": "Safeguards (MC&A)", "sub": "10 CFR 74", "color": "green", "layer": 0, "order": 1},
     {"id": "pg1", "label": "Performance Goal", "color": "blue", "layer": 1, "order": 0},
     {"id": "pg2", "label": "Performance Goal", "color": "green", "layer": 1, "order": 1},
     {"id": "fdc1", "label": "Functional Design Criteria", "color": "blue", "layer": 2, "order": 0},
     {"id": "guides", "label": "Regulatory Guides, NUREGs, BTP, Codes and Standards", "color": "purple", "layer": 3, "order": 1},
     {"id": "fdc2", "label": "Functional Design Criteria", "color": "green", "layer": 2, "order": 1},
     {"id": "dr1", "label": "Design Requirements", "color": "blue", "layer": 3, "order": 0},
     {"id": "dr2", "label": "Design Requirements", "color": "green", "layer": 3, "order": 2},
     {"id": "integ", "label": "Integration of Design Requirements (Dual Function)", "color": "red", "layer": 4},
     {"id": "sam", "label": "Security Assessment Methods", "color": "blue", "layer": 5, "order": 0},
     {"id": "conc", "label": "Conceptual Design", "layer": 5, "order": 1},
     {"id": "sfm", "label": "Safeguards Assessment Methods", "color": "green", "layer": 5, "order": 2},
     {"id": "ts1", "label": "Trade Studies", "layer": 6, "order": 0},
     {"id": "prel", "label": "Preliminary Design", "layer": 6, "order": 1},
     {"id": "ts2", "label": "Trade Studies", "layer": 6, "order": 2},
     {"id": "fin", "label": "Final Design", "layer": 7},
     {"id": "perf", "label": "Performance Assessment", "kind": "decision", "layer": 8},
     {"id": "opt", "label": "Final Design Optimized and Harmonized", "kind": "output", "layer": 9}],
   "edges": [
     {"from": "phys", "to": "pg1"}, {"from": "safe", "to": "pg2"}, {"from": "pg1", "to": "fdc1"}, {"from": "pg2", "to": "fdc2"},
     {"from": "fdc1", "to": "dr1"}, {"from": "fdc2", "to": "dr2"},
     {"from": "guides", "to": "integ"}, {"from": "dr1", "to": "integ"}, {"from": "dr2", "to": "integ"},
     {"from": "integ", "to": "conc"}, {"from": "sam", "to": "conc"}, {"from": "sfm", "to": "conc"},
     {"from": "conc", "to": "prel"}, {"from": "ts1", "to": "prel"}, {"from": "ts2", "to": "prel"},
     {"from": "prel", "to": "fin"}, {"from": "fin", "to": "perf"},
     {"from": "perf", "to": "opt", "label": "YES"},
     {"from": "perf", "to": "fin", "label": "NO", "style": "loop", "side": "left"},
     {"from": "perf", "to": "fin", "label": "NO", "style": "loop", "side": "right"},
     {"from": "guides", "to": "dr1", "style": "link"}, {"from": "guides", "to": "dr2", "style": "link"}],
   "evidence": [
     ev("Physical Security → Performance Goal → Functional Design Criteria → Design Requirements; Safeguards (MC&A) → Performance Goal → Functional Design Criteria → Design Requirements", 27, "Figure 4"),
     ev("Central vertical (blue arrows): Integration → Conceptual Design → Preliminary Design → Final Design → Performance Assessment → (YES) Final Design Optimized and Harmonized", 27, "Figure 4"),
     ev("“NO” branches loop back (black arrows) to “Final Design” from both left and right", 27, "Figure 4"),
     ev("Central purple “Regulatory Guides…” box connects bidirectionally (horizontal arrows) to both “Functional Design Criteria” boxes and to both “Design Requirements” boxes", 27, "Figure 4"),
     ev("“Security Assessment Methods” and “Safeguards Assessment Methods” also feed (black arrows) into “Conceptual Design”; “Trade Studies” feed into “Preliminary Design” from both sides", 27, "Figure 4")]},

  {"id": "fig23", "type": "flow", "title": "The design loop behind Figures 2 and 3",
   "caption": "Security (Figure 2) and safeguards (Figure 3) follow the same loop. Where the two figures differ, both versions are shown.",
   "nodes": [
     {"id": "dobj", "label": "Define Objectives", "sub": "Identify Threats. Select Set of Scenarios.", "color": "blue", "layer": 0},
     {"id": "std", "label": "Top-center source", "sub": "Fig 2: Standard Set of Site and Security Characteristics. Fig 3: SNM Form, Enrichment, Quantity, Process Units", "color": "green", "layer": 1, "order": 0},
     {"id": "chr", "label": "Characterize Facility Design", "layer": 1, "order": 1},
     {"id": "dcert", "label": "Design Certification", "sub": "Fig 2: Emphasis on Delay. Fig 3: Emphasis on Deter, Prevent Theft, Diversion", "color": "green", "layer": 2, "order": 0},
     {"id": "dss", "label": "Design Security System (Fig 2) or Design Safeguards System (Fig 3)", "layer": 2, "order": 1},
     {"id": "inp", "label": "Design inputs", "sub": "Fig 2: High Assurance – DBT, Mitigation Measures. Fig 3: SNM Movement Vantage Points, Safeguards Systems", "color": "orange", "layer": 2, "order": 2},
     {"id": "ev", "label": "(Evaluation) Objectives Met?", "kind": "decision", "layer": 3},
     {"id": "col", "label": "COL Application", "sub": "Fig 2: Detection, Delay, Response Assessment. Fig 3: Detection, Recovery, Response Assessment", "color": "purple", "layer": 4}],
   "edges": [{"from": "dobj", "to": "chr"}, {"from": "std", "to": "dcert"}, {"from": "chr", "to": "dss"},
             {"from": "dcert", "to": "dss", "style": "dashed"}, {"from": "inp", "to": "dss"},
             {"from": "dss", "to": "ev"}, {"from": "ev", "to": "col", "style": "dashed"}],
   "groups": [{"label": "Central workflow", "nodes": ["chr", "dss", "ev"], "color": "orange"}],
   "evidence": [
     ev("Central gray boxes inside dashed ellipse (left→right): “Characterize Facility Design” → “Design Security System” → “(Evaluation) Objectives Met?”", 25, "Figure 2"),
     ev("“Design Certification” with subtext “Emphasis on: Delay”", 25, "Figure 2"),
     ev("“COL Application:” with subtext “Detection, Delay, Response Assessment”", 25, "Figure 2"),
     ev("“Design Certification” with subtext “Emphasis on: Deter, Prevent Theft, Diversion”", 26, "Figure 3"),
     ev("“COL Application:” with subtext “Detection, Recovery, Response Assessment”", 26, "Figure 3"),
     ev("“SNM Form, Enrichment, Quantity, Process Units”", 26, "Figure 3"),
     ev("“Standard Set of Site and Security Characteristics”", 25, "Figure 2")]},

  {"id": "fig23t", "type": "table", "title": "Figure 2 and Figure 3 side by side",
   "caption": "Highlighted rows are where the safeguards figure differs from the security figure.",
   "columns": ["Element", "Figure 2: security", "Figure 3: safeguards"],
   "rows": [
     {"cells": ["Design step", "Design Security System", "Design Safeguards System"], "diff": True},
     {"cells": ["Design Certification emphasis", "Delay", "Deter, Prevent Theft, Diversion"], "diff": True},
     {"cells": ["COL Application emphasis", "Detection, Delay, Response Assessment", "Detection, Recovery, Response Assessment"], "diff": True},
     {"cells": ["Top-center input", "Standard Set of Site and Security Characteristics", "SNM Form, Enrichment, Quantity, Process Units"], "diff": True},
     {"cells": ["Define Objectives", "Identify Threats; Select Set of Scenarios", "Identify Threats; Select Set of Scenarios"], "diff": False},
     {"cells": ["Final check", "(Evaluation) Objectives Met?", "(Evaluation) Objectives Met?"], "diff": False}],
   "evidence": [
     ev("“Design Certification” with subtext “Emphasis on: Delay”", 25, "Figure 2"),
     ev("“Design Certification” with subtext “Emphasis on: Deter, Prevent Theft, Diversion”", 26, "Figure 3"),
     ev("“COL Application:” with subtext “Detection, Delay, Response Assessment”", 25, "Figure 2"),
     ev("“COL Application:” with subtext “Detection, Recovery, Response Assessment”", 26, "Figure 3"),
     ev("(1) “Characterize Facility Design” → (2) “Design Safeguards System” → (3) “(Evaluation) Objectives Met?”", 26, "Figure 3")]},

  {"id": "snm", "type": "table", "title": "What an SNM doorway monitor must detect",
   "caption": "Typical requirements from Regulatory Guide 5.27 for the radiation detection half of the access control system.",
   "columns": ["Material", "Minimum quantity", "Shielding", "Confidence limit", "False alarm rate", "Condition"],
   "numeric_cols": [1, 3, 4],
   "rows": [
     ["Plutonium (Pu-239)", "0.5 g", "3 mm of brass or more", "90%", "< 0.1%", "-"],
     ["Uranium-233", "1 g (7-10 ppm U-232)", "3 mm of brass or more", "90%", "< 0.1%", "Within 4 hours of removal of all decay products"],
     ["Uranium-235", "3 g (in uranium enriched to 20% or more)", "3 mm of brass or more", "50%", "< 0.1%", "-"]],
   "evidence": [
     ev("A doorway monitor used to detect plutonium should be capable of detecting a minimum of 0.5 gram of Pu-239 encased in a minimum of 3 mm of brass at a 90% confidence limit. The false alarm rate should be less than 0.1%", 16),
     ev("A doorway monitor used to detect U-233 should be capable of detecting within 4 hours of removal of all decay products a minimum of 1 gram of U-233 containing between 7 and 10 pmm of U-232 encased in a minimum of 3 mm of brass at 90% confidence limit", 16),
     ev("A doorway monitor used to detect U-235 should be capable of detecting a minimum of 3 grams of U-235 contained in uranium enriched to 20% or more in U-235 isotope encased in a minimum of 3 mm of brass at a 50% confidence limit", 16)]},

  {"id": "detect", "type": "bars", "width": "half", "title": "Required detection performance",
   "caption": "Detection rates for the metal and explosive detectors, and confidence limits for the SNM monitors.",
   "scale": "linear", "unit": "%", "axis_max": 100,
   "items": [
     {"label": "Firearm (metal) detector", "value": 85, "note": "effective detection rate", "group": "Detection rate"},
     {"label": "Explosive detector", "value": 90, "note": "at least 200 g", "group": "Detection rate"},
     {"label": "SNM monitor: Pu-239", "value": 90, "note": "confidence limit", "group": "Confidence limit"},
     {"label": "SNM monitor: U-233", "value": 90, "note": "confidence limit", "group": "Confidence limit"},
     {"label": "SNM monitor: U-235", "value": 50, "note": "confidence limit", "group": "Confidence limit"}],
   "evidence": [
     ev("should be capable of detecting with least an 85% effective detection rate", 17),
     ev("in a minimum amount of 200 grams least a 90% effective detection rate", 17),
     ev("at a 90% confidence limit", 16), ev("at 90% confidence limit", 16), ev("at a 50% confidence limit", 16)]},

  {"id": "falsealarm", "type": "bars", "width": "half", "title": "Highest allowed false alarm rate",
   "caption": "Each step down the chart is ten times stricter. The log scale keeps all three visible.",
   "scale": "log", "unit": "%",
   "items": [
     {"label": "Firearm (metal) detector", "value": 10, "group": "Maximum rate"},
     {"label": "Explosive detector", "value": 1, "group": "Maximum rate"},
     {"label": "SNM doorway monitors", "value": 0.1, "note": "Pu-239, U-233, U-235", "group": "Maximum rate"}],
   "evidence": [
     ev("The false alarm rate should not exceed 10% when the detector sensitivity is adjusted to this detection level", 17),
     ev("Explosive detectors false alarm rate should not exceed 1% when the detector sensitivity is adjusted to this detection level", 18),
     ev("The false alarm rate should be less than 0.1%", 16)]},
 ]
}
json.dump(spec, open("1167010.spec.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print("panels:", len(spec["panels"]), "| evidence quotes:", sum(len(p["evidence"]) for p in spec["panels"]) + sum(len(f["evidence"]) for f in spec["key_facts"]))
