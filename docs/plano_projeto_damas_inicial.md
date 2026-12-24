# Motor e Analisador de Damas Brasileiras com Adversarial Search e Agente de IA

> Projeto próprio de portfólio

## Proposta

Implementação de um agente de damas (regras brasileiras, com captura máxima obrigatória e dama voadora) usando **depth-limited minimax**, **alpha-beta pruning** e **iterative deepening**. As sequências de captura serão geradas por **DFS (depth-first search)**. Serão comparadas diferentes evaluation functions por meio de torneios entre agentes, com análise de taxa de vitória, nodes expanded, eficiência do pruning e branching factor. O sistema também recebe uma posição e retorna o melhor lance com a principal variation calculada. Um **visualizador** mostra o tabuleiro com setas para os lances candidatos e, ao lado, o valor do lance escolhido e uma explicação de por que ele foi escolhido.

Na segunda fase, o motor vira serviço (API e MCP server) e base de um **agente treinador com tool calling** (LangGraph + OpenAI), que responde perguntas em linguagem natural sem nunca inventar lances: tudo é validado pelo motor. O motor também serve de ground truth para **avaliar o agente** (métricas determinísticas, LLM-as-a-judge e observabilidade com Langfuse) e para um **benchmark** de quão bem LLMs jogam damas com e sem ferramentas.

## Princípios do projeto

- **Reprodutível:** qualquer pessoa clona o repositório, segue o README e obtém os mesmos resultados.
- **Motor sem dependências externas:** o pacote `damas/` usa só a biblioteca padrão do Python. As bibliotecas ficam na análise e no visualizador.
- **Motor separado da visualização:** a busca emite eventos por um callback opcional; o visualizador só consome esses eventos (ao vivo ou de um trace JSON salvo).
- **Testado antes de avançar:** cada etapa só começa quando a anterior tem testes passando.
- **Experimentos determinísticos:** profundidade fixa e semente fixa; nunca limite de tempo nos experimentos.
- **Fase 2 (LLM) é uma camada por cima do motor:** o LLM conversa e explica, mas **nunca decide o lance nem inventa análise**. Toda afirmação sobre lances é validada pelo motor.
- **Sem chave, o projeto ainda roda:** testes e CI usam um LLM simulado (mock); a chave da OpenAI só é necessária para usar o agente e rodar o benchmark de verdade.

## Fases

| Fase | Etapas | Objetivo |
|---|---|---|
| 1 — Motor | 0–15 | Busca adversarial, análise exploratória e visualizador |
| 2 — Camada de IA | 16–23 | API, MCP server, agente com tool calling, avaliação, observabilidade, benchmark de LLMs e partidas LLM × motor |

---

## Estrutura do repositório

```
damas-minimax/
├── README.md
├── requirements.txt
├── .gitignore
├── .github/workflows/tests.yml    # CI roda os testes a cada push
├── damas/                         # pacote principal (só biblioteca padrão)
│   ├── __init__.py
│   ├── board.py                   # representação do tabuleiro e notação
│   ├── rules.py                   # geração de lances e regras
│   ├── game.py                    # estado da partida, fim de jogo, empate
│   ├── evaluation.py              # evaluation functions (com decomposição por componente)
│   ├── search.py                  # minimax, alpha-beta, iterative deepening, eventos
│   ├── zobrist.py                 # Zobrist hashing para transposition table
│   ├── explain.py                 # explicação do lance escolhido (por regras)
│   ├── trace.py                   # gravar e carregar traces JSON dos eventos
│   └── agents.py                  # agentes: humano, aleatório, minimax
├── viewer/                        # visualizador em pygame
│   ├── __main__.py                # ponto de entrada: python -m viewer
│   ├── render_board.py            # tabuleiro, peças e setas
│   ├── render_panel.py            # painel lateral: valor, explicação, métricas
│   └── controls.py                # teclado: pausar, avançar, velocidade
├── scripts/
│   ├── play.py                    # jogar no terminal
│   ├── analyze.py                 # recebe uma posição, devolve o melhor lance
│   ├── tournament.py              # roda torneios e salva CSV
│   └── make_gif.py                # monta um GIF a partir dos frames salvos
├── analysis/
│   └── analise_resultados.ipynb   # gráficos e conclusões
├── traces/
│   └── exemplo.json               # trace de exemplo versionado (roda igual em qualquer máquina)
├── docs/
│   └── demo.gif                   # GIF do visualizador para o README
├── results/                       # CSVs gerados pelo torneio
│
│   # ---------- Fase 2 ----------
├── Dockerfile
├── docker-compose.yml             # API + (opcional) Langfuse local
├── .env.example                   # variáveis necessárias, sem valores reais
├── api/                           # FastAPI servindo o motor
│   ├── main.py
│   └── schemas.py                 # modelos Pydantic de entrada e saída
├── mcp_server/
│   └── server.py                  # motor exposto como MCP server
├── coach/                         # agente treinador (LangGraph + OpenAI)
│   ├── graph.py                   # grafo do agente
│   ├── tools.py                   # ferramentas que chamam o motor
│   ├── guardrails.py              # validação de lances citados
│   ├── prompts.py
│   └── cli.py                     # conversar com o agente no terminal
├── evals/
│   ├── dataset/                   # posições + perguntas + ground truth do motor
│   ├── metrics.py                 # métricas determinísticas
│   ├── judge.py                   # LLM-as-a-judge de fidelidade
│   └── run_evals.py
├── benchmark/
│   ├── positions.jsonl            # posições do benchmark
│   ├── run_benchmark.py
│   ├── cache/                     # respostas brutas do LLM gravadas (reprodutível)
│   ├── analise_benchmark.ipynb
│   └── games/                     # partidas LLM × motor
│       ├── config.yaml            # modelos, variantes de prompt, depths, teto de custo
│       ├── llm_player.py          # jogador LLM com validação e nova tentativa
│       ├── run_games.py
│       ├── cache/                 # partidas completas gravadas (JSONL)
│       └── analise_partidas.ipynb
├── rag/                           # (opcional) RAG sobre as regras oficiais
│   ├── build_index.py
│   └── retriever.py
├── data/regras/                   # texto das regras oficiais (se a licença permitir)
└── tests/
    ├── test_board.py
    ├── test_rules.py
    ├── test_search.py
    ├── test_explain.py
    ├── test_trace.py
    ├── test_api.py
    ├── test_guardrails.py
    ├── test_coach_mock.py         # agente com LLM simulado
    └── positions.py               # posições de teste conhecidas
```

