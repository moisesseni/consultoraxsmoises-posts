#!/usr/bin/env python3
"""Gerador de artes e Reels do @consultoraxsmoises.

Uso:  python3 scripts/gerar.py spec.json
spec.json pode ser um objeto ou uma lista de objetos:

  {"tipo": "post",  "arquivo": "posts/2026-12-04.jpg",
   "selo": "Conta acima de R$ 400?", "titulo": "Precisa instalar placa?",
   "destaque": "Não.", "linhas": ["O desconto vem direto na conta da Cemig.", "Sem obra e sem instalação."],
   "chamada": "Comenta CONTA que eu faço sua simulação"}

  {"tipo": "story", "arquivo": "stories/2026-12-04.jpg", ... mesmos campos do post}

  {"tipo": "reel", "arquivo": "reels/2026-12-04.mp4",
   "nome": "Seu Zé", "negocio": "padaria", "cidade": "São João del-Rei",
   "conta": 800, "camisa": "#e4572e"}
   -> também grava a capa em <arquivo>.jpg; tem narração (voz pt-BR offline)
   Opcional: "genero": "f"/"m" (padrão: "f" se o nome começa com "Dona").
   Opcional: "audios": ["cena1.wav", ..., "cena5.wav"] usa a voz gravada do Moisés no lugar da voz sintética.
   Dependências: pip install --break-system-packages "sherpa-onnx<2" num2words  (ffmpeg e Pillow)

Cores e fontes seguem a capa do perfil (azul-marinho + amarelo).
"""
import json, math, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

NAVY = (27, 36, 84); NAVY2 = (38, 50, 112); NAVY3 = (48, 62, 135)
YEL = (255, 196, 37); WHITE = (255, 255, 255); SOFT = (196, 205, 235)
RED = (230, 72, 72); GREEN = (46, 170, 98); SKIN = (241, 194, 150); HAIR = (60, 40, 30)
FD = None
for d in ["/usr/share/fonts/truetype/google-fonts/ofl/firasans/", "/usr/share/fonts/truetype/firasans/"]:
    if os.path.exists(d + "FiraSans-Black.ttf"):
        FD = d
def font(w, s):
    if FD:
        return ImageFont.truetype(FD + "FiraSans-" + w + ".ttf", s)
    return ImageFont.truetype("DejaVuSans-Bold.ttf", s)

HANDLE = "@consultoraxsmoises"

def hexrgb(h):
    h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

def wrap(d, text, f, maxw):
    words, lines, cur = text.replace("R$ ", "R$ ").split(" "), [], ""
    words = [w for w in words if w]
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= maxw: cur = t
        else:
            if cur: lines.append(cur)
            cur = w
    if cur: lines.append(cur)
    return lines

def fundo(W, H):
    im = Image.new("RGB", (W, H), NAVY); d = ImageDraw.Draw(im)
    d.polygon([(0, int(H * .72)), (W, int(H * .52)), (W, int(H * .60)), (0, int(H * .80))], fill=NAVY2)
    d.ellipse((W - 260, -200, W + 200, 260), fill=NAVY3)
    return im, d

