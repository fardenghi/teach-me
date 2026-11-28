"""Genera la voz en off de un reel y sus tiempos exactos.

Sintetiza cada frase del guion por separado, con Kokoro (local, gratis,
vía `hyperframes tts`) o con ElevenLabs (API paga, más natural), recorta el
silencio de los bordes, las une con pausas fijas y escribe:

  <out>/voz.wav          la pista completa (24 kHz mono)
  <out>/tiempos.json     inicio/fin de cada escena y de cada frase
  <out>/subtitulos.json  grupos de 2-5 palabras con inicio/fin estimados

Como cada frase se genera aparte, los tiempos de escena y de frase son
exactos: la composición anima cada cosa cuando la voz la nombra sin
necesidad de transcribir. Dentro de una frase los tiempos por palabra se
reparten según la longitud de cada palabra (aproximado, alcanza para
subtítulos).

Uso:
  python3 voz.py guion.json --out composition/assets/voz [--voz ef_dora] [--velocidad 1.0]
  python3 voz.py guion.json --out composition/assets/voz --motor elevenlabs --voz <nombre-o-id>

Variables de entorno:
  HYPERFRAMES_CMD     comando para invocar la CLI (por defecto "npx -y hyperframes")
  REELIFY_ELEVENLABS_API_KEY  key de ElevenLabs; la pone el hook del plugin a partir de su
                              opción "ElevenLabs API key" (ver tts_elevenlabs.py)
"""
from __future__ import annotations

import argparse
import array
import hashlib
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

VOCES_ES = ("ef_dora", "em_alex", "em_santa")
INICIO = 0.35       # silencio antes de la primera frase
PAUSA_FRASE = 0.22  # entre frases de una misma escena
PAUSA_ESCENA = 0.50 # entre escenas
FINAL = 0.90        # cola después de la última frase
UMBRAL = 350        # amplitud (int16) bajo la cual se considera silencio
MARGEN = 0.04       # segundos de aire que se dejan al recortar


MOTORES = ("kokoro", "elevenlabs")


def sintetizar(texto: str, voz: str, velocidad: float, destino: Path) -> None:
    """Kokoro vía `hyperframes tts`."""
    cmd = shlex.split(os.environ.get("HYPERFRAMES_CMD", "npx -y hyperframes"))
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as f:
        f.write(texto)
        txt = f.name
    try:
        r = subprocess.run(
            cmd + ["tts", "--text-file", txt, "--voice", voz, "--lang", "es",
                   "--speed", str(velocidad), "--output", str(destino)],
            capture_output=True, text=True,
        )
    finally:
        os.unlink(txt)
    if r.returncode != 0 or not destino.exists():
        sys.stderr.write(r.stdout + r.stderr)
        if "kokoro-onnx" in (r.stdout + r.stderr):
            sys.stderr.write("\nFalta Kokoro: pip install kokoro-onnx soundfile "
                             "(o apuntá HYPERFRAMES_PYTHON a un venv que lo tenga)\n")
        raise SystemExit(f"Falló la síntesis de: {texto[:60]!r}")


def leer(path: Path) -> tuple[array.array, int]:
    with wave.open(str(path)) as w:
        if w.getsampwidth() != 2:
            raise SystemExit(f"{path}: se esperaba PCM de 16 bits")
        sr, ch = w.getframerate(), w.getnchannels()
        datos = array.array("h", w.readframes(w.getnframes()))
    if ch > 1:  # a mono
        datos = array.array("h", (int(sum(datos[i:i + ch]) / ch) for i in range(0, len(datos), ch)))
    return datos, sr


def recortar(m: array.array, sr: int) -> array.array:
    n = len(m)
    i = 0
    while i < n and abs(m[i]) < UMBRAL:
        i += 1
    j = n - 1
    while j > i and abs(m[j]) < UMBRAL:
        j -= 1
    marg = int(MARGEN * sr)
    return m[max(0, i - marg): min(n, j + 1 + marg)]


def silencio(seg: float, sr: int) -> array.array:
    return array.array("h", bytes(2 * int(round(seg * sr))))


def repartir_palabras(texto: str, inicio: float, fin: float) -> list[dict]:
    toks = re.findall(r"\S+", texto)
    if not toks:
        return []
    pesos = [len(re.sub(r"\W", "", t)) + 1 for t in toks]
    total = sum(pesos)
    t, out = inicio, []
    for tok, p in zip(toks, pesos):
        d = (fin - inicio) * p / total
        out.append({"texto": tok, "inicio": round(t, 3), "fin": round(t + d, 3)})
        t += d
    return out