---

## Etapas

### Etapa 0 — Ambiente e esqueleto

- [ ] Criar o repositório no GitHub e clonar localmente
- [ ] Criar o `.gitignore` (`.venv/`, `__pycache__/`, `.ipynb_checkpoints/`, `.pytest_cache/`, `docs/frames/`)
- [ ] Criar a estrutura de pastas acima, com `__init__.py` em `damas/`
- [ ] Definir a versão de Python (ex.: 3.11+) e anotar no README
- [ ] Criar o ambiente virtual: `python -m venv .venv`
- [ ] Instalar as dependências: `pytest`, `pandas`, `matplotlib`, `jupyter`, `pygame`, `pillow`
- [ ] Gerar o `requirements.txt` com versões fixadas (`pip freeze`, depois manter só as dependências diretas)
- [ ] Primeiro commit com um teste trivial passando

**Pronto quando:** `pip install -r requirements.txt` e `pytest` funcionam em um ambiente novo.

---

### Etapa 1 — Tabuleiro (`damas/board.py`)

- [ ] Representar só as 32 casas escuras (lista ou dicionário indexado de 1 a 32)
- [ ] Definir os tipos de peça: pedra branca, pedra preta, dama branca, dama preta, vazio
- [ ] Mapear vizinhos diagonais de cada casa (pré-calcular uma vez)
- [ ] Converter casa (1–32) ↔ linha/coluna (o visualizador vai precisar para desenhar as setas)
- [ ] Criar uma notação de texto para salvar e carregar posições (lado a jogar + casas de cada tipo de peça, no estilo FEN de damas)
- [ ] Imprimir o tabuleiro de forma legível no terminal

**Testes (`tests/test_board.py`):**
- [ ] Posição inicial com 12 peças de cada lado nas casas corretas
- [ ] Ida e volta da notação (`carregar(salvar(pos)) == pos`)
- [ ] Ida e volta casa ↔ linha/coluna para as 32 casas

---

### Etapa 2 — Lances simples (`damas/rules.py`)

- [ ] Pedra anda uma casa na diagonal, só para a frente
- [ ] Dama voadora anda qualquer distância na diagonal, enquanto as casas estiverem livres
- [ ] Promoção ao chegar na última linha
- [ ] Representar o lance como a lista de casas percorridas (origem, casas de pouso, destino) + peças capturadas, para o visualizador desenhar a seta completa

**Testes (`tests/test_rules.py`):**
- [ ] Número de lances na posição inicial
- [ ] Posições pequenas com número de lances conhecido (pedra isolada, dama isolada, peças bloqueadas)

---

### Etapa 3 — Capturas com DFS (`damas/rules.py`)

> Parte central do projeto: a geração de capturas é um problema de DFS (depth-first search).

- [ ] Gerar as sequências de captura por DFS a partir de cada peça
- [ ] Pedra captura para frente **e para trás**
- [ ] Dama captura à distância e pode parar em qualquer casa livre depois da peça capturada
- [ ] Uma mesma peça não pode ser saltada duas vezes na mesma sequência
- [ ] Peças capturadas só saem do tabuleiro no fim da sequência
- [ ] Captura obrigatória: se houver captura, lances simples são ilegais
- [ ] Lei da maioria: só são legais as sequências que capturam o maior número de peças
- [ ] Pedra que passa pela última linha no meio de uma captura e continua capturando **não** é promovida
- [ ] Expor o motivo da legalidade (ex.: `captura_obrigatoria`, `lei_da_maioria`, `unico_lance`), usado depois pela explicação
- [ ] Conferir essas regras na fonte oficial da Confederação Brasileira de Damas e citar a fonte no README

