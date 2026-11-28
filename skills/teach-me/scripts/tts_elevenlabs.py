#!/usr/bin/env python3
"""Voz con ElevenLabs para /teach-me (lo usa voz.py con --motor elevenlabs).

API key, en este orden:
  1. variable de entorno ELEVENLABS_API_KEY
  2. un archivo .env (en el directorio actual o alguno de sus padres) con ELEVENLABS_API_KEY=...
  3. ~/.config/teach-me/elevenlabs.key (solo la key, en una línea)

La key nunca se imprime ni se guarda en los archivos de salida.

Uso directo:
  python3 tts_elevenlabs.py --listar-voces            # voces de tu cuenta
  python3 tts_elevenlabs.py --probar "Hola" --voz <nombre-o-id> --out prueba.wav

Solo usa la biblioteca estándar (más ffmpeg si la cuenta no permite salida PCM).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import wave
from pathlib import Path

API = "https://api.elevenlabs.io/v1"
MODELO_DEFECTO = "eleven_multilingual_v2"
SR = 24000
SEMILLA = 1234  # muestreo casi determinista: la misma frase suena igual entre corridas
ID_RE = re.compile(r"^[A-Za-z0-9]{20}$")


class ErrorElevenLabs(SystemExit):
    pass


# ---------------------------------------------------------------- API key

def cargar_api_key() -> str:
    k = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    if k:
        return k
    d = Path.cwd().resolve()
    for carpeta in [d, *d.parents]:
        env = carpeta / ".env"
        if env.is_file():
            for linea in env.read_text(encoding="utf-8", errors="ignore").splitlines():
                m = re.match(r"\s*(?:export\s+)?ELEVENLABS_API_KEY\s*=\s*(.+?)\s*$", linea)
                if m:
                    return m.group(1).strip().strip("'\"")
    archivo = Path.home() / ".config" / "teach-me" / "elevenlabs.key"
    if archivo.is_file():
        k = archivo.read_text(encoding="utf-8").strip()
        if k:
            return k
    raise ErrorElevenLabs(
        "Falta la API key de ElevenLabs. Cargala de alguna de estas formas:\n"
        "  export ELEVENLABS_API_KEY=sk_...\n"
        "  echo 'ELEVENLABS_API_KEY=sk_...' >> .env   (y que .env esté en .gitignore)\n"
        "  mkdir -p ~/.config/teach-me && echo sk_... > ~/.config/teach-me/elevenlabs.key"
    )


# ---------------------------------------------------------------- HTTP

def _pedir(metodo: str, ruta: str, key: str, cuerpo: dict | None = None, query: dict | None = None,
           intentos: int = 4) -> tuple[bytes, dict]:
    url = API + ruta + ("?" + urllib.parse.urlencode(query) if query else "")
    datos = json.dumps(cuerpo).encode() if cuerpo is not None else None
    espera = 2.0
    for i in range(intentos):
        req = urllib.request.Request(url, data=datos, method=metodo, headers={
            "xi-api-key": key, "Content-Type": "application/json", "Accept": "*/*"})
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.read(), dict(r.headers)
        except urllib.error.HTTPError as e:
            detalle = e.read().decode("utf-8", errors="replace")[:500]
            if e.code in (429, 500, 502, 503, 504) and i < intentos - 1:
                print(f"  ElevenLabs respondió {e.code}; reintento en {espera:.0f} s", file=sys.stderr)
                time.sleep(espera)
                espera *= 2
                continue
            if e.code == 401:
                raise ErrorElevenLabs("ElevenLabs rechazó la API key (401). Revisá ELEVENLABS_API_KEY.")
            raise _ErrorHTTP(e.code, detalle)
        except urllib.error.URLError as e:
            if i < intentos - 1:
                time.sleep(espera)
                espera *= 2
                continue
            raise ErrorElevenLabs(f"No se pudo conectar con ElevenLabs: {e.reason}")
    raise ErrorElevenLabs("ElevenLabs no respondió después de varios intentos")


class _ErrorHTTP(Exception):
    def __init__(self, codigo: int, detalle: str):
        super().__init__(f"HTTP {codigo}: {detalle}")
        self.codigo, self.detalle = codigo, detalle


# ---------------------------------------------------------------- voces

def listar_voces(key: str) -> list[dict]:
    datos, _ = _pedir("GET", "/voices", key)
    return json.loads(datos).get("voices", [])


def resolver_voz(nombre_o_id: str, key: str) -> str:
    """Acepta un voice_id o el nombre de una voz de la cuenta."""
    if ID_RE.match(nombre_o_id):
        return nombre_o_id
    voces = listar_voces(key)
    n = nombre_o_id.strip().lower()
    exactas = [v for v in voces if v.get("name", "").lower() == n]
    parciales = [v for v in voces if v.get("name", "").lower().startswith(n)]
    elegidas = exactas or parciales
    if len(elegidas) == 1 or exactas:
        return elegidas[0]["voice_id"]
    nombres = ", ".join(sorted(v.get("name", "?") for v in voces)) or "(ninguna)"
    if not elegidas:
        raise ErrorElevenLabs(f"No hay ninguna voz llamada {nombre_o_id!r} en tu cuenta. Voces: {nombres}")
    raise ErrorElevenLabs(f"{nombre_o_id!r} es ambiguo: " + ", ".join(v["name"] for v in elegidas))


# ---------------------------------------------------------------- síntesis

def _escribir_wav(pcm: bytes, destino: Path, sr: int = SR) -> None:
    with wave.open(str(destino), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm)


def sintetizar(texto: str, voice_id: str, destino: Path, key: str, modelo: str = MODELO_DEFECTO,
               velocidad: float = 1.0, texto_previo: str | None = None, texto_siguiente: str | None = None,
               ajustes: dict | None = None) -> None:
    """Escribe `destino` como WAV PCM 16 bits mono 24 kHz."""
    cuerpo: dict = {"text": texto, "model_id": modelo, "seed": SEMILLA}
    # contexto de las frases vecinas: la entonación queda continua aunque cada frase se genere aparte
    if texto_previo:
        cuerpo["previous_text"] = texto_previo
    if texto_siguiente:
        cuerpo["next_text"] = texto_siguiente
    vs = dict(ajustes or {})
    if abs(velocidad - 1.0) > 1e-6:
        vs["speed"] = max(0.7, min(1.2, velocidad))
    if vs:
        cuerpo["voice_settings"] = vs
    ruta = f"/text-to-speech/{urllib.parse.quote(voice_id)}"
    try:
        datos, _ = _pedir("POST", ruta, key, cuerpo, {"output_format": f"pcm_{SR}"})
        _escribir_wav(datos, destino)
        return
    except _ErrorHTTP as e:
        if "output_format" not in e.detalle and e.codigo not in (403,):
            raise ErrorElevenLabs(f"ElevenLabs falló con {texto[:50]!r}: {e}")
    # la cuenta no permite PCM: pedir MP3 y convertir con ffmpeg
    if not shutil.which("ffmpeg"):
        raise ErrorElevenLabs("Tu plan de ElevenLabs no permite PCM y no hay ffmpeg para convertir el MP3")
    try:
        datos, _ = _pedir("POST", ruta, key, cuerpo, {"output_format": "mp3_44100_128"})
    except _ErrorHTTP as e:
        raise ErrorElevenLabs(f"ElevenLabs falló con {texto[:50]!r}: {e}")
    with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f:
        f.write(datos)
        mp3 = f.name
    try:
        r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", mp3, "-ar", str(SR), "-ac", "1",
                            "-c:a", "pcm_s16le", str(destino)], capture_output=True, text=True)
        if r.returncode != 0:
            raise ErrorElevenLabs("ffmpeg no pudo convertir el MP3 de ElevenLabs: " + r.stderr[:300])
    finally:
        os.unlink(mp3)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--listar-voces", action="store_true")
    ap.add_argument("--probar", metavar="TEXTO")
    ap.add_argument("--voz")
    ap.add_argument("--modelo", default=MODELO_DEFECTO)
    ap.add_argument("--out", type=Path, default=Path("prueba-elevenlabs.wav"))
    a = ap.parse_args(argv)
    key = cargar_api_key()
    if a.listar_voces:
        for v in listar_voces(key):
            etiquetas = ", ".join(f"{k}: {x}" for k, x in (v.get("labels") or {}).items())
            print(f"{v['voice_id']}  {v.get('name', '?'):<28} {etiquetas}")
        return 0
    if a.probar:
        if not a.voz:
            raise SystemExit("Pasá --voz <nombre-o-id> (ver --listar-voces)")
        sintetizar(a.probar, resolver_voz(a.voz, key), a.out, key, a.modelo)
        print(f"→ {a.out}")
        return 0
    ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
