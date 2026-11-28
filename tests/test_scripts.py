"""Tests de los scripts deterministas de /reelify-class (sin red ni TTS).

  python3 -m pytest tests -q
"""
import json
import subprocess
import sys
import wave
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "plugin" / "skills" / "reelify-class" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import cobertura  # noqa: E402
import voz  # noqa: E402


def mapa_base():
    return {
        "materia": "Prueba",
        "fuentes": [{"id": "f1"}],
        "temas": [{"id": "a", "titulo": "A"}, {"id": "b", "titulo": "B"}],
        "conceptos": [
            {"id": "a-base", "tema": "a", "titulo": "Base", "tipo": "definicion", "requiere": [],
             "detalles": [{"id": "a-base.1", "texto": "x", "fuente": "f1#p1"}]},
            {"id": "b-uno", "tema": "b", "titulo": "Uno", "tipo": "definicion", "requiere": ["a-base"],
             "detalles": [{"id": "b-uno.1", "texto": "uno", "fuente": "f1#p2"},
                          {"id": "b-uno.2", "texto": "dos", "fuente": "f1#p2"}]},
            {"id": "b-dos", "tema": "b", "titulo": "Dos", "tipo": "propiedad", "requiere": ["b-uno"],
             "detalles": [{"id": "b-dos.1", "texto": "tres", "fuente": "f1#p3"}]},
        ],
    }


def serie_ok():
    return {"tema": "b", "titulo": "B", "reels": [
        {"n": 1, "slug": "uno", "cubre": ["b-uno.1", "b-uno.2"], "puentes": ["a-base"]},
        {"n": 2, "slug": "dos", "cubre": ["b-dos.1"], "puentes": []},
    ]}


def guion(n, escenas):
    return {"tema": "b", "reel": n, "escenas": escenas}


def armar(tmp: Path, mapa=None, serie=None, guiones=None) -> Path:
    m = tmp / "materia"
    (m / "temas" / "b").mkdir(parents=True)
    (m / "conceptos.json").write_text(json.dumps(mapa or mapa_base()))
    s = serie or serie_ok()
    (m / "temas" / "b" / "serie.json").write_text(json.dumps(s))
    for r in s["reels"]:
        d = m / "temas" / "b" / "reels" / f"{r['n']:02d}-{r['slug']}"
        d.mkdir(parents=True)
        if guiones and r["n"] in guiones:
            (d / "guion.json").write_text(json.dumps(guiones[r["n"]]))
    return m


def correr(*args):
    return cobertura.main([str(a) for a in args])


def test_mapa_ok(tmp_path):
    m = armar(tmp_path)
    assert correr(m, "--solo-mapa") == 0


def test_ciclo_y_requiere_inexistente(tmp_path, capsys):
    mapa = mapa_base()
    mapa["conceptos"][1]["requiere"] = ["b-dos", "no-existe"]
    m = armar(tmp_path, mapa=mapa)
    assert correr(m, "--solo-mapa") == 1
    out = capsys.readouterr().out
    assert "Ciclo" in out and "no-existe" in out


def test_detalle_sin_prefijo(tmp_path, capsys):
    mapa = mapa_base()
    mapa["conceptos"][0]["detalles"][0]["id"] = "otra-cosa.1"
    m = armar(tmp_path, mapa=mapa)
    assert correr(m, "--solo-mapa") == 1


def test_serie_ok(tmp_path):
    assert correr(armar(tmp_path), "--tema", "b") == 0


def test_detalle_sin_cubrir(tmp_path, capsys):
    s = serie_ok()
    s["reels"][0]["cubre"] = ["b-uno.1"]
    assert correr(armar(tmp_path, serie=s), "--tema", "b") == 1
    assert "SIN CUBRIR: b-uno.2" in capsys.readouterr().out


def test_orden_prerrequisitos(tmp_path, capsys):
    s = serie_ok()
    s["reels"][0]["cubre"], s["reels"][1]["cubre"] = ["b-dos.1"], ["b-uno.1", "b-uno.2"]
    assert correr(armar(tmp_path, serie=s), "--tema", "b") == 1
    assert "Orden" in capsys.readouterr().out


def test_falta_puente_entre_temas(tmp_path, capsys):
    s = serie_ok()
    s["reels"][0]["puentes"] = []
    assert correr(armar(tmp_path, serie=s), "--tema", "b") == 1
    assert "Relación entre temas" in capsys.readouterr().out


def test_id_inventado(tmp_path, capsys):
    s = serie_ok()
    s["reels"][1]["cubre"].append("b-dos.9")
    assert correr(armar(tmp_path, serie=s), "--tema", "b") == 1