**Testes:** um caso por regra acima, no mínimo:
- [ ] Captura simples obrigatória
- [ ] Captura múltipla em zigue-zague
- [ ] Captura para trás com pedra
- [ ] Captura à distância com dama, com várias casas de parada possíveis
- [ ] Lei da maioria escolhendo a sequência mais longa
- [ ] Peça não saltada duas vezes
- [ ] Pedra passando pela última linha sem ser promovida

---

### Etapa 4 — Partida (`damas/game.py` e `damas/agents.py`)

- [ ] Aplicar um lance e devolver o novo estado
- [ ] Desfazer lance (acelera muito a busca)
- [ ] Detectar fim de jogo: lado sem peças ou sem lances legais
- [ ] Implementar uma regra de empate (ex.: N lances seguidos só de damas, sem captura) e documentá-la no README
- [ ] Agente aleatório e agente humano (`agents.py`)

**Teste de robustez:**
- [ ] Rodar centenas de partidas aleatório × aleatório até o fim, sem erros e sempre com resultado válido

---

### Etapa 5 — Evaluation functions (`damas/evaluation.py`)

Cada evaluation function devolve a **decomposição por componente**, e o valor final é a soma ponderada. A busca usa o total; a explicação usa os componentes.

```python
componentes(estado, jogador) -> dict[str, float]   # ex.: {"material": 0.0, "centro": 0.6, "avanço": 0.5, "mobilidade": 0.3}
avaliar(estado, jogador) -> float                  # soma ponderada dos componentes
```

- [ ] `material`: pedra = 1, dama = peso maior (ex.: 3)
- [ ] `posicional`: material + avanço das pedras + controle do centro + proteção da última linha
- [ ] `mobilidade`: posicional + diferença no número de lances disponíveis
- [ ] Pesos de cada função em um dicionário único (fácil de documentar e comparar)
- [ ] Valores especiais para vitória e derrota (muito maiores que qualquer avaliação)

**Testes:**
- [ ] Posição simétrica avalia como 0
- [ ] Lado com peça a mais avalia como positivo
- [ ] `avaliar()` é igual à soma ponderada de `componentes()`

---

### Etapa 6 — Depth-limited minimax (`damas/search.py`)

- [ ] Minimax sem pruning, com parâmetro `profundidade` e evaluation function nas folhas
- [ ] Tratar fim de jogo antes do depth limit
- [ ] Contar nodes expanded (usado nas métricas)
- [ ] Guardar o **valor de cada lance da raiz**, não só o do melhor (vira as setas do visualizador)
- [ ] Agente minimax em `agents.py`

**Testes (`tests/test_search.py`):**
- [ ] Posições com melhor lance conhecido (captura que ganha material, vitória em 2 lances)

---

### Etapa 7 — Alpha-beta pruning e move ordering

- [ ] Implementar alpha-beta pruning
- [ ] Contar os cutoffs realizados
- [ ] Move ordering: capturas primeiro, depois promoções, depois o restante
- [ ] Para cada lance da raiz, guardar o valor **e o tipo de bound** (`exact`, `upper bound` ou `cut`). Com pruning, os lances não escolhidos têm só um limite, não um valor exato
- [ ] Opção `exato_na_raiz=True`: busca sem pruning só no primeiro nível, para mostrar o valor exato de todos os lances (modo análise, mais lento)

**Testes:**
- [ ] Para a mesma posição e profundidade, alpha-beta e minimax devolvem **o mesmo valor**
- [ ] Alpha-beta expande menos nodes que minimax
- [ ] Com `exato_na_raiz=True`, os valores da raiz batem com os do minimax sem pruning

---

### Etapa 8 — Iterative deepening, transposition table e eventos

- [ ] Iterative deepening com limite de tempo (para uso interativo)
- [ ] Usar o melhor lance da iteração anterior para ordenar a próxima
- [ ] Zobrist hashing (`damas/zobrist.py`) com semente fixa
- [ ] Transposition table guardando profundidade, valor e tipo de bound (exact, lower bound, upper bound)
- [ ] Devolver a principal variation (sequência de lances esperada) de cada lance da raiz
- [ ] Callback opcional `on_event` na busca. Sem callback, a busca roda na velocidade normal. Eventos:

