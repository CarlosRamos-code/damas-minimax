"""O motor de damas como ferramentas MCP: as mesmas operações e os mesmos formatos da API.

    python -m mcp_server          # servidor por stdio, iniciado pelo cliente MCP
"""

from __future__ import annotations

from typing import Annotated, Any

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import ValidationError, WithJsonSchema

from api import servico
from api.config import config
from api.schemas import EXEMPLO, Analise, ExplicacaoSaida, LancesLegais, PedidoAnalise, PedidoPosicao
from damas.board import posicao_inicial, salvar
from damas.limites import PROFUNDIDADE_MINIMA, PROFUNDIDADE_PADRAO

NOTACAO = (
    "Notação: as casas são algébricas, de a1 (canto inferior esquerdo das brancas) a h8; só as casas escuras "
    "são usadas. Lance simples: origem-destino (c3-d4). Captura: todas as casas de pouso separadas por dois "
    "pontos (c3:e5:c7)."
)
VALORES = (
    "O valor é sempre do ponto de vista de quem joga: positivo é bom para o lado a jogar. Vitória e derrota "
    "forçadas aparecem em valor_texto como 'vitória em N jogadas' ou 'derrota em N jogadas'."
)
LIMITES = (
    f"Limites: profundidade de {PROFUNDIDADE_MINIMA} a {config.profundidade_maxima} e {config.tempo_maximo:g} "
    "segundos de busca. Se o tempo acabar antes, a resposta vale para a última profundidade concluída e traz "
    "tempo_esgotado verdadeiro."
)

INSTRUCOES = (
    "Motor de damas brasileiras (regras da FMJD: tabuleiro 8x8, peça captura para trás, dama de longo alcance, "
    "captura obrigatória e lei da maioria). Use as ferramentas como fonte da verdade: não afirme que um lance "
    "é legal, nem um valor ou uma variante, sem que uma ferramenta o tenha devolvido. "
    + NOTACAO + " " + VALORES + " " + LIMITES
)

# Tipo e limites aparecem no esquema que o modelo lê, mas quem confere os valores são os modelos da API.
# Se o SDK conferisse antes, um texto no lugar do número voltaria com o erro em inglês.
Posicao = Annotated[Any, WithJsonSchema({
    "type": "string",
    "description": PedidoPosicao.model_fields["posicao"].description
                   + f" Exemplo: {EXEMPLO} (brancas jogam; a3, e3, b4 e d4 brancas; g5, e7 e g7 pretas). "
                   f"Posição inicial: {salvar(posicao_inicial())}.",
})]
Profundidade = Annotated[Any, WithJsonSchema({
    "type": "integer", "minimum": PROFUNDIDADE_MINIMA, "maximum": config.profundidade_maxima,
    "default": PROFUNDIDADE_PADRAO,
    "description": f"Quantas jogadas à frente a busca enxerga, de {PROFUNDIDADE_MINIMA} a "
                   f"{config.profundidade_maxima}. Mais profundo é mais forte e mais lento.",
})]
Avaliacao = Annotated[Any, WithJsonSchema({
    "type": "string", "enum": ["material", "posicional", "mobilidade"], "default": "posicional",
    "description": "Evaluation function usada nas folhas da busca. 'posicional' (padrão) soma material, avanço, "
                   "centro, última linha e mobilidade; 'material' conta só as peças; 'mobilidade' é a "
                   "posicional com peso maior para a liberdade de movimento.",
})]

SO_LEITURA = ToolAnnotations(read_only_hint=True, destructive_hint=False, idempotent_hint=True,
                             open_world_hint=False)

servidor = MCPServer(name="damas", title="Motor de damas brasileiras", instructions=INSTRUCOES,
                     version="1.0.0")


def _pedido(modelo, **campos):
    """Monta o pedido com as mesmas validações da API; um valor inválido vira um erro que o modelo consegue ler."""
    try:
        return modelo(**campos)
    except ValidationError as erro:
        detalhes = "; ".join(f"{d.campo}: {d.mensagem}" for d in servico.traduzir_erros(erro.errors()))
        raise ToolError(f"Pedido inválido. {detalhes}") from None


@servidor.tool(
    title="Lances legais",
    annotations=SO_LEITURA,
    description=(
        "Lista todos os lances legais do lado a jogar e as regras que restringiram a escolha: "
        "'captura_obrigatoria' (havendo captura, lances simples são ilegais), 'lei_da_maioria' (é obrigatório "
        "capturar o maior número de peças) e 'unico_lance'. Lista vazia significa que o lado a jogar perdeu. "
        "Use para saber se um lance é permitido e por quê. " + NOTACAO
    ),
)
def legal_moves(posicao: Posicao) -> LancesLegais:
    return servico.lances_legais(_pedido(PedidoPosicao, posicao=posicao))


@servidor.tool(
    title="Analisar posição",
    annotations=SO_LEITURA,
    description=(
        "Busca o melhor lance com minimax e alpha-beta. Devolve o melhor lance, o valor, a principal variation "
        "(a sequência esperada dos dois lados), o valor de cada lance da raiz e as métricas da busca. "
        "melhor_lance nulo significa que o lado a jogar não tem lances e perdeu. "
        + VALORES + " " + LIMITES + " " + NOTACAO
    ),
)
def analyze_position(posicao: Posicao, profundidade: Profundidade = PROFUNDIDADE_PADRAO,
                     avaliacao: Avaliacao = "posicional") -> Analise:
    return servico.analisar(_pedido(PedidoAnalise, posicao=posicao, profundidade=profundidade,
                                    avaliacao=avaliacao))


@servidor.tool(
    title="Explicar o melhor lance",
    annotations=SO_LEITURA,
    description=(
        "Explica por que o melhor lance é o melhor: uma frase em português, a regra que forçou o lance (se "
        "houver), o segundo melhor lance e a margem entre eles, a diferença em cada componente da avaliação e "
        "os eventos da variante (capturas, promoções). Prefira esta ferramenta para responder 'por que'. "
        + VALORES + " " + LIMITES + " " + NOTACAO
    ),
)
def explain_move(posicao: Posicao, profundidade: Profundidade = PROFUNDIDADE_PADRAO,
                 avaliacao: Avaliacao = "posicional") -> ExplicacaoSaida:
    return servico.explicar_lance(_pedido(PedidoAnalise, posicao=posicao, profundidade=profundidade,
                                          avaliacao=avaliacao))
