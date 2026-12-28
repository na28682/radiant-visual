# RADIANT-Visual

**The visual companion to [RADIANT-LLM](https://github.com/SmartLabNuclear/RADIANT_LLM).** RADIANT-LLM answers questions about nuclear engineering papers in words, with
citations. RADIANT-Visual turns the same papers, and RADIANT-LLM's own answers, into pictures, exact diagrams and 3D models.

Turns a parsed research paper into a page of diagrams, charts and tables, with the source passage for every panel.
It reads the output of the Visual Parser (`01_chunks_kb.jsonl`, `02_visuals_kb.jsonl`, `03_metadata_kb.jsonl`),
asks a model to describe the paper as a structured "visual spec", checks the spec against the paper's own text,
and draws it as one self-contained HTML file. Python standard library only: nothing to install.

![Home screen](docs/gallery/screenshots/home.png)

See the [gallery](docs/gallery/README.md) for test pictures and 3D models, or open `examples/1167010.html`.

**About that example.** The sample spec for paper 1167010 was written by hand (by Claude, from the parsed text), not
produced by a live model call. It shows what the renderer and the checker do. It does not show how well GPT or Gemini
will do the extraction. That has to be tested (see "Testing a model").

## Chat app: questions and ideas in, FLUX pictures out

```bash
python3 -m radiant_visual chat --kb /path/to/parser/output          # then open http://127.0.0.1:8070
```

`--kb` is optional: without it the app opens the last database used, or lets you enter one.

- **Sources** (left column): the folder that holds your parsed papers, as in RADIANT-LLM. Load another folder at any time, and tick the
  papers to use. Only ticked papers are searched.
- **Questions first**: before anything is drawn, the language model reads the closest passages and asks up to 4 short questions, with options from
  the papers. The more specific the request, the fewer it needs. You then confirm the style, the output and the price. No FLUX credits are used until you press the button.
- **Output**: a FLUX picture, or an exact drawing that uses no credits. Your wording sets the first choice ("bar chart", "exact values" or "poster"), and you can change it.
- **Explain the research**: answers a question with FLUX drawings of what the papers say. Each has an exact version to check it against.
- **Styles**: pick how pictures look before you ask, and change any picture afterwards. General: General (default), Diagram, Sketch,
  Infographic, Realistic. Technical: CAD model, Exploded view, Cutaway, Engineering drawing, Blueprint, Process schematic, Analysis mesh.
  They apply to answers, concepts and redrawn figures; on the command line use `--look`. They are defined in `radiant_visual/looks.py`.
- **Design a concept**: draws your idea as one concept that starts from passages and figures in the ticked papers.
  With a language model, a concept about hardware has a parts list (function, material, size, connections), which can be saved as CSV. A part
  is marked "In the quotes" only when its name, material and size are found in the quoted passages; everything else is "Assumed".
  The result is a picture, not CAD geometry. Use Build in 3D for a model with dimensions. The mesh style is not an analysis.
- **Build in 3D**: makes a real model instead of a picture, and uses no FLUX credits. See "Build in 3D" below.
- **Find figures**: each answer lists the parsed figures that match the question. If you give the folder of original PDFs under Sources, the original page
  opens beside it. Figures are matched on their parsed descriptions, not on the page image.
- **Redraw a figure**: "figures to redraw" under a paper lists its parsed figures. FLUX draws the one you pick from its description, not from
  the original image, so compare it with the page.

With only `BFL_API_KEY`, ideas and figure redraws work on every paper; without a language model the closest passages go straight to FLUX.
Asking your own questions also needs a language model.

- It indexes every parsed paper (about 10 seconds and 650 MB of memory for 308 papers), then answers each question by
  searching the papers, asking the model to draw the answer, and checking the result against the text.
- Follow-up questions are suggested under each answer.
- **No language model** (the default choice in the window) answers a handful of questions about paper 1167010 from the sample spec
  with no key and no model. Use it to try the window. Any other question shows the fallback below.
- **Real models:** set a key (see "Using a model"), pick the language model, then its version. The version list comes from your own account or local server.
- **Always visual.** Panels that cannot be backed by a quote are dropped. If none survive, or the model reply is unusable,
  the answer is a table of the closest passages (with page numbers) instead of an invented diagram.
- Each answer has an "Open as a page" link that saves it as a standalone HTML file in the `out` folder.

How a question is answered: BM25 search over all passages and figure descriptions (`retrieve.py`) -> prompt with the top
passages (`answer.py`) -> JSON reply -> validation and quote check (`spec.py`, `grounding.py`) -> one repair attempt ->
panels drawn (`render/`). A prompt is about 2,000 tokens.

## Working with RADIANT-LLM

Both apps read the same Visual-Parser knowledge base. When the RADIANT_LLM folder is on the same computer, the **RADIANT-LLM** tab adds:

- **Domain skills**: RADIANT-LLM's six skills (safety, security, safeguards, Gen IV reactors, digital twins, regulation) guide the language model here too.
  Up to three that fit the request are used, and each answer names them. They are background only: they are never quoted, cited or used for numbers.
  A skill file that no longer matches RADIANT-LLM's manifest is not used. "Full context" and "Chat only" work as they do there.
- **Turn an answer into a visual**: lists recent RADIANT-LLM answers that cite papers. Choosing one uses its text as context and starts from the papers it cited.
  What is drawn is still checked against the papers, not against the answer.
- The light and dark themes use RADIANT-LLM's colours.

The folder is found at `~/RADIANT_LLM`, or set `RADIANT_LLM_DIR`. It is only read, never changed, and its skill text is not part of this repository.
The skills and the chosen answer are sent to whichever language model you pick, so choose a local one to keep them on your machine.

## Build in 3D

```bash
uv pip install --python .venv/bin/python ".[cad]"       # CadQuery, and the PDF page viewer
```

- **Parts and assemblies.** The language model describes the parts as data (shape, size, position), never as code, and CadQuery builds them. You can turn the
  model, pull it apart, cut it open and hide parts. Downloads: STEP for CAD programs, STL, and the CadQuery script. A drawing sheet with sections is included.
- **Model check.** The app measures the built solids: parts that overlap, parts that touch nothing, and dimensions that differ from the ones stated.
  Faults go back to the language model, for up to 4 tries in all. Anything left is listed under the model.
- **Core and fuel slices.** Ask for a slice, lattice or pin layout and the app draws it to scale and gives an OpenMC script. This part does not need CadQuery.
  The app counts the pins in the drawing and compares them with the counts stated in the papers. A standard 17 by 17 assembly uses the known guide tube positions.
  Material compositions in the script are typical values, not from the papers. Replace them before any calculation.
- A dimension is marked "In the quotes" only when it is found in the quoted passages. The rest are listed as assumptions. A model is a starting point
  for an engineer: nothing about strength, heat, criticality or shielding has been analysed.
- A build takes about a minute, a slice about 15 seconds.

## LangChain RAG pipeline (optional)

```bash
python3 -m venv .venv && .venv/bin/pip install ".[langchain]"      # Python 3.11 or newer, about 1 GB
./run.sh --kb /path/to/parser/output                              # uses .venv when it exists
```

```
question -> EnsembleRetriever (BM25 keywords + Chroma vectors) -> prompt | ChatOpenAI | text -> quote check -> FLUX
```

- Vector search finds passages by meaning. It reads the `kb_vector_store` folder RADIANT-LLM builds next to the parsed papers, so nothing is
  embedded again. A folder without one still works, with keyword search only.
- Queries are embedded on your machine with `BAAI/bge-base-en-v1.5`, the model RADIANT-LLM's local setting uses. A store built with another
  model needs `RADIANT_LOCAL_EMBEDDING_MODEL` set to match, or its results are meaningless.
- The store is copied to `vector_cache` in the output folder and only the copy is opened, so RADIANT-LLM's files are never changed.
- "Search" in the question box switches between LangChain and the built-in search. The quote check, repair step and FLUX are the same for both.
- The code is in `radiant_visual/rag.py`. Without the packages, the app runs as before on the standard library.

## Run it the RADIANT-LLM way (Docker, .env, local models)

Same conventions as RADIANT-LLM and Visual-Parser: one `.env`, a Docker Compose file, a mounted KB folder.

```bash
cp .env.example .env        # add a key, or use a local model; set KB_DIR to your Visual-Parser output folder
./start.sh                  # builds the image, serves http://localhost:8070
```

- Keys and settings are read from `RADIANT_VISUAL_ENV_FILE`, then `/env/.env`, then `./.env`. Real environment variables win.
- Model providers: `openai` (or Portkey), `gemini`, and local `ollama` and `vllm` (the Grace HPRC tunnel, via `VLLM_BASE_URL`).
  The local ones keep the paper text on your machine, in line with RADIANT-LLM's local-first rule.
- `pip install .` also gives a `radiant-visual` command. There are no dependencies to install.

## Pictures by Black Forest Labs (FLUX)

Set `BFL_API_KEY` (in `.env` or the environment) and FLUX draws the main picture of every panel in `chat`, `serve`, `make` and
`render`: flowcharts, Venn diagrams, bar charts, steps and tables. Each panel is one image and costs BFL credits.

- Turn it off with the "FLUX images" box in the chat window, or `--no-flux` for `make` and `render`. Without a key, the exact drawings are shown.
- In the chat, each FLUX picture appears when it is ready. Buttons above it switch between the FLUX
  picture, the exact version, and both side by side. Under it you can redraw, ask for a different look, or save it. The question box shows the credits spent since the page was opened.
- Each question or idea gets one picture. If the language model returns more, the one with the best-matched quotes and numbers is kept.
- Every new picture is also saved with a readable name in `out/pictures`.
- Pictures are kept in `flux_cache` in the output folder. The same panel with the same model is not paid for twice, except when you redraw.
- Answers are saved in the output folder and listed under "History", also after a restart.
- The default model is `flux-2-pro`, chosen for its price. `flux-2-flex` is made for text in pictures and costs more.
  Pictures are 1152x864, just under 1 megapixel, because BFL bills by the megapixel, rounded up.
  Change the model with `BFL_MODEL` or `--flux-model` (`flux-2-flex`, `flux-3-image`, `flux-3.1-image`). `BFL_API_BASE` sets EU or US routing.
- The panel's labels, numbers and short texts are sent to Black Forest Labs, even when the language model is local. Turn FLUX off
  for papers that must stay on your machine.

**The picture check helps but does not prove a picture is right.** An image model can misspell a label, change a number or misplace an arrow. When a
language model that reads images is set, it lists what it sees in the picture without being told what should be there. The app then compares that list with the
request: labels, numbers, arrows, bar lengths, visible parts and stray lettering. "Fix these faults" redraws once with corrections and shows its price first.
The reader can miss things, so for exact values use the exact version, drawn from the extracted data, which folds open below each picture.
If FLUX fails on a panel, the exact version is shown instead. The passage list shown when nothing can be backed by a quote is not drawn.

## Quick start

```bash
cd radiant_visual_project                       # the folder containing this README
python3 -m radiant_visual list --kb /path/to/parser/output
python3 -m radiant_visual render --kb /path/to/parser/output --spec examples/1167010.spec.json --out out/1167010.html
python3 -m radiant_visual check  --kb /path/to/parser/output --spec examples/1167010.spec.json
```

`--kb` is a Visual Parser output folder. Repeat it to merge several (later folders win per paper):
`--kb ~/KB_250Sources_output --kb ~/radiant-benchmark/parse_all/out`.

## Using a model

```bash
# OpenAI directly
export OPENAI_API_KEY=...
# or through Portkey (same rule as the Visual Parser: used when OPENAI_API_KEY is empty)
export PORTKEY_API_KEY=...  PORTKEY_OPENAI_PROVIDER_SLUG=...
# or Gemini
export GEMINI_API_KEY=...

python3 -m radiant_visual make --kb /path/to/output --paper 1167010.pdf --provider openai --out out/1167010.html --spec-out out/1167010.spec.json
python3 -m radiant_visual make --kb /path/to/output --paper 1167010.pdf --provider gemini --model gemini-3.1-pro-preview --focus "the design workflow"
```

Options: `--model`, `--focus "topic"` (what to concentrate on; also steers which pages are sent for long papers),
`--strict` (drop panels none of whose quotes were found), `--max-chars` (text sent to the model, default 120000).
Keys are only read from the environment and are never written to any output.

Web app: `python3 -m radiant_visual serve --kb /path/to/output` then open http://127.0.0.1:8070 .

## How it works

1. **Context.** The paper's text and figure descriptions are labelled by PDF page. Long papers are trimmed by relevance.
2. **Extraction.** The model returns one JSON object (the "visual spec", see `radiant_visual/spec.py`) with 5 to 9 panels.
   Panel types: `steps`, `venn3`, `flow` (flowchart), `bars` (linear or log), `table`. Each panel lists evidence:
   short word-for-word quotes with their PDF page.
3. **Checking.** Every quote is looked up in the paper's parsed text (exact, close, wrong page, or not found). Every
   number drawn in a chart, table or key fact must appear in that panel's quotes. If something fails, the problems are
   sent back to the model once for repair.
4. **Drawing.** The page is built from the spec with no model involved: the layout code positions the nodes and edges,
   so labels and numbers are exactly what the spec says. Title, authors and report number come from the parsed metadata,
   not from the model.

## What the check does and does not prove

- It proves that each quote exists in the parsed text, and that each drawn number is in its quotes.
- It does not prove that the arrows in a flowchart or the groupings in a Venn diagram are right. Those are the model's
  reading of the paper, and a person should review them. The quotes beside each panel are there to make that quick.
- If the parser misread a figure (for example when its vision step failed on a page), the figure description is wrong
  and the check will not notice. Check against the original figure for anything important.

## Testing a model

Use your benchmark habits: pick 3 to 5 papers, generate pages with each model, and score each page. Starting points that
map onto your metrics: the share of quotes found (a citation-precision style number, printed by `make`), the number of
unsupported numbers (hallucination), and a reviewer's check of each diagram against the original figure (visual recall).
`--strict` shows how many panels survive when only grounded ones are kept.

## Known limits

- Run live with OpenAI through Portkey (`gpt-5.4`) and Black Forest Labs (`flux-2-pro`). Gemini, Ollama, vLLM and the other FLUX models have only been
  tested against local stand-ins. The Docker image has not been built here.
- 3D models are simplified. A part can still be left touching nothing after the last try; the model check says so.
- The chat keeps only the last three exchanges as context, and answers one question from at most 14 passages.
- Flowcharts are top-to-bottom only. Very large graphs (about 25 nodes or more) get crowded.
- Page images are not searched. ColPali-style search needs the original PDF of each paper.
- FLUX pictures are never the source of a label or number. Use the exact version under each picture.
- The default Gemini model name comes from the Visual Parser's help text. Change it with `--model` if it is wrong.

## Files

```
Dockerfile  docker-compose.yml  .env.example  start.sh  pyproject.toml  LICENSE (Apache-2.0)
radiant_visual/   env.py bfl.py illustrate.py looks.py kb.py retrieve.py answer.py demo.py chat_server.py chat_ui.py library.py rag.py imagine.py companion.py brief.py review.py callouts.py build.py cad.py cadworker.py core.py viewer.py pages.py store.py grounding.py spec.py extract.py llm.py cli.py server.py
                  render/{flow,venn,bars,page,svgkit}.py
examples/         1167010.spec.json  1167010.html  build_sample_spec.py
tests/            python3 -m unittest discover -s tests
```