| Evento | Quando | Dados |
|---|---|---|
| `search_start` | início da busca | posição, evaluation function, limites |
| `root_move` | lance da raiz avaliado | lance, valor, tipo de bound, principal variation |
| `cutoff` | poda na raiz | lance podado |
| `depth_done` | iteração de iterative deepening concluída | depth, melhor lance, valor, nodes, cutoffs, tempo |
| `best_move` | fim da busca | lance escolhido, valor, principal variation, métricas |

- [ ] `damas/trace.py`: gravar a lista de eventos em JSON e carregar de volta

**Testes:**
- [ ] Mesmo resultado com e sem transposition table
- [ ] Hash igual para a mesma posição alcançada por ordens de lances diferentes
- [ ] Mesmo resultado com e sem `on_event`
- [ ] Ida e volta do trace (`carregar(gravar(eventos)) == eventos`) em `tests/test_trace.py`

---

### Etapa 9 — Scripts de uso (`scripts/`)

- [ ] `play.py`: humano × agente no terminal, com profundidade e evaluation function escolhidas por argumentos (`argparse`)
- [ ] `analyze.py`: recebe uma posição em notação de texto e imprime melhor lance, valor, principal variation, nodes expanded e tempo
- [ ] `analyze.py --trace <arquivo>`: salva o trace JSON da busca
- [ ] `analyze.py --explicar`: imprime também a explicação (depois da Etapa 12)

Exemplos de uso a documentar no README:

```bash
python scripts/play.py --profundidade 6 --avaliacao posicional
python scripts/analyze.py --posicao "<notação>" --profundidade 8
python scripts/analyze.py --posicao "<notação>" --profundidade 8 --trace traces/minha_posicao.json --explicar
```

---

### Etapa 10 — Torneio (`scripts/tournament.py`)

- [ ] Todos contra todos: profundidades (ex.: 2, 4, 6) × evaluation functions
- [ ] Alternar quem começa em cada confronto
- [ ] Usar **profundidade fixa, nunca limite de tempo** (o tempo muda de máquina para máquina)
- [ ] Fixar a semente (`random.seed`) para desempates e aberturas
- [ ] Salvar em `results/partidas.csv`: configurações, vencedor, número de lances, motivo do fim
- [ ] Salvar em `results/lances.csv`: profundidade, nodes expanded, tempo, branching factor, alpha-beta cutoffs

```bash
python scripts/tournament.py --partidas 20 --semente 42
```

---

### Etapa 11 — Análise exploratória (`analysis/analise_resultados.ipynb`)

- [ ] Taxa de vitória por configuração (matriz de confronto)
- [ ] Nodes expanded × profundidade, minimax vs. alpha-beta (escala log)
- [ ] Branching factor ao longo da partida
- [ ] Ganho do move ordering e da transposition table
- [ ] Seção final de conclusões em texto
- [ ] Salvar os gráficos principais como imagem para usar no README

---

### Etapa 12 — Explicação do lance (`damas/explain.py`)

> A explicação é gerada **por regras, sem LLM**: é determinística e testável.

Entrada: os lances da raiz com valores, bounds e principal variations, mais os componentes da evaluation function.

- [ ] Calcular os componentes **na folha da principal variation** do melhor lance e do segundo melhor
- [ ] Montar a tabela de diferenças por componente (material, centro, avanço, mobilidade…)
- [ ] Identificar o componente com a maior diferença e gerar a frase principal a partir de modelos (ex.: "Ocupa o centro…", "Ganha material…", "Avança para promover…")
- [ ] Detectar eventos na principal variation: captura, troca, promoção, vitória forçada
- [ ] Casos especiais de regra têm prioridade, porque são a explicação mais honesta:
  - [ ] "Único lance legal"
  - [ ] "Captura obrigatória"
  - [ ] "Lei da maioria: sequência com mais capturas"
- [ ] Informar a margem para o segundo melhor (ex.: "vale 1.1 a mais que 26-23"). Se o segundo for só um bound, dizer "pelo menos 1.1 a mais"
- [ ] Saída estruturada (frase, tabela de componentes, principal variation, motivo de regra), usada tanto pelo `analyze.py` quanto pelo visualizador

**Testes (`tests/test_explain.py`):**
- [ ] Posição com um único lance legal → explicação cita "único lance legal"
- [ ] Posição com captura obrigatória → explicação cita "captura obrigatória"
- [ ] Posição com duas capturas de tamanhos diferentes → explicação cita "lei da maioria"
- [ ] Posição em que o melhor lance ganha uma peça → frase principal fala de material
- [ ] Mesma entrada gera sempre a mesma explicação

---

### Etapa 13 — Visualizador (`viewer/`, pygame)

Layout: **tabuleiro à esquerda, painel à direita.**

**Tabuleiro (`render_board.py`):**
- [ ] Desenhar casas, pedras e damas (dama com marca visível)
- [ ] Uma seta por lance candidato, saindo da peça e passando pelas casas de pouso (capturas múltiplas viram seta com várias quebras)
- [ ] Cores das setas: melhor lance em verde e mais grossa; outros em cinza; lances podados em cinza tracejado
- [ ] Etiqueta em cada seta: valor (`+1.4`), bound (`≤ +0.3`) ou `cut`
- [ ] Destacar as peças que seriam capturadas
- [ ] Tecla `P`: mostrar a principal variation como setas numeradas (1, 2, 3…)