def agrupar(palabras: list[dict], max_pal: int = 4) -> list[dict]:
    grupos, actual = [], []
    for p in palabras:
        actual.append(p)
        corte = re.search(r"[.,;:!?…]$", p["texto"]) is not None
        if len(actual) >= max_pal or corte:
            grupos.append(actual)
            actual = []
    if actual:
        if grupos and len(actual) == 1 and len(grupos[-1]) < max_pal + 1:
            grupos[-1].extend(actual)
        else:
            grupos.append(actual)
    return [{"texto": " ".join(x["texto"] for x in g), "inicio": g[0]["inicio"], "fin": g[-1]["fin"],
             "palabras": g} for g in grupos]


def normalizar(entrada: Path, salida: Path, lufs: float) -> None:
    """Lleva la voz a `lufs` LUFS integrados (pico ≤ −1.5 dBTP) con loudnorm en dos pasadas, ganancia lineal."""
    import shutil
    if not shutil.which("ffmpeg"):
        print("aviso: sin ffmpeg no se normaliza el volumen", file=sys.stderr)
        shutil.copyfile(entrada, salida)
        return
    filtro = f"loudnorm=I={lufs}:TP=-1.5:LRA=11"
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(entrada), "-af",
                        filtro + ":print_format=json", "-f", "null", "-"], capture_output=True, text=True)
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr)
    if m:
        d = json.loads(m.group(0))
        filtro += (f":measured_I={d['input_i']}:measured_TP={d['input_tp']}:measured_LRA={d['input_lra']}"
                   f":measured_thresh={d['input_thresh']}:offset={d['target_offset']}:linear=true")
    r = subprocess.run(["ffmpeg", "-hide_banner", "-v", "error", "-y", "-i", str(entrada), "-af", filtro,
                        "-ar", "24000", "-ac", "1", "-c:a", "pcm_s16le", str(salida)], capture_output=True, text=True)
    if r.returncode != 0:
        sys.stderr.write(r.stderr)
        raise SystemExit("Falló la normalización de volumen")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("guion", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--motor", choices=MOTORES, help="kokoro (por defecto) o elevenlabs")
    ap.add_argument("--voz", help=f"Kokoro: {', '.join(VOCES_ES)}. ElevenLabs: nombre o voice_id de tu cuenta")
    ap.add_argument("--modelo", help="modelo de ElevenLabs (por defecto eleven_multilingual_v2)")
    ap.add_argument("--velocidad", type=float)
    ap.add_argument("--lufs", type=float, default=-16.0, help="loudness objetivo (redes: −16 a −14)")
    ap.add_argument("--cache", type=Path, help="carpeta de caché de frases (por defecto <out>/.cache)")
    a = ap.parse_args(argv)

    g = json.loads(a.guion.read_text(encoding="utf-8"))
    motor = a.motor or g.get("motor") or "kokoro"
    vel = a.velocidad or g.get("velocidad") or 1.0
    modelo = None
    if motor == "elevenlabs":
        import tts_elevenlabs as el
        voz_pedida = a.voz or g.get("voz")
        if not voz_pedida or voz_pedida in VOCES_ES:
            raise SystemExit("Con --motor elevenlabs pasá --voz <nombre-o-id> de tu cuenta "
                             "(python3 tts_elevenlabs.py --listar-voces)")
        key = el.cargar_api_key()
        voz = el.resolver_voz(voz_pedida, key)
        modelo = a.modelo or g.get("modelo") or el.MODELO_DEFECTO
    else:
        voz = a.voz or g.get("voz") or "ef_dora"
        if voz not in VOCES_ES:
            print(f"aviso: {voz} no es una de las voces en español conocidas {VOCES_ES}", file=sys.stderr)
    a.out.mkdir(parents=True, exist_ok=True)
    cache = a.cache or (a.out / ".cache")
    cache.mkdir(parents=True, exist_ok=True)

    pista = array.array("h")
    sr_ref = None
    t = 0.0
    tiempos = {"motor": motor, "voz": voz, "velocidad": vel, "escenas": []}
    if modelo:
        tiempos["modelo"] = modelo

    # todas las frases en orden, para darle a ElevenLabs el contexto de las vecinas
    todas = [(f.get("texto") or "").strip() for e in (g.get("escenas") or []) for f in (e.get("frases") or [])]
    todas = [x for x in todas if x]
    pos = 0

    def clave(texto: str, previo: str, siguiente: str) -> str:
        if motor == "kokoro":
            base = f"{voz}|{vel}|{texto}"  # compatible con la caché anterior
        else:
            base = f"elevenlabs|{modelo}|{voz}|{vel}|{previo}|{texto}|{siguiente}"
        return hashlib.sha1(base.encode()).hexdigest()[:16]

    if motor == "elevenlabs":
        pend = sum(len(x) for i, x in enumerate(todas)
                   if not (cache / f"{clave(x, todas[i - 1] if i else '', todas[i + 1] if i + 1 < len(todas) else '')}.wav").exists())
        print(f"ElevenLabs ({modelo}): {pend} caracteres a sintetizar (el resto está en caché)", file=sys.stderr)
    subs = []

    def agregar(m: array.array) -> None:
        nonlocal t
        pista.extend(m)
        t = len(pista) / sr_ref

    escenas = g.get("escenas") or []
    for ie, e in enumerate(escenas):
        frases_out = []
        for jf, f in enumerate(e.get("frases") or []):
            texto = (f.get("texto") or "").strip()
            if not texto:
                continue
            previo = todas[pos - 1] if pos > 0 else ""
            siguiente = todas[pos + 1] if pos + 1 < len(todas) else ""
            pos += 1
            wav = cache / f"{clave(texto, previo, siguiente)}.wav"
            if not wav.exists():
                print(f"  sintetizando {e.get('id')}.{jf + 1}: {texto[:50]}…", file=sys.stderr)
                if motor == "elevenlabs":
                    tmp = wav.with_suffix(".tmp.wav")
                    el.sintetizar(texto, voz, tmp, key, modelo, vel, previo or None, siguiente or None)
                    tmp.replace(wav)
                else:
                    sintetizar(texto, voz, vel, wav)
            m, sr = leer(wav)
            if sr_ref is None:
                sr_ref = sr
                agregar(silencio(INICIO, sr))
            elif sr != sr_ref:
                raise SystemExit("Las frases salieron con distinta frecuencia de muestreo")
            elif jf > 0:
                agregar(silencio(PAUSA_FRASE, sr))
            m = recortar(m, sr)
            ini = t
            agregar(m)
            fin = t
            frases_out.append({"id": f.get("id") or f"{e.get('id')}-f{jf + 1}", "texto": texto,
                               "inicio": round(ini, 3), "fin": round(fin, 3), "cubre": f.get("cubre", [])})
            sub = (f.get("subtitulo") or texto).strip()
            subs.extend(agrupar(repartir_palabras(sub, ini, fin)))
        if not frases_out:
            continue
        tiempos["escenas"].append({
            "id": e.get("id"),
            "inicio": round(frases_out[0]["inicio"] - (INICIO if ie == 0 else PAUSA_ESCENA / 2), 3),
            "voz_inicio": frases_out[0]["inicio"],
            "voz_fin": frases_out[-1]["fin"],
            "frases": frases_out,
        })
        if ie < len(escenas) - 1:
            agregar(silencio(PAUSA_ESCENA, sr_ref))

    if sr_ref is None:
        raise SystemExit("El guion no tiene frases")
    agregar(silencio(FINAL, sr_ref))
    total = round(t, 3)

    # cada escena dura hasta que empieza la siguiente; la primera arranca en 0
    esc = tiempos["escenas"]
    for i, e in enumerate(esc):
        e["inicio"] = 0.0 if i == 0 else e["inicio"]
        e["fin"] = esc[i + 1]["inicio"] if i + 1 < len(esc) else total
        e["duracion"] = round(e["fin"] - e["inicio"], 3)
    tiempos["duracion_total"] = total

    crudo = a.out / ".voz-cruda.wav"
    with wave.open(str(crudo), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr_ref)
        w.writeframes(pista.tobytes())
    normalizar(crudo, a.out / "voz.wav", a.lufs)
    crudo.unlink()
    (a.out / "tiempos.json").write_text(json.dumps(tiempos, ensure_ascii=False, indent=2), encoding="utf-8")
    (a.out / "subtitulos.json").write_text(json.dumps(subs, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"voz.wav: {total:.1f} s · {len(esc)} escenas · {len(subs)} grupos de subtítulos")
    for e in esc:
        print(f"  {e['id']}: {e['inicio']:6.2f} → {e['fin']:6.2f}  ({e['duracion']:.2f} s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
