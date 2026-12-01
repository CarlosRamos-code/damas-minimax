# Diário do projeto: evolução, decisões e retrabalho

Registro cronológico do que foi feito, das escolhas tomadas (e por quem), do que precisou ser refeito e do que ainda está pendente. O plano original de etapas é o `PLANO_PROJETO_DAMAS.md`; este arquivo documenta como ele foi executado na prática.

Legenda: **[Decisão]** escolha aprovada pelo autor · **[Fonte]** fato tirado de documento oficial · **[Refeito]** algo corrigido depois · **[Pendente]** dúvida ainda em aberto

---

## 2026-12-01 — Etapa 0: ambiente e esqueleto

- **[Decisão]** A raiz do repositório é `estudos/damas/damas-minimax/`, e o pacote fica em `damas-minimax/damas/`, como no plano.
- **[Decisão]** Python 3.12+ (a versão instalada na máquina é a 3.12.3).
- **[Decisão]** Por enquanto, só git local. O repositório no GitHub fica para depois (o `gh` não está instalado).
- **[Decisão]** Na Etapa 0 foi criada só a estrutura de pastas da Fase 1. As pastas da Fase 2 serão criadas na Fase 2.
- As pastas vazias receberam um `.gitkeep` para que o git as versione.
- O `.env` entrou no `.gitignore` desde já, para a chave da API (Fase 2) nunca ser commitada. Regra do projeto: nenhum dado confidencial no repositório.
- Dependências diretas fixadas no `requirements.txt`: jupyter 1.1.1, matplotlib 3.11.2, pandas 3.1.2, pillow 13.0.0, pygame 2.6.1, pytest 9.2.0.
- Verificação: `pip install -r requirements.txt` e `pytest` passaram tanto no `.venv` quanto num ambiente novo.
- **[Refeito]** O primeiro commit saiu sem o README, mas a Etapa 0 pede para anotar a versão do Python nele. Corrigido num segundo commit com um README mínimo.

## 2026-12-01 — Pesquisa das regras e da notação (antes da Etapa 1)