**Painel (`render_panel.py`):**
- [ ] Melhor lance, lado a jogar e valor
- [ ] Métricas: depth, nodes expanded, % de cutoffs, tempo
- [ ] Seção "Por que este lance": frase da explicação
- [ ] Tabela de componentes: melhor lance × segundo melhor
- [ ] Principal variation em texto
- [ ] Motivo de regra em destaque, quando houver (captura obrigatória, lei da maioria, único lance)

**Modos (`__main__.py`):**
- [ ] **Partida:** agente × agente ao vivo. A cada `depth_done` as setas e o painel são atualizados (dá para ver o melhor lance mudar de seta conforme a depth aumenta). Depois a peça anda, salto por salto nas capturas, e a explicação daquele lance fica congelada no painel
- [ ] **Análise:** carrega uma posição e mostra a tela parada, com `exato_na_raiz=True`
- [ ] **Replay:** reproduz um trace JSON salvo, sem rodar a busca
- [ ] Deixar o desenho das setas preparado para uma segunda cor de "lance externo" (usado na Etapa 21 para mostrar o lance do LLM)

**Controles (`controls.py`):**
- [ ] `Espaço` pausar/continuar · `→`/`←` avançar/voltar um evento · `+`/`−` velocidade · `P` principal variation · `S` salvar frame em `docs/frames/` · `Esc` sair

**GIF para o README:**
- [ ] `scripts/make_gif.py`: monta `docs/demo.gif` a partir dos frames salvos (Pillow)
- [ ] Gravar e versionar `traces/exemplo.json` para que o replay funcione em qualquer máquina

```bash
python -m viewer partida --profundidade 6 --avaliacao posicional
python -m viewer analise --posicao "<notação>" --profundidade 8
python -m viewer replay traces/exemplo.json
python scripts/make_gif.py --frames docs/frames --saida docs/demo.gif
```

**Testes:**
- [ ] Conversão casa → coordenada de pixel (sem abrir janela)
- [ ] O visualizador abre e fecha em modo replay com `SDL_VIDEODRIVER=dummy` (funciona no CI, sem tela)

---

### Etapa 14 — README e CI

O `README.md` deve conter:

1. [ ] `docs/demo.gif` no topo
2. [ ] Descrição e objetivo do projeto
3. [ ] Regras implementadas, com a fonte oficial
4. [ ] Algoritmos usados (DFS, depth-limited minimax, alpha-beta pruning, iterative deepening, Zobrist hashing)
5. [ ] Como a explicação é gerada (componentes da evaluation function + regras)
6. [ ] Requisitos (versão do Python)
7. [ ] Instalação passo a passo:
   ```bash
   git clone <url-do-repositorio>
   cd damas-minimax
   python -m venv .venv
   source .venv/bin/activate        # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```
8. [ ] Como jogar, analisar uma posição, rodar o torneio e abrir o visualizador (comandos exatos)
9. [ ] Controles do visualizador
10. [ ] Como rodar os testes (`pytest`)
11. [ ] Resultados com os gráficos principais
12. [ ] Limitações e próximos passos
13. [ ] Link do vídeo de demonstração, se o curso pedir

CI:
- [ ] `.github/workflows/tests.yml` rodando `pip install -r requirements.txt` e `pytest` a cada push, com `SDL_VIDEODRIVER=dummy`
- [ ] Selo de status do CI no topo do README

---

### Etapa 15 — Teste de reconstrução

- [ ] Clonar o repositório em uma pasta nova (ou em um container limpo, ex.: `docker run -it python:3.11-slim bash`)
- [ ] Seguir **só** o README, sem nenhum conhecimento prévio
- [ ] Confirmar que testes, torneio, análise, scripts e replay do `traces/exemplo.json` rodam sem passos extras
- [ ] Abrir o visualizador numa máquina com tela (o container não tem display; lá vale só o teste com `SDL_VIDEODRIVER=dummy`)
- [ ] Se precisar de qualquer coisa que não está escrita, corrigir o README e repetir

---

# Fase 2 — Camada de IA

> Só comece a Fase 2 com a Fase 1 completa e testada. Um bug de regra no motor invalida o guardrail, a avaliação e o benchmark, porque todos usam o motor como ground truth.

**Provedor:** só OpenAI. O nome do modelo nunca fica fixo no código: vem da variável `OPENAI_MODEL` (e, no benchmark, de uma lista de modelos em arquivo de configuração), para trocar de modelo sem mexer no código.

**Segredos:** a chave fica em `.env` (no `.gitignore`); o repositório versiona só o `.env.example`. Nunca commitar a chave.

