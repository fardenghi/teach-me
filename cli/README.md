# reelify (CLI)

Las herramientas deterministas que usa la skill `reelify-class`. Se instalan aparte del plugin.

```bash
uv tool install "git+https://github.com/fardenghi/teach-me@67df583ef7a43f9d4400dfcc0ebb77bfe02b1c17#subdirectory=cli"
# o: pipx install "git+https://github.com/fardenghi/teach-me@67df583ef7a43f9d4400dfcc0ebb77bfe02b1c17#subdirectory=cli"
reelify --help
```

| Subcomando | Qué hace |
|---|---|
| `reelify material <archivos> --out <dir>` | PDF/PPTX/DOCX/MD/HTML a texto con marcas de página |
| `reelify cobertura <materia-dir> --tema <t> [--guiones] [--reporte f.md]` | valida mapa, plan y guiones |
| `reelify voz guion.json --out <dir> [--motor kokoro\|elevenlabs] [--voz ...]` | voz frase por frase, tiempos y subtítulos |
| `reelify armar <reel-dir> --estilo estilo.json` | proyecto Hyperframes del reel |
| `reelify formulas <composition-dir> guion.json` | fórmulas LaTeX con KaTeX (Node) |
| `reelify elevenlabs --listar-voces` | voces de tu cuenta de ElevenLabs |

Extras: `[material]` (pypdf, python-pptx, python-docx) y `[kokoro]` (kokoro-onnx, soundfile).
Para ElevenLabs: `export ELEVENLABS_API_KEY=YOUR_API_KEY` en tu terminal.