def _g_ok():
    return {
        1: guion(1, [{"id": "e1", "visual": "v", "frases": [
            {"texto": "Repaso de la base.", "puente": "a-base", "cubre": []},
            {"texto": "Uno y dos.", "cubre": ["b-uno.1", "b-uno.2"]}]}]),
        2: guion(2, [{"id": "e1", "visual": "v", "frases": [{"texto": "Tres.", "cubre": ["b-dos.1"]}]}]),
    }


def test_guiones_ok_y_reporte(tmp_path):
    m = armar(tmp_path, guiones=_g_ok())
    rep = tmp_path / "cobertura.md"
    assert correr(m, "--tema", "b", "--guiones", "--reporte", rep) == 0
    txt = rep.read_text()
    assert "`b-uno.2`" in txt and "Uno y dos." in txt


def test_guion_no_explica_detalle(tmp_path, capsys):
    g = _g_ok()
    g[1]["escenas"][0]["frases"][1]["cubre"] = ["b-uno.1"]
    assert correr(armar(tmp_path, guiones=g), "--tema", "b", "--guiones") == 1
    assert "no explica b-uno.2" in capsys.readouterr().out


def test_guion_sin_frase_puente(tmp_path, capsys):
    g = _g_ok()
    del g[1]["escenas"][0]["frases"][0]["puente"]
    assert correr(armar(tmp_path, guiones=g), "--tema", "b", "--guiones") == 1
    assert "frase puente" in capsys.readouterr().out


def test_guion_demasiado_largo(tmp_path, capsys):
    g = _g_ok()
    g[2]["escenas"][0]["frases"][0]["texto"] = "palabra " * 400
    assert correr(armar(tmp_path, guiones=g), "--tema", "b", "--guiones") == 1
    assert "Partí el reel" in capsys.readouterr().out


def test_aviso_simbolos(tmp_path, capsys):
    g = _g_ok()
    g[2]["escenas"][0]["frases"][0]["texto"] = "Cuesta O(n log n)."
    assert correr(armar(tmp_path, guiones=g), "--tema", "b", "--guiones") == 0
    assert "símbolos" in capsys.readouterr().out


# ---------------------------------------------------------------- voz.py

def test_repartir_y_agrupar():
    pal = voz.repartir_palabras("Hola, esto es una prueba larga.", 1.0, 3.0)
    assert pal[0]["inicio"] == 1.0 and abs(pal[-1]["fin"] - 3.0) < 1e-6
    assert all(a["fin"] <= b["inicio"] + 1e-6 for a, b in zip(pal, pal[1:]))
    grupos = voz.agrupar(pal, 4)
    assert grupos[0]["texto"] == "Hola,"  # corta en la coma
    assert sum(len(g["palabras"]) for g in grupos) == len(pal)


def _wav(path: Path, segundos: float, sr=24000, amp=8000):
    import array
    import math
    n = int(segundos * sr)
    sil = int(0.2 * sr)
    datos = array.array("h", [0] * sil + [int(amp * math.sin(i / 5)) for i in range(n)] + [0] * sil)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(datos.tobytes())


def test_voz_con_tts_falso(tmp_path, monkeypatch):
    """voz.py con un TTS falso: tiempos consistentes y pista del largo esperado."""
    fake = tmp_path / "fake_hf.py"
    fake.write_text(
        "import sys, pathlib\n"
        f"sys.path.insert(0, {str(Path(__file__).parent)!r})\n"
        "from test_scripts import _wav\n"
        "a = sys.argv\n"
        "txt = pathlib.Path(a[a.index('--text-file') + 1]).read_text()\n"
        "_wav(pathlib.Path(a[a.index('--output') + 1]), 0.1 * len(txt.split()))\n"
    )
    monkeypatch.setenv("HYPERFRAMES_CMD", f"{sys.executable} {fake}")
    g = {"escenas": [
        {"id": "a", "frases": [{"texto": "uno dos tres cuatro"}, {"texto": "cinco seis"}]},
        {"id": "b", "frases": [{"texto": "siete ocho nueve diez once"}]},
    ]}
    gp = tmp_path / "guion.json"
    gp.write_text(json.dumps(g))
    out = tmp_path / "voz"
    assert voz.main([str(gp), "--out", str(out)]) == 0
    t = json.loads((out / "tiempos.json").read_text())
    a, b = t["escenas"]
    assert a["inicio"] == 0 and a["fin"] == b["inicio"] and b["fin"] == t["duracion_total"]
    assert a["frases"][0]["inicio"] == pytest.approx(voz.INICIO, abs=0.06)
    assert a["frases"][1]["inicio"] - a["frases"][0]["fin"] == pytest.approx(voz.PAUSA_FRASE, abs=0.01)
    with wave.open(str(out / "voz.wav")) as w:
        dur = w.getnframes() / w.getframerate()
    assert dur == pytest.approx(t["duracion_total"], abs=0.02)
    subs = json.loads((out / "subtitulos.json").read_text())
    assert " ".join(s["texto"] for s in subs).split() == "uno dos tres cuatro cinco seis siete ocho nueve diez once".split()