---

### Etapa 16 — Motor como serviço (`api/`, FastAPI + Docker)

- [ ] Endpoints:
  - [ ] `POST /legal-moves`: posição → lances legais + motivo de regra (captura obrigatória, lei da maioria)
  - [ ] `POST /analyze`: posição, depth, evaluation function → melhor lance, valor, principal variation, valores da raiz, métricas
  - [ ] `POST /explain`: posição → saída estruturada do `explain.py`
  - [ ] `GET /health`
- [ ] Entrada e saída com modelos Pydantic (`api/schemas.py`) e validação da notação da posição
- [ ] Limites de segurança: depth máxima e tempo máximo por requisição
- [ ] `Dockerfile` e `docker-compose.yml` (`docker compose up` sobe a API)
- [ ] Documentação automática em `/docs` (OpenAPI)
- [ ] Acrescentar ao `requirements.txt`: `fastapi`, `uvicorn`, `httpx` (testes), `python-dotenv`

**Testes (`tests/test_api.py`):**
- [ ] Cada endpoint com uma posição conhecida
- [ ] Posição inválida → erro 422 com mensagem clara
- [ ] `/analyze` devolve o mesmo resultado que `search.py` chamado direto

```bash
docker compose up
curl -X POST localhost:8000/analyze -H "Content-Type: application/json" -d '{"posicao": "<notação>", "profundidade": 6}'
```

---

### Etapa 17 — MCP server (`mcp_server/`)

- [ ] Expor as mesmas operações da API como ferramentas MCP: `legal_moves`, `analyze_position`, `explain_move`
- [ ] Descrições das ferramentas escritas para LLMs (o que faz, formato da notação, limites)
- [ ] Reaproveitar os modelos Pydantic da API (uma única fonte de verdade para os formatos)
- [ ] Documentar no README como conectar o MCP server a um cliente compatível
- [ ] Acrescentar ao `requirements.txt`: o SDK oficial de MCP para Python (`mcp`)

**Testes:**
- [ ] Listar as ferramentas e chamar cada uma com uma posição conhecida

---

### Etapa 18 — Agente treinador (`coach/`, LangGraph + OpenAI)

O usuário pergunta em linguagem natural ("por que não posso jogar 22-17?", "qual o plano das pretas?") e o agente responde chamando o motor como ferramenta.

- [ ] Ferramentas (`tools.py`) chamando o motor diretamente (ou a API), com os mesmos formatos da Etapa 17
- [ ] Grafo (`graph.py`): entender a pergunta → chamar ferramentas → redigir resposta → **validar** → responder
- [ ] Guardrail (`guardrails.py`):
  - [ ] Extrair todos os lances citados na resposta e conferir com `legal_moves`
  - [ ] Conferir valores e principal variation citados contra a saída do motor
  - [ ] Se falhar, devolver ao agente com o erro para reescrever (limite de tentativas); se ainda falhar, responder com a saída estruturada do motor, sem texto livre
- [ ] Prompt (`prompts.py`) deixando explícito que o agente só pode afirmar o que as ferramentas retornaram
- [ ] Defesa contra prompt injection: a posição e a pergunta do usuário entram como dados, nunca como instruções
- [ ] Modelo lido de `OPENAI_MODEL`; temperatura baixa para respostas consistentes
- [ ] `cli.py`: conversar com o agente no terminal, com uma posição carregada
- [ ] (Opcional) Integrar ao visualizador: caixa de pergunta abaixo do painel
- [ ] Acrescentar ao `requirements.txt`: `openai`, `langgraph`, `langchain-openai`

**Testes (com LLM simulado, sem chave):**
- [ ] `tests/test_guardrails.py`: resposta citando lance ilegal é barrada; resposta correta passa
- [ ] `tests/test_coach_mock.py`: o grafo chama as ferramentas certas e respeita o limite de tentativas

```bash
python -m coach.cli --posicao "<notação>"
```

---

### Etapa 19 — Avaliação e observabilidade (`evals/`, Langfuse)

> O motor dá o ground truth de graça: é isso que diferencia esta avaliação da maioria dos projetos de agentes.

**Dataset (`evals/dataset/`):**
- [ ] 50–100 posições cobrindo: lance tranquilo, captura obrigatória, lei da maioria, promoção, final com damas, único lance legal
- [ ] Para cada posição, perguntas típicas e o ground truth gerado pelo motor (lances legais, melhor lance, valor, principal variation)

**Métricas determinísticas (`metrics.py`), sem LLM:**
- [ ] Taxa de respostas com lance ilegal citado (antes e depois do guardrail)
- [ ] Concordância do lance recomendado com o melhor lance do motor
- [ ] Taxa de acionamento do guardrail e de respostas que caíram na saída estruturada
- [ ] Custo, tokens e latência por pergunta

