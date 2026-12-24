# Motor e Analisador de Damas Brasileiras

[![tests](https://github.com/CarlosRamos-code/damas-minimax/actions/workflows/tests.yml/badge.svg)](https://github.com/CarlosRamos-code/damas-minimax/actions/workflows/tests.yml)

![O visualizador durante uma partida: setas com o valor de cada lance e a explicação do lance escolhido](docs/demo.gif)

Um agente que joga damas brasileiras com **busca adversarial** e explica por que escolheu cada lance. O projeto tem quatro partes:

- **Motor:** regras completas, minimax, alpha-beta e iterative deepening, só com a biblioteca padrão do Python.
- **Visualizador:** permite jogar contra o agente com o mouse e mostra os lances que o agente considera, o valor de cada um e a explicação da escolha.
- **API e MCP server:** o motor como serviço HTTP, com FastAPI e Docker, e como ferramentas para LLMs pelo protocolo MCP.
- **Experimentos:** um torneio de 3 528 partidas entre 9 configurações do agente e uma comparação de 5 algoritmos de busca em 900 posições.

## Resultados

**Buscar mais fundo pesa mais que avaliar melhor.** Quem busca 2 níveis a mais vence 87% das partidas (profundidade 4 contra 2) e 72% (6 contra 4). Na profundidade 6, as avaliações que olham além do material fazem cerca de 70% dos pontos contra a que só conta peças.

![Matriz de confronto: porcentagem de vitórias de cada configuração contra as outras](docs/img/matriz_confronto.png)

*Cada configuração é uma profundidade (d2, d4, d6) com uma avaliação. A avaliação `material` só conta peças; `posicional` soma avanço, centro e última linha; `mobilidade` soma também o número de lances disponíveis.*

**O alpha-beta chega ao mesmo valor do minimax com muito menos trabalho.** Na profundidade 6, o minimax expande de 4,6 a 8,8 vezes mais nós, dependendo da fase da partida.

![Nós expandidos por profundidade, minimax e alpha-beta, em escala logarítmica](docs/img/nos_por_profundidade.png)

**Nem toda otimização clássica compensa nas damas brasileiras.** Ordenar os lances por tipo quase não ajuda (de 0% a 4%), porque a captura obrigatória já separa capturas de lances simples. A transposition table ajuda na abertura e no meio-jogo, mas pouco no final com damas.

![Redução de nós com move ordering, transposition table e iterative deepening](docs/img/ganho_ordenacao_tabela.png)

A análise completa, com a margem de erro das comparações e os limites do estudo, está em [analysis/analise_resultados.ipynb](analysis/analise_resultados.ipynb). O diário do projeto, com as decisões e o que precisou ser refeito, está em [plano.md](plano.md).

## Instalação

Requer **Python 3.12 ou mais novo**.

```bash
git clone https://github.com/CarlosRamos-code/damas-minimax.git
cd damas-minimax
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Para conferir se está tudo certo, jogue uma partida:

```bash
python -m viewer jogar
```

A cada novo terminal, ative o ambiente de novo com `source .venv/bin/activate`. Sem isso, aparecem erros como `Comando 'python' não encontrado` ou `No module named 'pygame'`.

## Como usar

Todos os comandos rodam na pasta do projeto, com o ambiente virtual ativado.

As posições são escritas no formato FEN do PDN, com as casas em notação algébrica: o lado a jogar (`W` ou `B`), as casas das brancas e as casas das pretas, com `K` antes das damas. A posição inicial, por exemplo, é `W:Wa1,c1,e1,g1,b2,d2,f2,h2,a3,c3,e3,g3:Bb6,d6,f6,h6,a7,c7,e7,g7,b8,d8,f8,h8`.

Os lances são escritos com o caminho completo: `c3-d4` para um lance simples, `c3:e5:c7` para uma captura (também se aceita `x` no lugar de `:`).

A profundidade vai de 1 a 10 em todos os comandos de jogo e análise. Se o valor for inválido, o programa mostra o erro e pergunta de novo.

### Jogar contra o agente

```bash
python -m viewer jogar
python -m viewer jogar --cor pretas --profundidade 4
```

![O modo jogar: tabuleiro com a peça selecionada, as casas de destino marcadas e o painel com a explicação do lance do agente](docs/img/jogar.png)

- **Para mover,** arraste a peça, ou clique nela e depois no destino. As casas possíveis ficam marcadas em verde.
- **Captura obrigatória:** as peças que podem capturar ganham um contorno verde.
- **Captura múltipla:** vá casa a casa ou direto à casa final. As peças já capturadas ficam marcadas em vermelho e saem no fim do lance.
- **Agente pensando:** antes de cada lance, as setas mostram as opções que ele considera, uma profundidade por vez, e a seção "Ação do agente" do painel traz as métricas, o motivo da escolha e a tabela de componentes. Os botões **Setas do agente** e **Análise do agente** desligam cada parte; com as duas desligadas, ele responde sem essas pausas.
- **Níveis:** Fácil, Médio, Difícil e Expert buscam 2, 4, 6 e 8 jogadas à frente, com até 5 segundos por lance. Passe o mouse sobre um nível para ver a diferença.
- **Outra profundidade:** clique no campo ao lado de "Nível do agente", digite um número de 1 a 10 e tecle Enter.

Atalhos: `S` setas, `A` análise, `N` nova partida, `U` desfazer, botão direito cancela a seleção e `Esc` sai. Opções: `--cor`, `--profundidade`, `--avaliacao`, `--posicao` e `--semente`.

### Jogar no terminal

```bash
python scripts/play.py --profundidade 6 --avaliacao posicional
python scripts/play.py --cor pretas --profundidade 4
```

A cada vez, o programa mostra os lances legais, e basta digitar um deles. Para sair, use `Ctrl+C`.

Opções: `--profundidade` (de 1 a 10, padrão 6), `--avaliacao` (`material`, `posicional` ou `mobilidade`; padrão `posicional`), `--cor` (`brancas` ou `pretas`), `--posicao` (posição inicial em FEN) e `--semente` (desempate entre lances de mesmo valor).

### Analisar uma posição

```bash
python scripts/analyze.py --posicao "W:Wa3,e3,b4,d4:Bg5,e7,g7" --profundidade 8
python scripts/analyze.py --posicao "W:Wa3,e3,b4,d4:Bg5,e7,g7" --profundidade 8 --trace traces/minha_posicao.json --explicar
```

Imprime o melhor lance, o valor, a principal variation, os nodes expanded e o tempo. Com `--trace`, salva em JSON os eventos da busca. Com `--explicar`, imprime também a explicação do lance. A busca usa iterative deepening com transposition table, na profundidade pedida.

### Visualizador

Tabuleiro à esquerda, painel à direita. As setas mostram os lances candidatos:
- o melhor em verde e mais grosso;
- os demais em cinza;
- os podados em cinza tracejado.

Cada seta tem uma etiqueta com o valor (`+1.40`), o limite (`≤ +0.30`) ou `cut`. As peças que seriam capturadas aparecem destacadas em vermelho. O painel mostra o melhor lance, o valor, as métricas (depth, nodes expanded, % de cutoffs, tempo), o "Por que este lance", a tabela de componentes e a principal variation.

```bash
python -m viewer partida --profundidade 6 --avaliacao posicional
python -m viewer analise --posicao "W:Wg3,h4,g5,f6:Be3,e7,d8,f8" --profundidade 8
python -m viewer replay traces/exemplo.json
```

- **partida:** agente × agente ao vivo. A cada profundidade concluída, as setas e o painel são atualizados. Depois a peça anda, salto por salto nas capturas, e a explicação do lance fica no painel. Opções: `--semente`, `--max-lances`, `--posicao`.
- **analise:** a tela parada numa posição, com o valor exato de todos os lances da raiz.
- **replay:** reproduz um trace JSON salvo, sem rodar a busca. O `traces/exemplo.json` traz os 12 primeiros lances de uma partida (profundidade 4, avaliação posicional, semente 42).
- Em qualquer modo, `--gravar arquivo.json` salva os eventos exibidos como trace.

#### Controles

| Tecla | Ação |
|---|---|
| Espaço | pausar/continuar |
| → / ← | avançar/voltar um evento |
| + / − | velocidade |
| P | principal variation em setas numeradas |
| S | salvar o frame em `docs/frames/` |
| Esc | sair |

### Usar o motor como API

Com o [Docker](https://docs.docker.com/get-docker/):

```bash
docker compose up
```

Sem o Docker, com o ambiente virtual ativado:

```bash
uvicorn api.main:app
```

A documentação interativa fica em <http://localhost:8000/docs>, onde dá para testar cada endpoint pelo navegador.

| Endpoint | Recebe | Devolve |
|---|---|---|
| `POST /legal-moves` | posição | lances legais e as regras que os restringem |
| `POST /analyze` | posição, profundidade, avaliação | melhor lance, valor, principal variation, valores da raiz e métricas |
| `POST /explain` | posição, profundidade, avaliação | por que o melhor lance é o melhor, com a tabela de componentes |
| `GET /health` | nada | se o serviço está no ar e os limites em vigor |

```bash
curl -X POST localhost:8000/analyze -H "Content-Type: application/json" \
  -d '{"posicao": "W:Wa3,e3,b4,d4:Bg5,e7,g7", "profundidade": 6}'
```

- **Limites por requisição:** profundidade 10 e 10 segundos de busca. Para mudá-los, copie `.env.example` para `.env` e ajuste.
- **Pedido inválido:** devolve o erro 422, com o campo e o motivo.
- **Tempo esgotado:** a resposta traz a última profundidade concluída e `"tempo_esgotado": true`.
- **Acesso:** a API não tem autenticação, e o `docker compose` a abre só para o próprio computador.

### Usar o motor por MCP

O [MCP](https://modelcontextprotocol.io) é um protocolo para dar ferramentas a um LLM. O MCP server expõe as mesmas operações da API, com os mesmos formatos, limites e mensagens de erro:

| Ferramenta | Equivale a |
|---|---|
| `legal_moves` | `POST /legal-moves` |
| `analyze_position` | `POST /analyze` |
| `explain_move` | `POST /explain` |

O servidor roda por stdio: quem o inicia é o cliente MCP, que conversa com ele pela entrada e saída padrão. Por isso ele não abre porta nem precisa de autenticação. O comando é `python -m mcp_server`, com o ambiente virtual ativado.

**Testar sem LLM, com o MCP Inspector.** A ferramenta oficial do protocolo lista as ferramentas e permite chamá-las pelo navegador. Precisa do [Node.js](https://nodejs.org):

```bash
npx @modelcontextprotocol/inspector .venv/bin/python -m mcp_server
```

O mesmo teste sem navegador:

```bash
npx @modelcontextprotocol/inspector --cli .venv/bin/python -m mcp_server --method tools/list
npx @modelcontextprotocol/inspector --cli .venv/bin/python -m mcp_server \
  --method tools/call --tool-name explain_move --tool-arg posicao=W:Wa3,e3,b4,d4:Bg5,e7,g7
```

**Usar no Claude Code.** O arquivo [.mcp.json](.mcp.json), na raiz do projeto, registra o servidor com o nome `damas`. Ao abrir o Claude Code na pasta do projeto, ele pede para aprovar o servidor; depois disso, as três ferramentas ficam disponíveis na conversa (o comando `/mcp` mostra o estado). O arquivo aponta para o Python do `.venv`, então a instalação acima precisa estar feita. No Windows, troque `.venv/bin/python` por `.venv/Scripts/python.exe`.

### Rodar o torneio

Uma versão curta, que termina em menos de um minuto e grava numa pasta separada:

```bash
python scripts/tournament.py --profundidades 2 4 --partidas 2 --saida results/teste
```

O torneio completo, com os mesmos resultados deste repositório:

```bash
python scripts/tournament.py --semente 42
```

São 3 528 partidas, que levaram 73 minutos com 12 processos em paralelo. O número de processos é ajustado com `--processos`. Se for interrompido, o torneio continua de onde parou ao rodar o mesmo comando.

### Refazer a comparação de algoritmos e a análise

Os dados prontos estão comprimidos em `results/*.csv.gz`, e o notebook os lê direto. Para refazer só os gráficos e as tabelas:

```bash
jupyter nbconvert --to notebook --execute --inplace analysis/analise_resultados.ipynb
```

O `compare_search.py` usa as partidas do torneio em CSV sem compressão. Se você não rodou o torneio completo, descomprima as que vêm no repositório:

```bash
python -m gzip -d results/partidas.csv.gz results/lances.csv.gz
python scripts/compare_search.py
```

Para o notebook usar dados novos, comprima os CSVs antes de executá-lo:

```bash
python -m gzip results/partidas.csv results/lances.csv results/buscas.csv
```

### Refazer o GIF

```bash
python scripts/make_gif.py --trace traces/exemplo.json --max-lances 6 --saida docs/demo.gif
```

Com `--trace`, o GIF é desenhado sem abrir janela. Com `--frames docs/frames`, ele é montado a partir dos quadros salvos no visualizador com a tecla S.

### Rodar os testes

```bash
pytest
```

São 327 testes, que levam cerca de 2 minutos e meio. Numa máquina sem tela, use `SDL_VIDEODRIVER=dummy pytest`. O GitHub Actions roda os mesmos testes a cada push ([tests.yml](.github/workflows/tests.yml)).

## Regras implementadas

Damas brasileiras (tabuleiro de 64 casas), segundo as **regras oficiais da FMJD/IDF de damas-64**, incluindo a seção 4.16 (diferenças da versão brasileira): https://fmjd64.org/rules-of-the-game/

O regulamento de competição usado no Brasil (CODEX, Art. 89) remete as regras do jogo à FMJD. O texto do CODEX está em https://damasciencias.com.br/codex/.

- As brancas jogam primeiro.
- A pedra anda uma casa para a frente e captura para a frente e para trás.
- A dama é voadora: anda e captura à distância.
- A captura é obrigatória.
- **Lei da maioria:** é obrigatório capturar o maior número de peças, e dama conta igual a pedra (FMJD 4.16.1).
- **Golpe turco:** as peças capturadas só saem do tabuleiro no fim da sequência, e uma mesma peça não pode ser saltada duas vezes (FMJD 4.8 e 4.11).
- A pedra que passa pela última linha no meio de uma captura e continua capturando segue como pedra (FMJD 4.16.2).
- Notação algébrica (FMJD 8.5): `c3-d4` para o lance simples e `c3:e5:c7` para a captura, sempre com o caminho completo.

### Fim de jogo e empate

- **Derrota:** perde o lado que, na sua vez, não tem peças ou não tem lances legais (FMJD 6.1).
- **Empate por lances só de damas:** 15 lances seguidos de cada lado (30 jogadas) só com damas, sem mover pedras e sem captura (FMJD 7.2.5).
- **Empate por tripla repetição:** a mesma posição, com o mesmo lado a jogar, aparece pela terceira vez (FMJD 7.2.3).
- As outras regras de empate da FMJD para finais específicos (7.2.4 e 7.2.6 a 7.2.8) não estão implementadas.

## Algoritmos

| Algoritmo | Papel no projeto | Código |
|---|---|---|
| DFS (depth-first search) | encontra todas as sequências de captura, para aplicar a lei da maioria | `damas/rules.py` |
| Depth-limited minimax | busca de referência, sem poda | `damas/search.py` |
| Alpha-beta pruning | chega ao mesmo valor do minimax e ignora ramos que não mudam a decisão | `damas/search.py` |
| Iterative deepening | busca nas profundidades 1, 2, 3… e começa cada uma pelo melhor lance da anterior | `damas/search.py` |
| Transposition table com Zobrist hashing | reconhece posições já avaliadas, alcançadas por outra ordem de lances | `damas/zobrist.py` e `damas/search.py` |

Os testes garantem que todas as variantes chegam ao mesmo valor do minimax na mesma profundidade.

## Como a explicação é gerada

A explicação é montada por regras, sem LLM: é determinística e testável (`damas/explain.py`).

1. **Regras do jogo, quando se aplicam:** lei da maioria, depois captura obrigatória, depois único lance legal.
2. **Componentes da evaluation function** (material, avanço, centro, última linha, mobilidade): são calculados na folha da principal variation do melhor lance e do segundo melhor. A frase principal vem do componente com a maior diferença ponderada (ex.: "Ganha material…", "Ocupa o centro…").
3. **Eventos da principal variation:** capturas, trocas, promoções, vitória ou derrota forçada.
4. **Margem para o segundo melhor:** "vale 1.10 a mais que c3-d4". Se o segundo lance só tem um limite (por causa da poda), a frase diz "pelo menos".

## Limitações e próximos passos

- **Os pesos das avaliações foram escolhidos à mão** e não foram otimizados.
- **A força do agente é relativa.** O torneio compara só as 9 configurações entre si, sem adversário externo.
- **Nem todas as regras de empate da FMJD estão implementadas** (ver "Fim de jogo e empate").
- **Quiescence search (considerada, mas não aplicada a princípio).** A busca para no depth limit mesmo quando há uma captura obrigatória pendente. Assim, uma folha pode ser avaliada no meio de uma troca, antes de a peça ser recapturada (efeito de horizonte). A quiescence search prolongaria a busca enquanto houver captura obrigatória. Ela ficou de fora para manter o escopo do plano e para que a comparação entre minimax e alpha-beta não se misture com outra mudança na busca.
- **Em andamento (fase 2):** um agente treinador que responde perguntas em linguagem natural, com os lances validados pelo motor. A API é a primeira parte.