def pill(d, x, y, text, f, bg=YEL, fg=NAVY, pad=26, center=None):
    w = d.textlength(text, font=f); h = f.size + 22
    if center is not None: x = center - (w + 2 * pad) / 2
    d.rounded_rectangle((x, y, x + w + 2 * pad, y + h), radius=h // 2, fill=bg)
    d.text((x + pad, y + 9), text, font=f, fill=fg)
    return y + h

def arte(spec, W, H):
    im, d = fundo(W, H); M = 90; y = 300 if H > 1500 else 110
    if spec.get("selo"):
        y = pill(d, M, y, spec["selo"], font("SemiBold", 40)) + 50
    for ln in wrap(d, spec.get("titulo", ""), font("ExtraBold", 86), W - 2 * M):
        d.text((M, y), ln, font=font("ExtraBold", 86), fill=WHITE); y += 100
    if spec.get("destaque"):
        y += 10
        for ln in wrap(d, spec["destaque"], font("Black", 150), W - 2 * M):
            d.text((M - 6, y), ln, font=font("Black", 150), fill=YEL); y += 165
    y += 30
    for item in spec.get("linhas", []):
        d.ellipse((M, y + 12, M + 40, y + 52), fill=YEL)
        d.line([(M + 10, y + 32), (M + 18, y + 41), (M + 31, y + 22)], fill=NAVY, width=6)
        ls = wrap(d, item, font("SemiBold", 48), W - 2 * M - 70)
        for ln in ls:
            d.text((M + 66, y), ln, font=font("SemiBold", 48), fill=WHITE); y += 62
        y += 22
    rod_y = H - (150 if H > 1500 else 110)
    if spec.get("chamada"):
        f = font("ExtraBold", 46)
        ls = wrap(d, spec["chamada"], f, W - 2 * M - 60)
        bh = len(ls) * 58 + 50
        yb = rod_y - 40 - bh
        d.rounded_rectangle((M, yb, W - M, yb + bh), radius=36, fill=YEL)
        yy = yb + 25
        for ln in ls:
            d.text((W / 2 - d.textlength(ln, font=f) / 2, yy), ln, font=f, fill=NAVY); yy += 58
    yb = rod_y
    rod = "Moisés Seni | Consultor autorizado AXS Energia"
    d.text((W / 2 - d.textlength(rod, font=font("SemiBold", 34)) / 2, yb), rod, font=font("SemiBold", 34), fill=WHITE)
    d.text((W / 2 - d.textlength(HANDLE, font=font("Regular", 32)) / 2, yb + 46), HANDLE, font=font("Regular", 32), fill=SOFT)
    return im

# ---------------- personagem ----------------
def boneco(d, cx, cy, s=1.0, humor="normal", camisa=(228, 87, 46), t=0.0, fem=False):
    """Personagem original em estilo flat. cx,cy = centro do tronco. fem=True: cabelo comprido."""
    b = math.sin(t * 6) * 6 * s if humor == "feliz" else 0
    cy += b
    # pernas
    d.rounded_rectangle((cx - 70 * s, cy + 150 * s, cx - 15 * s, cy + 330 * s), radius=20 * s, fill=(40, 52, 90))
    d.rounded_rectangle((cx + 15 * s, cy + 150 * s, cx + 70 * s, cy + 330 * s), radius=20 * s, fill=(40, 52, 90))
    d.ellipse((cx - 90 * s, cy + 310 * s, cx - 5 * s, cy + 350 * s), fill=(30, 30, 30))
    d.ellipse((cx + 5 * s, cy + 310 * s, cx + 90 * s, cy + 350 * s), fill=(30, 30, 30))
    # braços
    if humor == "feliz":
        d.line([(cx - 100 * s, cy - 60 * s), (cx - 170 * s, cy - 190 * s)], fill=SKIN, width=int(34 * s))
        d.line([(cx + 100 * s, cy - 60 * s), (cx + 170 * s, cy - 190 * s)], fill=SKIN, width=int(34 * s))
    elif humor == "triste":
        d.line([(cx - 100 * s, cy - 50 * s), (cx - 60 * s, cy - 150 * s)], fill=SKIN, width=int(34 * s))
        d.line([(cx + 100 * s, cy - 50 * s), (cx + 60 * s, cy - 150 * s)], fill=SKIN, width=int(34 * s))
    else:
        d.line([(cx - 105 * s, cy - 60 * s), (cx - 130 * s, cy + 90 * s)], fill=SKIN, width=int(34 * s))
        d.line([(cx + 105 * s, cy - 60 * s), (cx + 130 * s, cy + 90 * s)], fill=SKIN, width=int(34 * s))
    # tronco
    d.rounded_rectangle((cx - 110 * s, cy - 100 * s, cx + 110 * s, cy + 170 * s), radius=60 * s, fill=camisa)
    # cabeça
    hy = cy - 200 * s
    if fem:  # cabelo comprido atrás da cabeça
        d.rounded_rectangle((cx - 122 * s, hy - 100 * s, cx + 122 * s, hy + 125 * s), radius=70 * s, fill=HAIR)
    d.rectangle((cx - 28 * s, hy + 70 * s, cx + 28 * s, cy - 90 * s), fill=SKIN)
    d.ellipse((cx - 105 * s, hy - 105 * s, cx + 105 * s, hy + 105 * s), fill=SKIN)
    d.chord((cx - 108 * s, hy - 112 * s, cx + 108 * s, hy + 40 * s), 180, 360, fill=HAIR)
    # olhos
    for ex in (-38, 38):
        d.ellipse((cx + (ex - 11) * s, hy - 10 * s, cx + (ex + 11) * s, hy + 14 * s), fill=(35, 35, 35))
        if humor == "triste":
            d.line([(cx + (ex - 22) * s, hy - 38 * s + (8 * s if ex < 0 else -8 * s) * -1), (cx + (ex + 22) * s, hy - 38 * s + (8 * s if ex < 0 else -8 * s))], fill=HAIR, width=int(7 * s))
    # boca
    if humor == "feliz":
        d.chord((cx - 45 * s, hy + 20 * s, cx + 45 * s, hy + 80 * s), 0, 180, fill=(150, 40, 40))
    elif humor == "triste":
        d.arc((cx - 35 * s, hy + 45 * s, cx + 35 * s, hy + 85 * s), 200, 340, fill=(90, 40, 40), width=int(7 * s))
    else:
        d.arc((cx - 35 * s, hy + 25 * s, cx + 35 * s, hy + 60 * s), 20, 160, fill=(90, 40, 40), width=int(7 * s))
    if humor == "triste":  # gota de suor
        d.ellipse((cx + 85 * s, hy - 40 * s, cx + 110 * s, hy - 5 * s), fill=(120, 190, 255))

def nota(d, x, y, ang=0, s=1.0):
    w, h = 150 * s, 76 * s
    d.rounded_rectangle((x, y, x + w, y + h), radius=10 * s, fill=GREEN)
    d.ellipse((x + w / 2 - 22 * s, y + h / 2 - 22 * s, x + w / 2 + 22 * s, y + h / 2 + 22 * s), outline=WHITE, width=int(4 * s))
    d.text((x + w / 2 - 14 * s, y + h / 2 - 22 * s), "$", font=font("Black", int(38 * s)), fill=WHITE)

def texto_centro(d, W, y, text, f, fill=WHITE, maxw=960, lh=None):
    lh = lh or int(f.size * 1.18)
    for ln in wrap(d, text, f, maxw):
        d.text((W / 2 - d.textlength(ln, font=f) / 2, y), ln, font=f, fill=fill); y += lh
    return y

def brl(v):
    return "R$ " + f"{v:,.0f}".replace(",", ".")

def conta_card(d, x, y, valor, cor=WHITE, risco=False):
    d.rounded_rectangle((x, y, x + 520, y + 300), radius=30, fill=WHITE)
    d.text((x + 40, y + 30), "CONTA DE LUZ", font=font("ExtraBold", 40), fill=NAVY)
    d.line([(x + 40, y + 90), (x + 480, y + 90)], fill=(220, 220, 230), width=4)
    d.text((x + 40, y + 115), "Total do mês", font=font("Medium", 34), fill=(110, 110, 130))
    f = font("Black", 86)
    d.text((x + 40, y + 160), brl(valor), font=f, fill=cor)
    if risco:
        w = d.textlength(brl(valor), font=f)
        d.line([(x + 30, y + 215), (x + 50 + w, y + 205)], fill=RED, width=10)

# ---------------- voz (TTS offline, voz pt-BR "faber" do projeto Piper) ----------------
VOZ_URL = "https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/vits-piper-pt_BR-faber-medium.tar.bz2"
VOZ_DIR = "/tmp/voz/vits-piper-pt_BR-faber-medium/"
_tts = None
def _voz():
    """Requer: pip install --break-system-packages "sherpa-onnx<2" num2words"""
    global _tts
    if _tts: return _tts
    import sherpa_onnx
    if not os.path.exists(VOZ_DIR + "tokens.txt"):
        os.makedirs("/tmp/voz", exist_ok=True)
        subprocess.run(["curl", "-sL", "-o", "/tmp/voz/v.tar.bz2", VOZ_URL], check=True)
        subprocess.run(["tar", "-xjf", "/tmp/voz/v.tar.bz2", "-C", "/tmp/voz"], check=True)
    cfg = sherpa_onnx.OfflineTtsConfig(model=sherpa_onnx.OfflineTtsModelConfig(
        vits=sherpa_onnx.OfflineTtsVitsModelConfig(model=VOZ_DIR + "pt_BR-faber-medium.onnx",
             tokens=VOZ_DIR + "tokens.txt", data_dir=VOZ_DIR + "espeak-ng-data"), num_threads=2))
    _tts = sherpa_onnx.OfflineTts(cfg)
    return _tts

def falar(texto):
    import numpy as np
    a = _voz().generate(texto, sid=0, speed=1.08)
    return np.clip(np.array(a.samples, dtype="float32"), -1, 1), a.sample_rate

def extenso(v):
    from num2words import num2words
    return num2words(int(v), lang="pt_BR").replace(",", "")

def topo(d, W):
    """Faixa fixa com nome e telefone, em todos os quadros."""
    d.rounded_rectangle((60, 150, W - 60, 262), radius=56, fill=YEL)
    f1 = font("ExtraBold", 44); f2 = font("Black", 50)
    t1 = "Moisés Seni  •  "; t2 = "(32) 99809-8119"
    w = d.textlength(t1, font=f1) + d.textlength(t2, font=f2)
    x = W / 2 - w / 2
    d.text((x, 177), t1, font=f1, fill=NAVY)
    d.text((x + d.textlength(t1, font=f1), 172), t2, font=f2, fill=NAVY)

def reel(spec):
    import numpy as np, wave
    W, H, FPS = 1080, 1920, 30
    nome = spec.get("nome", "Seu Zé"); neg = spec.get("negocio", "padaria")
    cid = spec.get("cidade", "São João del-Rei"); conta = int(spec.get("conta", 800))
    cam = hexrgb(spec.get("camisa", "#e4572e"))
    eco = round(conta * 0.33); nova = conta - eco; anual = eco * 12
    fem = spec.get("genero", "f" if nome.lower().startswith("dona") else "m") == "f"
    o_a, dono, ele = ("a", "dona", "ela") if fem else ("o", "dono", "ele")
    falas = {
        "apresenta": f"Ess{'a' if fem else 'e'} é {o_a} {nome}, {dono} de {neg} em {cid}.",
        "conta": f"Todo mês, {ele} paga {extenso(conta)} reais na conta da Cemig.",
        "perde": f"Mas {ele} não sabe do desconto, e perde {extenso(eco)} reais por mês. São {extenso(anual)} reais por ano!",
        "desconto": f"Com desconto a partir de trinta e três por cento, a conta cai pra {extenso(nova)} reais. Sem obra, sem instalação e sem fidelidade.",
        "cta": "Sua conta da Cemig passa de quatrocentos reais? Comenta conta, que eu faço sua simulação grátis. Fala com o Moisés!",
    }
    ordem = ["apresenta", "conta", "perde", "desconto", "cta"]
    audios, cenas, sr = [], [], 22050
    externos = spec.get("audios")  # 5 arquivos .wav (voz do Moisés), um por cena, na ordem
    for idx, c in enumerate(ordem):
        if externos:
            ww = wave.open(externos[idx]); sr = ww.getframerate()
            a = np.frombuffer(ww.readframes(ww.getnframes()), dtype="<i2").astype("float32") / 32768
            if ww.getnchannels() == 2: a = a.reshape(-1, 2).mean(axis=1)
            ww.close()
        else:
            a, sr = falar(falas[c])
        pad = np.zeros(int(sr * 0.45), dtype="float32")
        audios.append(np.concatenate([np.zeros(int(sr * 0.15), dtype="float32"), a, pad]))
        cenas.append((len(audios[-1]) / sr, c))
    voz = np.concatenate(audios)
    out = spec["arquivo"]; os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    wav = out.rsplit(".", 1)[0] + ".wav"
    w = wave.open(wav, "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
    w.writeframes((voz * 32767).astype("<i2").tobytes()); w.close()
    total = len(voz) / sr
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                          "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", wav,
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
                          "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2", "-shortest",
                          "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    capa = None; DY = 110
    for i in range(int(total * FPS) + 1):
        t = i / FPS; acc = 0; lt = 0; nomec = ordem[-1]
        for dur, c in cenas:
            if t < acc + dur: lt = t - acc; nomec = c; break
            acc += dur
        im, d = fundo(W, H)
        k = min(1, lt / 0.4)
        if nomec == "apresenta":
            texto_centro(d, W, 230 + DY, f"Ess{'a' if fem else 'e'} é {o_a} {nome}", font("Black", 96), YEL)
            texto_centro(d, W, 360 + DY, f"{dono} de {neg} em {cid}", font("SemiBold", 60))
            boneco(d, W / 2, 1180 + DY + (1 - k) * 300, 1.5, "normal", cam, lt, fem)
        elif nomec == "conta":
            texto_centro(d, W, 200 + DY, f"Todo mês {ele} paga", font("SemiBold", 66))
            conta_card(d, W / 2 - 260, 330 + DY, int(conta * min(1, lt / 1.6)), NAVY)
            boneco(d, W / 2, 1290 + DY, 1.3, "triste", cam, lt, fem)
        elif nomec == "perde":
            texto_centro(d, W, 190 + DY, f"Mas {ele} não sabe do desconto...", font("ExtraBold", 64))
            texto_centro(d, W, 330 + DY, f"e perde {brl(eco)} por mês", font("Black", 80), YEL)
            texto_centro(d, W, 440 + DY, f"({brl(anual)} por ano!)", font("SemiBold", 52))
            boneco(d, W / 2, 1320 + DY, 1.3, "triste", cam, lt, fem)
            for j in range(6):
                fase = (lt * 0.9 + j / 6) % 1
                nota(d, 160 + j * 140 + math.sin(lt * 3 + j) * 40, 1080 + DY - fase * 480, s=0.9)
        elif nomec == "desconto":
            texto_centro(d, W, 170 + DY, "Com desconto a partir de 33%", font("ExtraBold", 64))
            conta_card(d, W / 2 - 260, 290 + DY, conta, (150, 150, 160), risco=True)
            f = font("Black", 92); txt = brl(nova)
            d.rounded_rectangle((W / 2 - 300, 630 + DY, W / 2 + 300, 780 + DY), radius=40, fill=YEL)
            d.text((W / 2 - d.textlength(txt, font=f) / 2, 652 + DY), txt, font=f, fill=NAVY)
            texto_centro(d, W, 810 + DY, "sem obra • sem instalação • sem fidelidade", font("SemiBold", 42), SOFT)
            boneco(d, W / 2, 1370 + DY, 1.25, "feliz", cam, lt, fem)
        else:
            texto_centro(d, W, 230 + DY, "Sua conta da Cemig passa de R$ 400?", font("Black", 88), WHITE, lh=104)
            d.rounded_rectangle((90, 720 + DY, W - 90, 940 + DY), radius=50, fill=YEL)
            texto_centro(d, W, 760 + DY, "Comenta CONTA", font("Black", 100), NAVY)
            texto_centro(d, W, 1010 + DY, "que eu faço sua simulação grátis", font("SemiBold", 52))
            boneco(d, W / 2, 1480 + DY, 0.95, "feliz", cam, lt, fem)
        topo(d, W)
        if nomec == "desconto" and capa is None and lt > 1.0:
            capa = im.copy()
        p.stdin.write(im.tobytes())
    p.stdin.close(); p.wait()
    os.remove(wav)
    (capa or im).save(out.rsplit(".", 1)[0] + ".jpg", quality=92)
    return out

def main():
    spec = json.load(open(sys.argv[1]))
    for s in (spec if isinstance(spec, list) else [spec]):
        os.makedirs(os.path.dirname(s["arquivo"]) or ".", exist_ok=True)
        if s["tipo"] == "post":
            arte(s, 1080, 1350).save(s["arquivo"], quality=92)
        elif s["tipo"] == "story":
            arte(s, 1080, 1920).save(s["arquivo"], quality=92)
        elif s["tipo"] == "reel":
            reel(s)
        print("ok", s["arquivo"])

if __name__ == "__main__":
    main()