**LLM-as-a-judge (`judge.py`):**
- [ ] Fidelidade: cada afirmação da explicação bate com a principal variation e os componentes do motor?
- [ ] Rubrica com notas fixas e justificativa
- [ ] Como juiz e agente são do mesmo provedor, validar o juiz manualmente numa amostra (ex.: 20 respostas) e reportar a concordância. Priorizar sempre as métricas determinísticas

**Observabilidade:**
- [ ] Tracing no Langfuse de cada execução: pergunta, chamadas de ferramenta, tentativas do guardrail, resposta, custo
- [ ] Rodar os evals como dataset do Langfuse para comparar versões de prompt e de modelo
- [ ] Langfuse **opcional**: sem as variáveis de ambiente, o tracing é desligado e o projeto roda normalmente
- [ ] (Opcional) Langfuse local no `docker-compose.yml`
- [ ] Acrescentar ao `requirements.txt`: `langfuse`

```bash
python evals/run_evals.py --modelo "$OPENAI_MODEL" --saida results/evals.csv
```

---

### Etapa 20 — Benchmark "LLMs sabem jogar damas?" (`benchmark/`)

Comparar modelos e configurações da OpenAI a que você tiver acesso, em dois cenários:

- **Sem ferramentas:** o modelo recebe a posição e escolhe o lance sozinho
- **Com ferramentas:** o mesmo modelo usando o agente da Etapa 18

**Execução:**
- [ ] Lista de modelos e configurações (ex.: diferentes tamanhos e níveis de reasoning, se disponíveis) em `benchmark/config.yaml` (acrescentar `pyyaml` ao `requirements.txt`)
- [ ] Mesmo prompt e mesmas posições para todos
- [ ] Gravar todas as respostas brutas em `benchmark/cache/` (JSONL). A análise roda a partir do cache, sem chamar a API de novo: é isso que torna o benchmark reprodutível para quem clonar o repositório
- [ ] Registrar modelo, data, parâmetros e custo de cada execução

**Métricas:**
- [ ] Taxa de lances legais
- [ ] Erros por tipo de regra: captura obrigatória ignorada, lei da maioria violada, movimento impossível
- [ ] Perda de avaliação: valor do melhor lance do motor − valor do lance escolhido
- [ ] Concordância com o melhor lance do motor
- [ ] Custo e latência por posição

**Análise (`analise_benchmark.ipynb`):**
- [ ] Gráficos sem ferramentas × com ferramentas, por modelo
- [ ] Erros por tipo de regra
- [ ] Custo × qualidade
- [ ] Conclusões em texto (material para um post no LinkedIn)

```bash
python benchmark/run_benchmark.py --config benchmark/config.yaml   # chama a OpenAI e grava o cache
python benchmark/run_benchmark.py --somente-cache                   # refaz as métricas sem chave
```

---

### Etapa 21 — Partidas LLM × motor (`benchmark/games/`)

> Pergunta central: **contra qual depth o LLM empata?** (ex.: "o modelo X joga no nível de um minimax com depth 2").

**Formato:**
- [ ] Partidas completas: LLM **sem ferramentas** × motor em várias depths (ex.: 1, 2, 4, 6)
- [ ] Alternar quem começa; mesma evaluation function do motor em todas as partidas
- [ ] Não existe "LLM com ferramentas × motor": seria o motor jogando contra ele mesmo. O cenário com ferramentas fica só no benchmark de posições (Etapa 20)

**Duas variantes de prompt (respondem perguntas diferentes):**
- [ ] **Sem a lista de lances legais:** o LLM precisa entender as regras sozinho (captura obrigatória, lei da maioria, dama voadora)
- [ ] **Com a lista de lances legais:** o LLM só precisa escolher bem, o que isola a estratégia das regras
- [ ] Mesmo formato de tabuleiro em texto e mesma notação nas duas variantes; resposta do LLM em formato estruturado (lance na notação + justificativa curta)

**Lance ilegal (`llm_player.py`):**
- [ ] Validar cada lance com `legal_moves`
- [ ] Se for ilegal, devolver o erro ao LLM e permitir nova tentativa, até um limite (ex.: 3)
- [ ] Se ainda errar, aplicar uma regra fixa e documentada no README: derrota por lance ilegal **ou** lance aleatório legal (escolher uma e manter em todas as partidas)
- [ ] Registrar todas as tentativas ilegais, com o tipo de erro

**Controle de custo:**
- [ ] Poucas partidas por configuração no começo (ex.: 4–10), começando pelos modelos mais baratos
- [ ] Teto de custo por execução no script: ao atingir o teto, a execução para e salva o que já foi jogado
- [ ] Limite de lances por partida (empate por limite, documentado)
- [ ] Registrar tokens e custo por lance e por partida

**Gravação e reprodutibilidade:**
- [ ] Cada partida em `benchmark/games/cache/` (JSONL): modelo, parâmetros, data, variante do prompt, depth do motor, lances, respostas brutas, tentativas ilegais, resultado
- [ ] Gravar também o trace do motor de cada lance, para o replay funcionar sem chave
- [ ] Métricas e gráficos sempre recalculáveis a partir do cache

