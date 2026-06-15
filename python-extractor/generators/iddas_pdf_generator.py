def _pdf_escape(value):
    return str(value or "").replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def gerar_pdf_bilhete(bilhete: dict) -> bytes:
    """Generate a compact text-based PDF without adding extra dependencies."""
    ida = bilhete.get("ida") or {}
    volta = bilhete.get("volta") or {}
    bagagem = bilhete.get("bagagem") or {}
    passageiros = bilhete.get("passageiros") or []
    passenger_lines = [
        f"{passageiro.get('nome', '')} - E-ticket: {passageiro.get('eticket', '')}"
        for passageiro in passageiros
    ] or ["Passageiro não informado"]

    lines = [
        f"Bilhete {bilhete.get('companhia', '')}",
        f"Número da Compra: {bilhete.get('numeroCompra', '')}",
        f"Localizador: {bilhete.get('localizador', '')}",
        "",
        f"IDA: {ida.get('origem', '')} -> {ida.get('destino', '')} | {ida.get('data', '')}",
        f"{ida.get('saida', '')} -> {ida.get('chegada', '')} | Voo {ida.get('voo', '')}",
        "",
        f"VOLTA: {volta.get('origem', '')} -> {volta.get('destino', '')} | {volta.get('data', '')}",
        f"{volta.get('saida', '')} -> {volta.get('chegada', '')} | Voo {volta.get('voo', '')}",
        "",
        "Passageiros:",
        *passenger_lines,
        "",
        f"Bagagem ida: {bagagem.get('ida', '')}",
        f"Bagagem volta: {bagagem.get('volta', '')}",
        "",
        "MRL Travel",
    ]
    content_lines = ["BT", "/F1 12 Tf", "50 790 Td"]
    for index, line in enumerate(lines):
        if index:
            content_lines.append("0 -18 Td")
        content_lines.append(f"({_pdf_escape(line)}) Tj")
    content_lines.append("ET")
    stream = "\n".join(content_lines).encode("latin-1", errors="replace")

    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length " + str(len(stream)).encode("ascii") + b" >>\nstream\n" + stream + b"\nendstream",
    ]

    pdf = bytearray(b"%PDF-1.4\n")
    offsets = []
    for index, obj in enumerate(objects, start=1):
        offsets.append(len(pdf))
        pdf.extend(f"{index} 0 obj\n".encode("ascii"))
        pdf.extend(obj)
        pdf.extend(b"\nendobj\n")
    xref_offset = len(pdf)
    pdf.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    pdf.extend(b"0000000000 65535 f \n")
    for offset in offsets:
        pdf.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
    pdf.extend(
        f"trailer << /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_offset}\n%%EOF".encode(
            "ascii"
        )
    )
    return bytes(pdf)
