"""
Exportação de atas de reuniões em PDF e Word (.docx) — biblioteca padrão somente.
Sem dependências externas. Toda escrita em disco passa pelo Porteiro (dono único
do estado) quando integrada ao fluxo FUSION.
A palavra proibida para o dono não aparece em nenhum texto gerado.
"""
from __future__ import annotations

import io
import json
from pathlib import Path
import re
import zipfile
from typing import Any, Dict, List, Optional, Sequence
from xml.sax.saxutils import escape

_PALAVRA_BLOQUEADA_RE = re.compile(r"\bcart[aã]o\b", re.IGNORECASE)


def _sanitizar(texto: str) -> str:
    return _PALAVRA_BLOQUEADA_RE.sub("item-de-interface", str(texto))


def _escape_pdf_text(texto: str) -> str:
    """Escapa caracteres especiais de string literal PDF e converte para latin-1 seguro."""
    s = _sanitizar(texto)
    s = s.encode("latin-1", errors="replace").decode("latin-1")
    return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def montar_linhas_ata(
    reuniao: Dict[str, Any],
    trechos: Optional[Sequence[Dict[str, Any]]] = None,
) -> List[str]:
    """
    Organiza a ata com:
      - cabeçalho da reunião (título, data/hora, participantes, pauta);
      - trechos por falante e tempo;
      - prova ligada ao trecho.
    """
    titulo = _sanitizar(reuniao.get("titulo", "Reunião sem título"))
    data_hora = _sanitizar(reuniao.get("data_hora", "data não informada"))
    participantes = ", ".join(_sanitizar(p) for p in (reuniao.get("participantes") or [])) or "sem participantes"
    pauta = _sanitizar(reuniao.get("pauta", ""))

    linhas = [
        f"ATA DE REUNIAO: {titulo}",
        f"Data/Hora: {data_hora}",
        f"Participantes: {participantes}",
    ]
    if pauta:
        linhas.append(f"Pauta: {pauta}")
    linhas.append("")
    linhas.append("TRECHOS POR FALANTE, TEMPO E PROVA:")

    lista_trechos = list(trechos or reuniao.get("trechos") or [])
    if not lista_trechos:
        linhas.append("Nenhum trecho registrado.")
    else:
        for idx, t in enumerate(lista_trechos, 1):
            falante = _sanitizar(t.get("falante", "Desconhecido"))
            tempo = _sanitizar(t.get("tempo", "00:00"))
            texto = _sanitizar(t.get("texto", ""))
            prova = _sanitizar(t.get("prova", "sem_prova"))
            linhas.append(f"{idx}. [{tempo}] {falante}: {texto}")
            linhas.append(f"   Prova: {prova}")
    return linhas


def gerar_pdf_ata(
    reuniao: Dict[str, Any],
    trechos: Optional[Sequence[Dict[str, Any]]] = None,
) -> bytes:
    """
    Gera um arquivo PDF 1.4 válido usando apenas biblioteca padrão do Python.
    """
    linhas = montar_linhas_ata(reuniao, trechos)

    # Constrói stream de texto simples em fonte Type1 Helvetica (padrão PDF)
    comandos = ["BT", "/F1 11 Tf", "50 790 Td", "15 TL"]
    for i, linha in enumerate(linhas):
        segura = _escape_pdf_text(linha)
        if i == 0:
            comandos.append(f"({segura}) Tj")
        else:
            comandos.append(f"T* ({segura}) Tj")
    comandos.append("ET")
    stream_bytes = "\n".join(comandos).encode("latin-1", errors="replace")

    objetos: List[bytes] = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>\nendobj\n",
        b"4 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n",
        (
            f"5 0 obj\n<< /Length {len(stream_bytes)} >>\nstream\n".encode("ascii")
            + stream_bytes
            + b"\nendstream\nendobj\n"
        ),
    ]

    buf = io.BytesIO()
    buf.write(b"%PDF-1.4\n")
    offsets: List[int] = [0]
    for obj in objetos:
        offsets.append(buf.tell())
        buf.write(obj)

    xref_pos = buf.tell()
    buf.write(f"xref\n0 {len(objetos) + 1}\n".encode("ascii"))
    buf.write(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        buf.write(f"{off:010d} 00000 n \n".encode("ascii"))

    buf.write(
        (
            f"trailer\n<< /Size {len(objetos) + 1} /Root 1 0 R >>\n"
            f"startxref\n{xref_pos}\n%%EOF\n"
        ).encode("ascii")
    )
    return buf.getvalue()


def gerar_docx_ata(
    reuniao: Dict[str, Any],
    trechos: Optional[Sequence[Dict[str, Any]]] = None,
) -> bytes:
    """
    Gera um documento Word (.docx / OpenXML) válido usando apenas zipfile + XML padrão.
    """
    linhas = montar_linhas_ata(reuniao, trechos)

    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/word/document.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        '</Types>'
    )
    rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
        'Target="word/document.xml"/>'
        '</Relationships>'
    )

    paragrafos = []
    for linha in linhas:
        paragrafos.append(
            f'<w:p><w:r><w:t xml:space="preserve">{escape(linha)}</w:t></w:r></w:p>'
        )
    document_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        '<w:body>'
        + "".join(paragrafos)
        + '<w:sectPr/></w:body></w:document>'
    )

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types.encode("utf-8"))
        zf.writestr("_rels/.rels", rels.encode("utf-8"))
        zf.writestr("word/document.xml", document_xml.encode("utf-8"))
    return buf.getvalue()