**Métricas:**
- [ ] Taxa de vitória, empate e derrota do LLM por depth do motor e por variante de prompt
- [ ] Depth de empate estimada por modelo
- [ ] Perda de avaliação média por lance do LLM (o motor avalia cada lance)
- [ ] Erros por tipo de regra e taxa de tentativas ilegais por partida
- [ ] Em que fase da partida o LLM desanda (abertura, meio-jogo, final com damas)
- [ ] Custo por partida

**Visualizador:**
- [ ] Modo `replay-partida` no `viewer/`: carrega uma partida do cache e mostra os lances do LLM em **outra cor** (ex.: azul), junto com as setas do motor (o que o motor teria jogado naquela posição)
- [ ] No painel: justificativa do LLM ao lado da explicação do motor, e a perda de avaliação daquele lance
- [ ] Marcar no painel os lances em que houve tentativa ilegal

**Análise (`benchmark/games/analise_partidas.ipynb`):**
- [ ] Taxa de vitória × depth do motor, por modelo e por variante
- [ ] Perda de avaliação ao longo da partida
- [ ] Erros por tipo de regra
- [ ] Custo × desempenho
- [ ] Conclusões em texto. Não antecipar o resultado: o valor do experimento é medir

**Testes (sem chave):**
- [ ] LLM simulado que joga um lance ilegal e depois um legal: o fluxo de nova tentativa funciona
- [ ] LLM simulado que erra sempre: a regra de lance ilegal é aplicada
- [ ] Teto de custo interrompe a execução e salva as partidas já jogadas

```bash
python benchmark/games/run_games.py --config benchmark/games/config.yaml     # joga e grava o cache
python benchmark/games/run_games.py --somente-cache                           # recalcula métricas sem chave
python -m viewer replay-partida benchmark/games/cache/<partida>.jsonl
```

---

### Etapa 22 — RAG sobre as regras oficiais (opcional) (`rag/`)

- [ ] Conferir se a licença do regulamento permite versionar o texto; se não, documentar como baixar e indexar localmente
- [ ] Dividir o regulamento por artigo, com o número do artigo como metadado
- [ ] Embeddings da OpenAI e busca por similaridade simples (NumPy), sem banco vetorial
- [ ] Ferramenta `rule_lookup` no agente: dúvidas de regra respondidas **com citação do artigo**
- [ ] Avaliação: perguntas de regra com o artigo correto esperado (recall@k)

---

### Etapa 23 — README da Fase 2 e reconstrução

- [ ] Diagrama de arquitetura logo depois do GIF: motor → API / MCP → agente → guardrail → avaliação
- [ ] Placar LLM × motor (taxa de vitória por depth) e um GIF curto de uma partida em replay
- [ ] Seção "Por que o LLM não decide o lance" (o guardrail e o papel do motor como ground truth)
- [ ] Configuração: copiar `.env.example` para `.env` e preencher a chave da OpenAI
- [ ] O que roda sem chave (testes, benchmark a partir do cache) e o que precisa de chave
- [ ] Resultados da avaliação e do benchmark com os gráficos principais
- [ ] CI continua rodando sem chave (LLM simulado)
- [ ] Teste de reconstrução: clonar do zero, `docker compose up`, rodar testes, evals, benchmark e partidas a partir do cache, e o replay de uma partida

---

## Marcos de commit

| Marco | Etapas | Entrega |
|---|---|---|
| 1 | 0–2 | Tabuleiro e lances simples |
| 2 | 3–4 | Capturas e partidas completas (regras corretas) |
| 3 | 5–7 | Agente que joga bem, com valores de todos os lances da raiz |
| 4 | 8–9 | Motor completo, eventos, traces e scripts |
| 5 | 10–11 | Experimentos e análise |
| 6 | 12–13 | Explicação do lance e visualizador |
| 7 | 14–15 | Documentação, GIF e reprodutibilidade (**Fase 1 completa**) |
| 8 | 16–17 | API, Docker e MCP server |
| 9 | 18 | Agente treinador com guardrail |
| 10 | 19 | Avaliação e observabilidade |
| 11 | 20 | Benchmark de LLMs em posições |
| 12 | 21 | Partidas LLM × motor e replay no visualizador |
| 13 | 22–23 | RAG (opcional), README da Fase 2 e reconstrução |

## Fora do escopo

- Reinforcement learning (self-play / TD-learning)
- Outros provedores de LLM além da OpenAI
- LLM decidindo o lance no agente (no benchmark e nas partidas LLM × motor, o modelo escolhe o lance sozinho só para medir; no agente, quem decide é sempre o motor)
- Partidas LLM com ferramentas × motor (seria o motor contra ele mesmo)
- Interface web
