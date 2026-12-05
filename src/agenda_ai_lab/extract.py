import sys
from datetime import date
from typing import Literal

import ollama
from pydantic import BaseModel, Field

MODEL = "qwen2.5:7b"
DIAS = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]


class PedidoAgendamento(BaseModel):
    servico: Literal["unha", "cilios", "sobrancelha", "estetica", "outro"]
    data: date | None = Field(None, description="Data no formato YYYY-MM-DD, se informada")
    horario: str | None = Field(None, description="Horário HH:MM, se informado")
    nome_cliente: str | None = None


def extrair_pedido(mensagem: str, hoje: date | None = None) -> PedidoAgendamento:
    hoje = hoje or date.today()
    system = (
        "Você extrai pedidos de agendamento de mensagens de clientes de um estúdio de beleza. "
        f"Hoje é {hoje.isoformat()} ({DIAS[hoje.weekday()]}). "
        "Resolva datas relativas ('sexta', 'amanhã') para datas absolutas. "
        "Se algo não foi informado, deixe nulo. Não invente."
    )
    resp = ollama.chat(
        model=MODEL,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": mensagem},
        ],
        format=PedidoAgendamento.model_json_schema(),  # força a saída no schema
        options={"temperature": 0},
    )
    print(f"[tokens] in={resp.prompt_eval_count} out={resp.eval_count}", file=sys.stderr)
    return PedidoAgendamento.model_validate_json(resp.message.content)


if __name__ == "__main__":
    print(extrair_pedido(" ".join(sys.argv[1:])).model_dump_json(indent=2))