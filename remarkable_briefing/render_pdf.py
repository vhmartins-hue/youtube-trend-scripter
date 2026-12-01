#!/usr/bin/env python3
"""Gera o PDF do briefing diário no formato da tela do reMarkable 2.

Uso: python3 render_pdf.py briefing.json saida.pdf

Página = 157,8 x 210,4 mm (1404 x 1872 px a 226 dpi): o PDF abre em tela cheia,
sem zoom. Tipografia grande, alto contraste, sem cor (e-ink). Termina com uma
página pautada para anotar à mão.

Esquema do JSON (campos ausentes são pulados):
{
  "data": "2026-12-01",
  "recomendacao": "Uma linha: o tema a gravar e por quê.",
  "clima": <saída do weather.py>,
  "longos":  [{"titulo","canal","inscritos","views","sinal","link","angulo"}],
  "shorts":  [{"titulo","canal","inscritos","views","sinal","link","angulo"}],
  "noticias":[{"titulo","resumo","fonte","data"}],
  "ideias":  [{"titulo","angulo","formato"}],
  "rodape":  "fontes usadas, créditos, avisos"
}
"""
import json, sys, datetime as dt
from reportlab.lib.pagesizes import mm
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from reportlab.platypus import (BaseDocTemplate, Frame, PageTemplate, Paragraph, Spacer,
                                Table, TableStyle, PageBreak, KeepTogether, Flowable)
from reportlab.lib import colors
from xml.sax.saxutils import escape

W, H = 157.8 * mm, 210.4 * mm
M = 9 * mm
DIAS = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]
MESES = ["", "jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]

BASE = dict(fontName="Helvetica", textColor=colors.black, alignment=TA_LEFT)


def ps(name, **kw):
    return ParagraphStyle(name, **{**BASE, **kw})


S = {
    "h1": ps("h1", fontName="Helvetica-Bold", fontSize=20, leading=23),
    "sub": ps("sub", fontSize=10, leading=13, textColor=colors.HexColor("#444444")),
    "h2": ps("h2", fontName="Helvetica-Bold", fontSize=13.5, leading=17,
                         spaceBefore=9, spaceAfter=4),
    "item": ps("item", fontName="Helvetica-Bold", fontSize=11, leading=13.5),
    "body": ps("body", fontSize=10, leading=13),
    "meta": ps("meta", fontSize=8.5, leading=11, textColor=colors.HexColor("#555555")),
    "rec": ps("rec", fontSize=11, leading=14.5),
    "cell": ps("cell", fontSize=9.5, leading=12),
    "cellb": ps("cellb", fontName="Helvetica-Bold", fontSize=10, leading=12.5),
}


def t(s):
    """Escapa e remove o que a fonte base não desenha (emojis etc.)."""
    s = "" if s is None else str(s)
    s = "".join(ch for ch in s if ord(ch) < 256 or ch in "–—‘’“”…•")
    return escape(s.strip())


def num(n):
    try:
        n = float(n)
    except (TypeError, ValueError):
        return t(n)
    for lim, suf in ((1e6, " mi"), (1e3, " mil")):
        if n >= lim:
            v = n / lim
            return (f"{v:.1f}".rstrip("0").rstrip(".") + suf).replace(".", ",")
    return str(int(n))


def data_br(iso):
    d = dt.date.fromisoformat(iso)
    return f"{DIAS[d.weekday()]}, {d.day} {MESES[d.month]}"


class Rule(Flowable):
    def __init__(self, width, thick=0.6, gap=3):
        super().__init__()
        self.width, self.thick, self.gap = width, thick, gap

    def wrap(self, *a):
        return self.width, self.gap * 2

    def draw(self):
        self.canv.setLineWidth(self.thick)
        self.canv.line(0, self.gap, self.width, self.gap)


class Lines(Flowable):
    """Pauta para escrever à mão até o fim da página."""
    def __init__(self, width, height, step=8 * mm):
        super().__init__()
        self.width, self.height, self.step = width, height, step

    def wrap(self, aw, ah):
        self.height = min(self.height, ah)
        return self.width, self.height

    def draw(self):
        c = self.canv
        c.setStrokeColor(colors.HexColor("#999999"))
        c.setLineWidth(0.35)
        y = self.height - self.step
        while y > 0:
            c.line(0, y, self.width, y)
            y -= self.step


def footer(canv, doc):
    canv.saveState()
    canv.setFont("Helvetica", 7.5)
    canv.setFillColor(colors.HexColor("#666666"))
    canv.drawString(M, 5 * mm, doc._rodape)
    canv.drawRightString(W - M, 5 * mm, str(doc.page))
    canv.restoreState()


def bloco_clima(clima, largura):
    out = [Paragraph("Tempo", S["h2"])]
    cidades = (clima or {}).get("cidades") or []
    if not cidades:
        return out + [Paragraph("Previsão indisponível hoje.", S["meta"])]
    for c in cidades:
        dias = c.get("dias") or []
        if not dias:
            out.append(Paragraph(f"<b>{t(c['cidade'])}</b>: previsão indisponível.", S["body"]))
            continue
        head = [Paragraph(f"<b>{t(c['cidade'])}</b>", S["cellb"])]
        row = [Paragraph("", S["cell"])]
        head += [Paragraph(("Hoje" if i == 0 else data_br(d["data"]).split(",")[0].capitalize()),
                           S["cellb"]) for i, d in enumerate(dias)]
        for d in dias:
            chuva = f"{d['chuva_mm']} mm".replace(".", ",") if d.get("chuva_mm") else "sem chuva"
            if d.get("chuva_prob") is not None:
                chuva += f" ({d['chuva_prob']}%)"
            row.append(Paragraph(f"<b>{d['min']}° / {d['max']}°</b><br/>{t(d['condicao'])}<br/>"
                                 f"<font size=8.5>{chuva}</font>", S["cell"]))
        cw = [largura * 0.25] + [largura * 0.75 / len(dias)] * len(dias)
        tb = Table([head, row], colWidths=cw)
        tb.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LINEBELOW", (0, 0), (-1, 0), 0.4, colors.black),
            ("LEFTPADDING", (0, 0), (-1, -1), 2), ("RIGHTPADDING", (0, 0), (-1, -1), 3),
            ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ]))
        out += [tb, Spacer(1, 4)]
    fontes = sorted({c.get("fonte") for c in cidades if c.get("fonte")})
    if fontes:
        out.append(Paragraph("Fonte: " + t(", ".join(fontes)), S["meta"]))
    return out