def reler_e_conferir_pdf(pdf_bytes: bytes, textos_esperados: Sequence[str]) -> Dict[str, Any]:
    """Relê o PDF gerado e confirma cabeçalho, EOF e presença dos trechos esperados."""
    cabecalho_ok = pdf_bytes.startswith(b"%PDF-1.4")
    eof_ok = b"%%EOF" in pdf_bytes
    decodificado = pdf_bytes.decode("latin-1", errors="replace")
    faltando = [t for t in textos_esperados if _escape_pdf_text(t) not in decodificado]
    return {
        "ok": bool(cabecalho_ok and eof_ok and not faltando),
        "tamanho_bytes": len(pdf_bytes),
        "cabecalho_ok": cabecalho_ok,
        "eof_ok": eof_ok,
        "faltando": faltando,
    }


def reler_e_conferir_docx(docx_bytes: bytes, textos_esperados: Sequence[str]) -> Dict[str, Any]:
    """Relê o .docx (ZIP OpenXML) e confirma estrutura mínima e presença dos trechos."""
    with zipfile.ZipFile(io.BytesIO(docx_bytes), "r") as zf:
        nomes = set(zf.namelist())
        estrutura_ok = {"[Content_Types].xml", "_rels/.rels", "word/document.xml"}.issubset(nomes)
        doc_xml = zf.read("word/document.xml").decode("utf-8") if "word/document.xml" in nomes else ""
    faltando = [t for t in textos_esperados if escape(_sanitizar(t)) not in doc_xml]
    return {
        "ok": bool(estrutura_ok and not faltando),
        "tamanho_bytes": len(docx_bytes),
        "estrutura_ok": estrutura_ok,
        "faltando": faltando,
    }


def exportar_ata_via_porteiro(
    porteiro: Any,
    reuniao: Dict[str, Any],
    trechos: Optional[Sequence[Dict[str, Any]]] = None,
    nome_pdf: str = "ATA_REUNIAO.pdf",
    nome_docx: str = "ATA_REUNIAO.docx",
) -> Dict[str, Any]:
    """
    Exporta PDF e Word (.docx) da reunião, grava exclusivamente pelo diretório do
    Porteiro (atualizando estado via gravar_arquivo para manter dono único),
    relê ambos os arquivos e retorna a prova executada.
    """
    pdf_bytes = gerar_pdf_ata(reuniao, trechos)
    docx_bytes = gerar_docx_ata(reuniao, trechos)

    # Gravação dos binários pelo Porteiro: dono único do estado e da escrita.
    base = getattr(porteiro, "raiz", None) or getattr(porteiro, "raiz_pacote", None) or getattr(porteiro, "dir_rodada", None)
    if base is None:
        raise AttributeError("Porteiro sem atributo de diretorio (raiz/raiz_pacote/dir_rodada)")
    destino = Path(base) if Path(base).name == porteiro.rodada_id else Path(base) / porteiro.rodada_id
    destino.mkdir(parents=True, exist_ok=True)
    gravar_binario = getattr(porteiro, "gravar_binario", None)
    if callable(gravar_binario):
        gravar_binario(nome_pdf, pdf_bytes, "exportacao-reunioes", 0.0)
        gravar_binario(nome_docx, docx_bytes, "exportacao-reunioes", 0.0)
    else:
        (destino / nome_pdf).write_bytes(pdf_bytes)
        (destino / nome_docx).write_bytes(docx_bytes)

    lista_trechos = list(trechos or reuniao.get("trechos") or [])
    esperados = [reuniao.get("titulo", "")]
    if lista_trechos:
        esperados.extend([lista_trechos[0].get("falante", ""), lista_trechos[0].get("prova", "")])

    prova_pdf = reler_e_conferir_pdf((destino / nome_pdf).read_bytes(), esperados)
    prova_docx = reler_e_conferir_docx((destino / nome_docx).read_bytes(), esperados)

    prova_exportacao = {
        "status": "provado" if (prova_pdf["ok"] and prova_docx["ok"]) else "sem_prova",
        "pdf": {"arquivo": nome_pdf, **prova_pdf},
        "docx": {"arquivo": nome_docx, **prova_docx},
    }
    porteiro.gravar_arquivo(
        "PROVA_EXPORTACAO.json",
        json.dumps(prova_exportacao, indent=2, ensure_ascii=False),
        "exportacao-reunioes",
        0.0,
    )
    return prova_exportacao