def test_armar_reel(tmp_path):
    import armar_reel
    gs = tmp_path / "gsap.min.js"
    gs.write_text("/* gsap */")
    rd = tmp_path / "temas" / "b" / "reels" / "01-uno"
    vz = rd / "composition" / "assets" / "voz"
    vz.mkdir(parents=True)
    (tmp_path / "temas" / "b" / "serie.json").write_text(json.dumps({"titulo": "Tema B", "reels": []}))
    (rd / "guion.json").write_text(json.dumps({"tema": "b", "reel": 1, "de": 3, "escenas": [
        {"id": "Gancho", "visual": "v", "en_pantalla": ["¿Qué?"], "frases": [{"texto": "hola"}]},
        {"id": "dos", "visual": "v", "frases": [{"texto": "chau"}]}]}))
    (vz / "tiempos.json").write_text(json.dumps({"duracion_total": 4.0, "escenas": [
        {"id": "Gancho", "inicio": 0.0, "fin": 2.0, "duracion": 2.0, "frases": [{"texto": "hola", "inicio": 0.35, "fin": 1.5}]},
        {"id": "dos", "inicio": 2.0, "fin": 4.0, "duracion": 2.0, "frases": [{"texto": "chau", "inicio": 2.25, "fin": 3.1}]}]}))
    (vz / "subtitulos.json").write_text(json.dumps([
        {"texto": "hola", "inicio": 0.35, "fin": 1.5, "palabras": [{"texto": "hola", "inicio": 0.35, "fin": 1.5}]}]))
    assert armar_reel.main([str(rd), "--gsap", str(gs)]) == 0
    comp = rd / "composition"
    idx = (comp / "index.html").read_text()
    assert 'data-composition-src="compositions/esc-gancho.html"' in idx
    assert '"esc-dos": {"f1": 0.25' in idx
    assert 'src="assets/vendor/gsap.min.js"' in idx and "http" not in idx
    assert (comp / "assets" / "vendor" / "gsap.min.js").exists()
    assert "Tema B · 1/3" in (comp / "compositions" / "chip.html").read_text()
    stub = comp / "compositions" / "esc-gancho.html"
    assert 'tl.set("#esc-gancho-titulo", { opacity: 1 }, 0)' in stub.read_text()
    stub.write_text("<template>mío</template>")
    assert armar_reel.main([str(rd), "--gsap", str(gs)]) == 0
    assert stub.read_text() == "<template>mío</template>"  # no pisa escenas


# ---------------------------------------------------------------- ElevenLabs (HTTP simulado)

import io  # noqa: E402
import urllib.error  # noqa: E402

import tts_elevenlabs as el  # noqa: E402


class _Resp(io.BytesIO):
    headers = {}

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _pcm(segundos, amp=8000):
    import array
    import math
    n = int(segundos * el.SR)
    sil = [0] * int(0.1 * el.SR)
    return array.array("h", sil + [int(amp * math.sin(i / 5)) for i in range(n)] + sil).tobytes()


