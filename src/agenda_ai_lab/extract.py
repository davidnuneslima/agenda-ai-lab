import sys
from datetime import date, timedelta
from typing import Literal

import ollama
from pydantic import BaseModel, Field

MODEL = "qwen2.5:7b"
DIAS = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]
DiaSemana = Literal["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]
Servico = Literal["unha", "cilios", "sobrancelha", "estetica", "outro"]


class ExtracaoLLM(BaseModel):
    """O que o LLM extrai: só o que está escrito na mensagem, sem cálculo."""
    servico: Servico
    relativo: Literal["hoje", "amanha"] | None = Field(None, description="Se a cliente disse 'hoje' ou 'amanhã'")
    dia_semana: DiaSemana | None = Field(None, description="Dia da semana citado, ex.: 'sexta'")
    dia_do_mes: int | None = Field(None, description="Número do dia citado, ex.: 'dia 18' -> 18")
    horario: str | None = Field(None, description="Horário HH:MM, se informado")
    nome_cliente: str | None = None


class PedidoAgendamento(BaseModel):
    """Contrato final do sistema, com a data já resolvida."""
    servico: Servico
    data: date | None = None
    horario: str | None = None
    nome_cliente: str | None = None


def resolver_data(ext: ExtracaoLLM, hoje: date) -> date | None:
    """Código determinístico. Em conflito, vence o sinal mais específico."""
    if ext.dia_do_mes:
        ano, mes = hoje.year, hoje.month
        if ext.dia_do_mes < hoje.day:  # dia que já passou -> mês que vem
            ano, mes = (ano + 1, 1) if mes == 12 else (ano, mes + 1)
        try:
            return date(ano, mes, ext.dia_do_mes)
        except ValueError:  # ex.: dia 31 em fevereiro
            return None
    if ext.dia_semana:
        alvo = DIAS.index(ext.dia_semana)
        return hoje + timedelta(days=(alvo - hoje.weekday()) % 7 or 7)
    if ext.relativo == "hoje":
        return hoje
    if ext.relativo == "amanha":
        return hoje + timedelta(days=1)
    return None


def extrair_pedido(mensagem: str, hoje: date | None = None) -> PedidoAgendamento:
    hoje = hoje or date.today()
    system = """Você extrai pedidos de agendamento de mensagens de clientes de um estúdio de beleza.
    Extraia apenas o que está escrito na mensagem. Não calcule datas. Não invente: o que não foi dito fica null.

    Campos do JSON:
    - servico: um de unha, cilios, sobrancelha, estetica, outro.
    - relativo: "hoje" ou "amanha" se a mensagem usar essas palavras; senão null.
    - dia_semana: dia da semana citado (segunda, terça, quarta, quinta, sexta, sábado, domingo); senão null.
    - dia_do_mes: o número quando a mensagem disser "dia N"; senão null.
    - horario: formato HH:MM 24h. Ex.: "18h" -> "18:00", "8 da noite" -> "20:00", "11h15" -> "11:15". Período vago sem hora ("de manhã", "à tarde") -> null.
    - nome_cliente: nome que a cliente disse; senão null.

    Exemplo:
    Mensagem: "Sou a Paula, queria esmaltação em gel na quinta às 16h"
    JSON: {"servico": "unha", "relativo": null, "dia_semana": "quinta", "dia_do_mes": null, "horario": "16:00", "nome_cliente": "Paula"}

    Responda apenas com o JSON."""
    resp = ollama.chat(
        model=MODEL,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": mensagem},
        ],
        format=ExtracaoLLM.model_json_schema(),
        options={"temperature": 0},
    )
    print(f"[tokens] in={resp.prompt_eval_count} out={resp.eval_count}", file=sys.stderr)
    ext = ExtracaoLLM.model_validate_json(resp.message.content)
    print(f"[llm] {ext.model_dump_json()}", file=sys.stderr)
    
    return PedidoAgendamento(
        servico=ext.servico,
        data=resolver_data(ext, hoje),
        horario=ext.horario,
        nome_cliente=ext.nome_cliente,
    )


if __name__ == "__main__":
    print(extrair_pedido(" ".join(sys.argv[1:])).model_dump_json(indent=2))