### Fontes consultadas
1. **Regras oficiais da FMJD/IDF para damas-64**: https://fmjd64.org/rules-of-the-game/ (página em inglês, sem data nem versão). É a fonte principal das regras do jogo.
2. **CODEX: Regulamento Oficial de Competição de Damas** (cópia em https://damasciencias.com.br/codex/, deliberação de 9/5/2020). Apesar do logo da CBD, o texto diz que é da Federação Paulista de Damas. É um regulamento de **competição**: o Art. 89 remete as regras do jogo à FMJD. O PDF em ratingdamas.org não abriu (erro de SSL).
3. **Padrão PDN 3.0**: https://wiegerw.github.io/pdn/gametype.html e https://wiegerw.github.io/pdn/fen.html

### Fatos confirmados
- **[Fonte]** Tabuleiro: a grande diagonal começa à esquerda de cada jogador, e a primeira casa à esquerda é escura (FMJD 2.1.4).
- **[Fonte]** Nomes das casas: colunas `a`–`h` da esquerda para a direita, vistas pelo jogador das brancas. As linhas vão de 1 a 8, e a linha 1 é a mais próxima das brancas (FMJD 8.2).
- **[Fonte]** Posição inicial (FMJD 8.4):
  - brancas em a1, a3, b2, c1, c3, d2, e1, e3, f2, g1, g3, h2;
  - pretas em a7, b6, b8, c7, d6, d8, e7, f6, f8, g7, h6, h8.
- **[Fonte]** As brancas sempre fazem o primeiro lance (FMJD 3.3).
- **[Fonte]** Notação dos lances: algébrica. Lance simples com `-` (ex.: `a3-b4`), captura com `:` (FMJD 8.5). O CODEX (Art. 06 A) também aceita `x`.
- **[Fonte]** No PDN, as damas brasileiras são o `GameType "26,W,8,8,A0,0"`: notação alfanumérica, `a1` no canto inferior esquerdo de quem começa (as brancas), e esse canto é uma casa jogável.
- **[Fonte]** Regras de captura (para a Etapa 3):
  - a pedra captura para frente e para trás (FMJD 4.1);
  - a dama é voadora e pode parar em qualquer casa livre depois da peça capturada (4.3 e 4.6);
  - uma mesma peça não pode ser saltada duas vezes (4.8);
  - as peças só saem do tabuleiro no fim da sequência, o "golpe turco" (4.11);
  - **regra brasileira (4.16.1):** é obrigatório capturar o maior número de peças, **sem importar a qualidade** (dama vale o mesmo que pedra). Entre sequências de mesmo tamanho, a escolha é livre;
  - **regra brasileira (4.16.2):** a pedra que passa pela última linha e continua capturando segue como pedra.

### Conflito encontrado e como foi resolvido
- O plano usava casas de 1 a 32 e exemplos como "26-23". Já a notação oficial das 64 casas é algébrica (`c3-d4`).
- **[Decisão]** Por dentro, as casas são numeradas de 1 a 32 (uma lista de 33 posições, sem usar o índice 0). Tudo o que aparece para o usuário (lances, FEN, terminal, visualizador) usa a notação algébrica. Os exemplos do README e do plano passam a usar `c3-d4` em vez de "26-23".
- **[Decisão]** O formato de posição é o FEN do PDN, com as casas em notação algébrica, para ficar coerente com o `A0` do GameType 26. Exemplo: `W:Wa1,c1,...:Bb6,...`, com `K` antes da casa quando a peça é dama.
  - Ressalva: a gramática do PDN aceita casas numéricas e algébricas, mas não amarra explicitamente o formato ao GameType. O uso de casas algébricas no FEN é uma **inferência** a partir do `A0`.

### Pendências registradas (resolvidas em 2026-12-01, ver abaixo)
- Regra de empate: as fontes divergem.
  - FMJD 7.2.5: empate após **15** lances seguidos só de damas, sem mover pedras e sem captura.
  - CODEX Art. 59 B: **20** lances.
  - As duas preveem a tripla repetição (FMJD 7.2.3, CODEX 59 C).
- Nenhuma das fontes diz com todas as letras o que acontece quando a captura da pedra **termina** na última linha.

## 2026-12-01 — Decisões sobre as pendências

- **[Decisão — Etapa 4]** Regra de empate da FMJD:
  - empate após **15 lances seguidos só de damas**, sem mover pedras e sem captura (FMJD 7.2.5);
  - **tripla repetição** da mesma posição com o mesmo lado a jogar (FMJD 7.2.3).
  - Motivo: a FMJD é a fonte das regras do jogo; o CODEX é um regulamento regional de competição.
- **[Decisão — Etapa 3]** A pedra cuja captura **termina** na última linha é promovida a dama. É a leitura de FMJD 3.6 e 4.16.3. Só não há promoção quando a pedra passa pela última linha e continua capturando (4.16.2).

## 2026-12-01 — Etapa 1: tabuleiro

- **[Decisão]** O pacote `damas/` é encontrado pelo pytest graças a um `pyproject.toml` que contém só `[tool.pytest.ini_options] pythonpath = ["."]`.
- Numeração interna (detalhe de implementação, sem efeito na notação):
  - a casa 1 é `a1`, e a contagem segue da esquerda para a direita e de baixo para cima;
  - linha 1: casas 1–4 = a1, c1, e1, g1; linha 2: casas 5–8 = b2, d2, f2, h2; e assim por diante até a casa 32 = h8;
  - assim, as brancas começam nas casas 1–12 e as pretas nas casas 21–32.
- Peças codificadas como inteiros com sinal:
  - brancas positivas: pedra = 1, dama = 2;
  - pretas negativas: pedra = −1, dama = −2;
  - vazio = 0;
  - o sinal indica a cor, o que facilita a geração de lances.
- Exibição no terminal: `b` = pedra branca, `B` = dama branca, `p` = pedra preta, `P` = dama preta, `.` = casa escura vazia. A linha 8 aparece em cima.

## 2026-12-01 — Etapa 2: lances simples

- `damas/rules.py`:
  - `Lance` é imutável, com `caminho` (origem, casas de pouso, destino), `capturadas` e `promove`;
  - `lances_simples(pos)` devolve os lances em ordem determinística (por caminho).
- `damas/board.py` ganhou duas tabelas pré-calculadas:
  - `RAIOS[casa][direção]`: as casas da diagonal até a borda, usadas pela dama voadora;
  - `linha_promocao(lado)`: a última linha de cada lado.
- **Promoção:** nesta etapa, o lance só **marca** a promoção (`promove=True` quando a pedra para na última linha). A troca da pedra pela dama no tabuleiro acontece em "aplicar lance", na Etapa 4 (`game.py`), como prevê o plano.
- **Notação do lance simples:** `c3-d4` (FMJD 8.5.2). A notação de captura (`:`) entra na Etapa 3.
- Ainda não existe uma função `lances_legais`. Ela só faz sentido com captura obrigatória e lei da maioria (Etapa 3); criá-la agora devolveria lances ilegais em posições com captura.
- **Testes:** posição inicial com 7 lances para cada lado; pedra isolada, na borda e bloqueada; dama no centro (13 lances), no canto (grande diagonal), bloqueada, cercada e andando para trás; promoção das brancas e das pretas.
- **Marco 1 (Etapas 0–2) concluído.**

## 2026-12-01 — Etapa 3: capturas por DFS

- **[Decisão]** A captura é escrita com `:` (FMJD 8.5.3) e **sempre com o caminho completo** (ex.: `c3:e5:c7`). A leitura (`encontrar_lance`) aceita `-`, `:` e `x`.
- `damas/rules.py`:
  - `_capturas_da_peca` faz uma DFS a partir de cada peça. A peça sai da origem antes da busca, então pode passar de novo por essa casa.
  - As peças capturadas **continuam no tabuleiro** durante a sequência: bloqueiam o caminho e não podem ser saltadas de novo (golpe turco).
  - A dama procura a primeira peça em cada diagonal e cria um ramo para cada casa livre depois dela.
  - Só são registradas as sequências **completas**, isto é, aquelas em que não há mais captura a partir do último pouso.
- `analisar_legalidade(pos)` devolve os lances legais e os **motivos**, sempre nesta ordem:
  - `unico_lance`: há exatamente um lance legal;
  - `lei_da_maioria`: capturas menores foram descartadas;
  - `captura_obrigatoria`: há captura, então os lances simples são ilegais.
  - Mais de um motivo pode valer ao mesmo tempo. A explicação da Etapa 12 escolhe qual destacar.
- **Como a posição do teste do golpe turco foi encontrada:**
  - um script descartável comparou a DFS com uma variante que remove a peça na hora da captura, em 200 mil posições aleatórias (semente 1);
  - a primeira posição em que as duas divergiram foi simplificada para `W:WKb8:Bf2,b4,b6,c7`;
  - nela, a 4ª captura exigiria pousar em c7, a casa da primeira peça capturada, que ainda está no tabuleiro.
- **[Refeito]** O plano pedia para "conferir as regras na fonte oficial da CBD". O texto de regras da CBD não estava acessível: o PDF do CODEX deu erro de SSL, e o CODEX é um regulamento de competição. Como o próprio CODEX (Art. 89) remete as regras do jogo à FMJD, a fonte citada no README passou a ser a FMJD (seção 4.16 para a versão brasileira).
- **Testes, um caso por regra:**
  - captura simples obrigatória;
  - zigue-zague;
  - captura para trás;
  - captura pelas pretas;
  - dama à distância com várias casas de parada;
  - dama mudando de direção;
  - lei da maioria, inclusive mostrando que dama conta igual a pedra;
  - pedra e dama sem saltar a mesma peça duas vezes;
  - golpe turco;
  - pedra que passa pela última linha sem ser promovida;
  - captura que termina na última linha e promove;
  - leitura da notação e rejeição de lance ilegal.
- **Total: 49 testes passando.**

## 2026-12-01 — Etapa 4: partida e agentes

- **[Decisão]** O empate por lances só de damas conta **15 lances de cada lado, ou seja, 30 jogadas**. A FMJD 7.2.5 não diz se são 15 lances de cada lado ou 15 jogadas somadas; em damas, "lance" costuma contar as duas cores juntas.
- **[Decisão]** Só as duas regras de empate escolhidas foram implementadas. As outras da FMJD para finais específicos (7.2.4 e 7.2.6 a 7.2.8) ficam como próximos passos e estão registradas como limitação no README.
- **[Decisão]** O teste de robustez usa 500 partidas aleatório × aleatório com semente fixa 42.
- `damas/game.py`:
  - `fazer_lance` e `desfazer_lance` alteram a própria posição (é o que a busca vai usar);
  - `aplicar_lance` devolve uma cópia;
  - a classe `Partida` guarda o histórico, a contagem de jogadas só de damas, as repetições e o resultado (`vencedor` e `motivo`);
  - ordem das verificações depois de cada lance: sem peças → sem lances → tripla repetição → 30 jogadas só de damas;
  - a repetição usa como chave as casas e o lado a jogar, e conta também a posição inicial.
- `damas/agents.py`:
  - `AgenteAleatorio` com semente;
  - `AgenteHumano` lê o lance do teclado e pergunta de novo se o lance for ilegal; a entrada e a saída podem ser trocadas, o que permite testá-lo;
  - `jogar_partida`. As regras de empate garantem que toda partida termina: as pedras têm um número finito de lances para a frente, as capturas reduzem o material e a contagem só de damas encerra o resto.
- **Testes novos (`tests/test_game.py`):** este arquivo não estava listado no plano, mas a Etapa 4 precisava de testes próprios. Cobrem:
  - aplicar, desfazer, captura e promoção;
  - pedra que passa pela última linha e continua pedra;
  - derrota sem peças e sem lances;
  - lance ilegal rejeitado;
  - tripla repetição e as 30 jogadas só de damas;
  - lance de pedra zerando a contagem;
  - desfazer na partida;
  - reprodutibilidade do agente aleatório e o agente humano;
  - robustez com 500 partidas, que confere resultado válido e, ao desfazer todos os lances, a volta exata à posição inicial.
- **[Refeito]** A primeira versão do teste das 30 jogadas usava pedras que eu achava bloqueadas, mas que podiam andar, e o ajudante do teste escolhia lances de pedra, que zeram a contagem. Corrigido: o ajudante só escolhe lances de dama, e a posição passou a ter só duas damas.
- **Total: 64 testes passando, em cerca de 3 segundos.** Marco 2 (Etapas 3 e 4) concluído.
