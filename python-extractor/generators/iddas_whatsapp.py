from datetime import datetime


def format_date(value):
    if not value:
        return ""
    try:
        return datetime.strptime(value, "%Y-%m-%d").strftime("%d/%m/%Y")
    except ValueError:
        return value


def gerar_mensagem_whatsapp(bilhete: dict) -> str:
    passageiros = bilhete.get("passageiros") or []
    lista_passageiros = "\n".join(
        f"- {passageiro.get('nome', '')}"
        f"{' | E-ticket: ' + passageiro.get('eticket', '') if passageiro.get('eticket') else ''}"
        for passageiro in passageiros
    ) or "- Passageiro não informado"

    ida = bilhete.get("ida") or {}
    volta = bilhete.get("volta") or {}
    bagagem = bilhete.get("bagagem") or {}

    return "\n".join(
        [
            f"*Bilhete {bilhete.get('companhia', '')}*",
            "",
            f"*Número da Compra:* {bilhete.get('numeroCompra', '') or 'Não informado'}",
            f"*Localizador:* {bilhete.get('localizador', '') or 'Não informado'}",
            "",
            f"*IDA - {ida.get('origemNome') or ida.get('origem', '')} -> {ida.get('destinoNome') or ida.get('destino', '')}*",
            format_date(ida.get("data", "")),
            f"{ida.get('saida', '--:--')} -> {ida.get('chegada', '--:--')}",
            f"Voo {ida.get('voo', '') or 'não informado'} | {ida.get('trechos', 1)} trecho(s)",
            "",
            f"*VOLTA - {volta.get('origemNome') or volta.get('origem', '')} -> {volta.get('destinoNome') or volta.get('destino', '')}*",
            format_date(volta.get("data", "")),
            f"{volta.get('saida', '--:--')} -> {volta.get('chegada', '--:--')}",
            f"Voo {volta.get('voo', '') or 'não informado'} | {volta.get('trechos', 1)} trecho(s)",
            "",
            "*Passageiro(s):*",
            lista_passageiros,
            "",
            f"Bagagem Ida: {bagagem.get('ida', '') or 'Não informado'}",
            f"Bagagem Volta: {bagagem.get('volta', '') or 'Não informado'}",
            "",
            "_MRL Travel - Viagens com quem entende_",
        ]
    )