@pytest.fixture
def api(monkeypatch):
    """Simula la API: registra los pedidos y devuelve PCM proporcional al texto."""
    pedidos = []

    def urlopen(req, timeout=None):
        cuerpo = json.loads(req.data) if req.data else None
        pedidos.append({"url": req.full_url, "metodo": req.get_method(),
                        "key": req.get_header("Xi-api-key"), "cuerpo": cuerpo})
        if req.full_url.endswith("/voices"):
            return _Resp(json.dumps({"voices": [
                {"voice_id": "A" * 20, "name": "Valentina"}, {"voice_id": "B" * 20, "name": "Mateo"}]}).encode())
        return _Resp(_pcm(0.05 * len(cuerpo["text"].split())))

    monkeypatch.setattr(el.urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(el.time, "sleep", lambda s: None)
    monkeypatch.setenv("REELIFY_ELEVENLABS_API_KEY", "sk_prueba")
    return pedidos


def test_api_key_solo_de_la_opcion_del_plugin(tmp_path, monkeypatch):
    monkeypatch.setenv("REELIFY_ELEVENLABS_API_KEY", "sk_plugin")
    assert el.cargar_api_key() == "sk_plugin"
    monkeypatch.delenv("REELIFY_ELEVENLABS_API_KEY")
    monkeypatch.setenv("ELEVENLABS_API_KEY", "sk_otra")  # no se lee: la key llega solo por el plugin
    (tmp_path / ".env").write_text("ELEVENLABS_API_KEY=sk_dotenv\n")
    monkeypatch.chdir(tmp_path)
    with pytest.raises(SystemExit, match="Falta la API key"):
        el.cargar_api_key()


def test_hook_expone_la_key(tmp_path):
    hooks = json.loads((SCRIPTS.parents[2] / "hooks" / "hooks.json").read_text())
    cmd = hooks["hooks"]["SessionStart"][0]["hooks"][0]["command"]
    envf = tmp_path / "env"
    env = {"PATH": "/usr/bin:/bin", "CLAUDE_ENV_FILE": str(envf), "CLAUDE_PLUGIN_OPTION_ELEVENLABS_API_KEY": "sk_x1"}
    assert subprocess.run(["sh", "-c", cmd], env=env).returncode == 0
    assert envf.read_text() == "export REELIFY_ELEVENLABS_API_KEY='sk_x1'\n"
    envf.unlink()
    del env["CLAUDE_PLUGIN_OPTION_ELEVENLABS_API_KEY"]
    assert subprocess.run(["sh", "-c", cmd], env=env).returncode == 0
    assert not envf.exists()


def test_resolver_voz(api):
    assert el.resolver_voz("valentina", "k") == "A" * 20
    assert el.resolver_voz("Mat", "k") == "B" * 20
    assert el.resolver_voz("C" * 20, "k") == "C" * 20
    with pytest.raises(SystemExit, match="No hay ninguna voz"):
        el.resolver_voz("Pepe", "k")


def test_sintetizar_pide_pcm_y_escribe_wav(api, tmp_path):
    d = tmp_path / "f.wav"
    el.sintetizar("hola que tal", "A" * 20, d, "sk_prueba", velocidad=1.1, texto_previo="antes")
    p = api[-1]
    assert "output_format=pcm_24000" in p["url"] and p["key"] == "sk_prueba"
    assert p["cuerpo"]["previous_text"] == "antes" and "next_text" not in p["cuerpo"]
    assert p["cuerpo"]["voice_settings"] == {"speed": 1.1}
    with wave.open(str(d)) as w:
        assert w.getframerate() == 24000 and w.getnchannels() == 1 and w.getnframes() > 0


def test_errores_http(monkeypatch, tmp_path):
    llamadas = {"n": 0}

    def urlopen(req, timeout=None):
        llamadas["n"] += 1
        if llamadas["n"] == 1:
            raise urllib.error.HTTPError(req.full_url, 429, "rate", {}, io.BytesIO(b"{}"))
        return _Resp(_pcm(0.2))

    monkeypatch.setattr(el.urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(el.time, "sleep", lambda s: None)
    el.sintetizar("hola", "A" * 20, tmp_path / "a.wav", "k")
    assert llamadas["n"] == 2  # reintentó después del 429

    def no_autorizado(req, timeout=None):
        raise urllib.error.HTTPError(req.full_url, 401, "no", {}, io.BytesIO(b"{}"))

    monkeypatch.setattr(el.urllib.request, "urlopen", no_autorizado)
    with pytest.raises(SystemExit, match="401"):
        el.sintetizar("hola", "A" * 20, tmp_path / "b.wav", "k")


def test_voz_con_elevenlabs(api, tmp_path):
    g = {"voz": "Valentina", "motor": "elevenlabs", "escenas": [
        {"id": "a", "frases": [{"texto": "uno dos tres"}, {"texto": "cuatro cinco"}]},
        {"id": "b", "frases": [{"texto": "seis siete ocho nueve"}]},
    ]}
    gp = tmp_path / "guion.json"
    gp.write_text(json.dumps(g))
    out = tmp_path / "voz"
    assert voz.main([str(gp), "--out", str(out)]) == 0
    tts = [p for p in api if "/text-to-speech/" in p["url"]]
    assert len(tts) == 3 and all(("A" * 20) in p["url"] for p in tts)
    assert tts[1]["cuerpo"]["previous_text"] == "uno dos tres"
    assert tts[1]["cuerpo"]["next_text"] == "seis siete ocho nueve"
    t = json.loads((out / "tiempos.json").read_text())
    assert t["motor"] == "elevenlabs" and t["modelo"] == el.MODELO_DEFECTO
    assert "sk_prueba" not in (out / "tiempos.json").read_text()
    # segunda corrida: todo sale de la caché
    n = len(api)
    assert voz.main([str(gp), "--out", str(out)]) == 0
    assert len([p for p in api[n:] if "/text-to-speech/" in p["url"]]) == 0


def test_elevenlabs_exige_voz(api, tmp_path):
    gp = tmp_path / "guion.json"
    gp.write_text(json.dumps({"escenas": [{"id": "a", "frases": [{"texto": "hola"}]}]}))
    with pytest.raises(SystemExit, match="--voz"):
        voz.main([str(gp), "--out", str(tmp_path / "v"), "--motor", "elevenlabs"])