def bloco_videos(titulo, itens):
    if not itens:
        return []
    out = [Paragraph(titulo, S["h2"])]
    for i, v in enumerate(itens, 1):
        meta = " · ".join(x for x in [
            t(v.get("canal")),
            f"{num(v['inscritos'])} inscritos" if v.get("inscritos") else "",
            f"{num(v['views'])} views" if v.get("views") else "",
            t(v.get("sinal")),
        ] if x)
        partes = [Paragraph(f"{i}. {t(v.get('titulo'))}", S["item"]), Paragraph(meta, S["meta"])]
        if v.get("angulo"):
            partes.append(Paragraph(f"<b>Ângulo Caqui Roxo:</b> {t(v['angulo'])}", S["body"]))
        if v.get("link"):
            partes.append(Paragraph(t(v["link"]), S["meta"]))
        partes.append(Spacer(1, 6))
        out.append(KeepTogether(partes))
    return out


def bloco_noticias(itens):
    if not itens:
        return []
    out = [Paragraph("Notícias do nicho", S["h2"])]
    for n in itens:
        meta = " · ".join(x for x in [t(n.get("fonte")), t(n.get("data"))] if x)
        out.append(KeepTogether([
            Paragraph(t(n.get("titulo")), S["item"]),
            Paragraph(t(n.get("resumo")), S["body"]),
            Paragraph(meta, S["meta"]), Spacer(1, 6)]))
    return out


def bloco_ideias(itens):
    if not itens:
        return []
    out = [Paragraph("Ideias para gravar", S["h2"])]
    for i, n in enumerate(itens, 1):
        fmt = f" <font size=8.5>[{t(n['formato'])}]</font>" if n.get("formato") else ""
        out.append(KeepTogether([
            Paragraph(f"{i}. {t(n.get('titulo'))}{fmt}", S["item"]),
            Paragraph(t(n.get("angulo")), S["body"]), Spacer(1, 6)]))
    return out


def main(src, dst):
    b = json.load(open(src, encoding="utf-8"))
    hoje = b.get("data") or dt.date.today().isoformat()
    doc = BaseDocTemplate(dst, pagesize=(W, H), leftMargin=M, rightMargin=M,
                          topMargin=M, bottomMargin=11 * mm,
                          title=f"Briefing {hoje}", author="Briefing diário")
    doc._rodape = f"Briefing {data_br(hoje)}"[:90]
    frame = Frame(M, 11 * mm, W - 2 * M, H - M - 11 * mm, id="f",
                  leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    doc.addPageTemplates([PageTemplate(id="p", frames=[frame], onPage=footer)])
    lw = W - 2 * M

    story = [Paragraph("Briefing do dia", S["h1"]),
             Paragraph(data_br(hoje).capitalize() + " · nicho tributário / MEI", S["sub"]),
             Rule(lw, 1.2, 4)]
    if b.get("recomendacao"):
        story += [Spacer(1, 3), Paragraph(f"<b>Hoje:</b> {t(b['recomendacao'])}", S["rec"])]
    story += bloco_clima(b.get("clima"), lw)
    story += bloco_videos("Longos bombando (7 dias)", b.get("longos"))
    story += bloco_videos("Shorts bombando", b.get("shorts"))
    story += bloco_noticias(b.get("noticias"))
    story += bloco_ideias(b.get("ideias"))
    if b.get("rodape"):
        story += [Spacer(1, 6), Rule(lw, 0.4), Paragraph(t(b["rodape"]), S["meta"])]
    story += [PageBreak(), Paragraph("Anotações", S["h2"]),
              Paragraph("Escreva aqui suas ideias e perguntas.", S["meta"]),
              Spacer(1, 4), Lines(lw, H)]
    doc.build(story)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
