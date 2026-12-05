import json
from datetime import date
from pathlib import Path

from agenda_ai_lab.extract import extrair_pedido

CASOS = json.loads((Path(__file__).parent / "casos_extracao.json").read_text(encoding="utf-8"))
CAMPOS = ["servico", "data", "horario", "nome_cliente"]


def main() -> None:
    campos_certos, casos_certos = 0, 0
    for caso in CASOS:
        obtido = extrair_pedido(caso["mensagem"], hoje=date.fromisoformat(caso["hoje"])).model_dump(mode="json")
        erros = {c: (caso["esperado"][c], obtido[c]) for c in CAMPOS if caso["esperado"][c] != obtido[c]}
        campos_certos += len(CAMPOS) - len(erros)
        if erros:
            print(f"❌ {caso['id']}: {caso['mensagem']}")
            for campo, (esperado, veio) in erros.items():
                print(f"     {campo}: esperado={esperado} obtido={veio}")
        else:
            casos_certos += 1
            print(f"✅ {caso['id']}")

    print(f"\nCasos 100% corretos: {casos_certos}/{len(CASOS)}")
    print(f"Acurácia por campo:  {campos_certos / (len(CASOS) * len(CAMPOS)):.0%}")


if __name__ == "__main__":
    main()