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

## 2026-12-01 — Etapa 5: evaluation functions

- **[Decisão]** Os pesos iniciais foram os recomendados. São valores de partida, que o torneio da Etapa 10 vai comparar:
  - material: pedra = 1, dama = 3 (exemplo do próprio plano);
  - avanço: 0.1 × (linhas andadas ÷ 6), somado por pedra;
  - centro: 0.1 por peça em c5, d4, e5 ou f4;
  - proteção da última linha: 0.05 por pedra ainda na linha de origem;
  - mobilidade: 0.02 por lance de diferença;
  - vitória e derrota: ±1000. O ajuste pela distância até o fim fica na busca (Etapa 6).
- `damas/evaluation.py`:
  - `componentes(pos, jogador, funcao)` devolve as diferenças (jogador − adversário), sem peso;
  - `avaliar` faz a soma ponderada;
  - `PESOS` é o dicionário único com as três funções: `material`, `posicional` (= material + avanço + centro + última linha) e `mobilidade` (= posicional + mobilidade).
- **[Decisão do autor]** Os testes devem conferir se os valores fazem sentido **em conjunto, principalmente quando o agente age com eles**. As medições abaixo foram feitas com scripts descartáveis, semente 42.

### O que as medições mostraram
1. **Agente guloso de 1 jogada × aleatório (100 partidas):**
   - material: vence 51, perde 49;
   - posicional: vence 35, perde 65;
   - mobilidade: vence 15, perde 85.
   - O agente que olha só o próprio lance não vê a recaptura: avança peças para o centro e as perde. É o efeito de horizonte, e não um defeito dos pesos.
2. **Agente que olha 2 jogadas (seu lance + a melhor resposta) × aleatório:** vence 100 de 100 com as três funções. Com a avaliação guiando a escolha, o agente joga com sentido.
3. **Confrontos diretos entre funções, com 2 jogadas e 40 partidas:** resultados dentro do ruído, sem conclusão possível. Por exemplo, posicional 13 × material 18, com 9 empates. Comparar funções é o objetivo da Etapa 10.
4. **Maior variação da parte posicional num único lance simples**, em posições de 100 partidas reais:
   - posicional: 0.12;
   - mobilidade: 0.54.
   - Nos dois casos é menos que uma pedra (1), então o material domina.
5. **Maior |avaliação| observada:** cerca de 13.7. A vitória (1000) fica muito acima.
6. **Problema encontrado na mobilidade.**
   - Com a captura obrigatória, quem tem uma captura disponível fica com poucos lances legais.
   - Por isso, oferecer uma peça de graça **aumenta** a mobilidade de quem a oferece.
   - Exemplo: `W:Wd4,a1,c1:Bf6,g7,b8`. O lance `d4-e5` entrega a pedra (as pretas só têm `f6:d4`) e dá mobilidade +3. O lance seguro `d4-c5` dá 0.
   - Na avaliação, a entrega vale 0.227 e o lance seguro 0.167.
   - Na busca, o material vê a perda logo na jogada seguinte. Mas, numa folha da busca, posições com captura pendente ganham um bônus falso.
   - Decisão tomada no início da Etapa 6; ver abaixo.

### Testes (`tests/test_evaluation.py`)
- **Os do plano:**
  - posição simétrica avalia 0 (a posição inicial e posições espelhadas tiradas de partidas);
  - peça a mais avalia positivo;
  - `avaliar` é igual à soma ponderada dos componentes.
- **Coerência:**
  - antissimetria entre os lados;
  - girar o tabuleiro e trocar as cores não muda a avaliação;
  - função desconhecida dá erro.
- **Pesos em conjunto:**
  - dama vale mais que pedra;
  - nenhum lance simples muda a parte posicional em uma pedra ou mais;
  - promover melhora a avaliação em mais de uma pedra;
  - vitória vale mais de 10 vezes qualquer avaliação observada;
  - o agente que olha 2 jogadas vence o aleatório em pelo menos 90% de 20 partidas, sem nenhuma derrota.
- **[Refeito]** O teste de simetria comparava a avaliação com exatamente 0 e falhou por arredondamento (−2·10⁻¹⁷). Passou a comparar com tolerância.
- **Total: 93 testes passando, em cerca de 8 segundos.**

## 2026-12-01 — Mobilidade corrigida (Etapa 5, revisitada)

- **[Decisão]** A mobilidade passou a contar só os **lances simples** de cada lado, ignorando a obrigação de captura. Isso corrige o problema do item 6 da Etapa 5.
- **[Refeito]** Mudou `_num_lances` em `evaluation.py`. Novo teste: `test_mobilidade_nao_premia_entregar_peca`, com a posição `W:Wd4,a1,c1:Bf6,g7,b8`.
- **Pergunta do autor:** "e se entregar for de fato a melhor opção?"
  - A mudança não proíbe a entrega. Só tira um bônus estático que a avaliação dava a qualquer entrega.
  - Quem decide se uma entrega vale a pena é a busca: ela joga a captura obrigatória do adversário e o que vem depois, e só então avalia o material.
  - **[Decisão]** Foi combinado um teste na Etapa 6 com uma posição em que entregar uma peça é o melhor lance, para garantir que a busca encontra esse lance.

## 2026-12-01 — Etapa 6: depth-limited minimax

- `damas/search.py`, com `minimax(raiz, profundidade, funcao)`:
  - os valores são sempre do ponto de vista de quem joga na raiz (MAX);
  - `raiz` pode ser uma `Partida`, e aí o histórico conta para os empates, ou só uma `Posicao`.
- **Fim de jogo, em qualquer nó, inclusive nas folhas e antes do depth limit:**
  - sem lances legais: perde quem joga, valendo `VITORIA − ply` ou `DERROTA + ply` (vencer cedo vale mais, perder tarde vale mais);
  - tripla repetição e 30 jogadas só de damas valem 0, com as mesmas regras de `game.py`.
  - Com isso, a busca enxerga empates usando o histórico real da partida.
- **Duas contagens de nós:**
  - `nos_visitados`: todas as posições alcançadas;
  - `nos_expandidos`: as posições cujos filhos foram gerados.
- `valores_raiz` guarda o valor de **cada** lance da raiz. `melhores_lances()` devolve os lances empatados no melhor valor.
- `AgenteMinimax(profundidade, funcao, semente)`:
  - sem semente, escolhe o primeiro dos melhores lances (determinístico);
  - com semente, sorteia de forma reprodutível entre os empatados, como o plano pede para o torneio.
- **Desempenho na posição inicial, função posicional:**
  - profundidade 4: 1.8 mil nós em 0.2 s;
  - profundidade 6: 47 mil nós em 4.7 s.
- **Como as posições de "melhor lance conhecido" foram obtidas:**
  - um script descartável gerou posições aleatórias só com pedras (3 ou 4 de cada lado);
  - selecionou as que tinham um único melhor lance na profundidade 4;
  - confirmou cada uma com as profundidades 6, 8 e 10: o mesmo lance, único, em todas.
  - Captura que ganha material: `W:Wf4,e5,h6:Bg3,b4,d6`. `e5:c7` vale +2, `f4:h2` vale 0 (na profundidade 8: +3 contra +1).
  - Vitória em 2 lances: `W:Wa3,e3,b4,d4:Bg5,e7,g7` → `e3-f4`, valor `VITORIA − 3`.
  - **Entrega que é o melhor lance:** `W:Wg3,h4,g5,f6:Be3,e7,d8,f8` → `g5-h6`. As pretas só podem capturar (`e7:g5`), e as brancas recuperam com saldo de +1. O segundo melhor lance vale −1 (na profundidade 6, −3).
- **Testes (`tests/test_search.py`):**
  - as três posições acima; a da entrega também com as funções posicional e mobilidade;
  - derrota sem lances na raiz;
  - fim de jogo antes do depth limit;
  - o lado em desvantagem procura a tripla repetição (com histórico), e sem histórico a repetição não conta;
  - valores de todos os lances da raiz;
  - contagem exata de nós nas profundidades 1 e 2;
  - a busca não altera a partida;
  - o agente minimax é reprodutível com semente e vence o aleatório em 10 de 10.
- **Total: 114 testes passando, em cerca de 8 segundos.**

## 2026-12-01 — Quiescence search: considerada, não aplicada

- **O que é:** uma extensão da busca que, ao chegar ao depth limit, continua enquanto houver captura obrigatória. Assim, a avaliação não é feita no meio de uma troca (efeito de horizonte).
- **Por que foi considerada:**
  - nas medições da Etapa 5, o agente que olha só o próprio lance perdia peças por não ver a recaptura;
  - com a captura obrigatória, as combinações das damas são justamente sequências de capturas forçadas.
- **[Decisão do autor]** Fica **fora do projeto a princípio**. Está citada no README em "Limitações e próximos passos", como algo considerado e não aplicado.
- **Motivos:**
  - não está no plano;
  - a Etapa 7 compara alpha-beta e minimax valor por valor, e outra mudança na busca ao mesmo tempo misturaria as duas coisas;
  - o teste da entrega correta (`g5-h6`) já passa sem ela, com profundidade 4.

## 2026-12-01 — Etapa 7: alpha-beta pruning e move ordering

- `alphabeta(raiz, profundidade, funcao, exato_na_raiz=False, ordenar=True)` em `damas/search.py`. É do tipo fail-soft e conta os cutoffs em `cortes`.
- **Move ordering** (`ordenar_lances`): capturas, depois promoções, depois o resto, mantendo a ordem original entre os iguais. O parâmetro `ordenar` permite desligá-la, para medir o ganho na Etapa 11.
- **Tipo de bound de cada lance da raiz** (`ValorRaiz(lance, valor, bound)`):
  - `exact`: valor exato;
  - `upper bound`: o lance é pior que o melhor, e o valor verdadeiro é ≤ o valor guardado;
  - `cut`: o lance não foi buscado.
- **Definições de implementação, sem efeito nas regras:**
  - como a raiz não tem limite superior, a única poda possível nela acontece depois de uma **vitória imediata** (`VITORIA − 1`, o maior valor possível); os lances restantes ficam marcados como `cut`;
  - cada lance da raiz é buscado com alpha = melhor − 1e-9. Assim, os lances empatados com o melhor também saem `exact`, e o sorteio entre empatados do torneio continua possível.
- `exato_na_raiz=True` busca cada lance da raiz com janela completa e sem poda na raiz. Todos os lances saem `exact`, com os mesmos valores do minimax.
- **`AgenteMinimax`:**
  - passou a usar o alpha-beta por padrão, com o parâmetro `algoritmo` (`"alphabeta"` ou `"minimax"`);
  - o desempate agora segue a ordem do caminho, para que os dois algoritmos escolham o mesmo lance.
- **Medições na posição inicial (função posicional):**

  | Profundidade | Minimax: nós expandidos | Minimax: tempo | Alpha-beta: nós expandidos | Alpha-beta: tempo |
  |---|---|---|---|---|
  | 4 | 359 | 0.19 s | 207 | 0.08 s |
  | 6 | 9 301 | 4.7 s | 2 187 | 0.66 s |
  | 7 | — | — | 6 179 | 1.3 s |

  Os valores foram idênticos em todas as profundidades.
- **Achado sobre o move ordering do plano:**
  - nas damas brasileiras, a captura é obrigatória: se existe captura, todos os lances legais são capturas, e se não existe, nenhum é;
  - por isso, "capturas primeiro" nunca reordena nada, e só "promoções primeiro" tem efeito;
  - medição em posições de 30 partidas aleatórias, profundidade 4: 60 634 nós expandidos com ordenação e 61 318 sem, cerca de **1%** de ganho;
  - o ganho maior deve vir da Etapa 8, que ordena pelo melhor lance da iteração anterior.
- **[Refeito]**
  - `exato_na_raiz` também podava a raiz depois de uma vitória imediata. Corrigido: no modo exato não há poda na raiz.
  - O teste "o agente escolhe o mesmo lance com os dois algoritmos" falhou em `W:WKf8:BKc5`, que tem duas vitórias imediatas: o alpha-beta poda a segunda e não a inclui entre os empatados. A regra foi documentada, e o teste agora aceita, nesse caso, qualquer lance ótimo.
  - `valores_raiz` deixou de ser uma tupla `(lance, valor)` e passou a ser `ValorRaiz(lance, valor, bound)`; os testes da Etapa 6 foram adaptados.
- **Testes:**
  - mesmo valor e mesmo conjunto de lances empatados que o minimax (profundidades 1 a 4, três funções, posições de partidas reais e partida com histórico de repetição);
  - menos nós expandidos que o minimax;
  - cutoffs contados;
  - bounds coerentes com o minimax;
  - `exato_na_raiz` igual ao minimax;
  - poda na raiz;
  - ordem da ordenação de lances;
  - a ordenação não muda o valor;
  - o agente com os dois algoritmos.
- **Total: 135 testes passando, em cerca de 33 segundos.** A maior parte do tempo vai para as comparações com o minimax sem poda.

## 2026-12-01 — Etapa 8: iterative deepening, transposition table, PV e eventos

- **[Decisão]** O Zobrist hashing usa a semente 42 (`damas/zobrist.py`). O hash é atualizado de forma incremental a cada lance.
- **[Decisão, com ajuste]** A recomendação aprovada era "não gravar na tabela os resultados de buscas em que um empate por histórico foi detectado".
  - Na implementação, ficou claro que isso não basta: um valor gravado a partir de um caminho sem repetições pode ser **lido** em outro caminho em que haveria uma tripla repetição mais adiante.
  - A regra implementada é mais segura e tem a mesma intenção: a tabela (consulta e gravação) só é usada em posições alcançadas por um **lance irreversível** (movimento de pedra ou captura), ou seja, com contagem de jogadas só de damas igual a 0.
  - Depois de um lance irreversível, nenhuma posição anterior pode se repetir e a contagem volta a zero. Então o valor não depende do caminho, e o teste "mesmo resultado com e sem tabela" fica garantido por construção.
  - O custo é o previsto: a tabela não ajuda nos trechos só de damas.
- **Transposition table:**
  - cada entrada guarda a profundidade restante, o valor, o tipo de bound (`exact`, `lower bound` ou `upper bound`) e o melhor lance;
  - uma entrada é substituída quando a nova busca foi pelo menos tão profunda;
  - vitória e derrota são convertidas para a distância a partir do nó ao entrar na tabela, e de volta ao sair;
  - a tabela dura uma busca (todas as iterações do iterative deepening).
- **`buscar(raiz, profundidade_max, tempo_limite, ...)`:**
  - iterative deepening em que cada iteração começa pelo melhor lance da anterior; nos nós internos, o primeiro lance é o melhor guardado na tabela;
  - com limite de tempo, a iteração interrompida é descartada e vale a última concluída (a profundidade 1 sempre termina);
  - as contagens de nós somam todas as iterações.
- `alphabeta()` continua sendo uma busca numa única profundidade, agora com as opções `usar_tt` (desligada por padrão) e `on_event`.
- **Principal variation:**
  - cada `ValorRaiz` tem a sua `pv`, e `ResultadoBusca.pv` é a PV do melhor lance;
  - quando a tabela corta a busca, a PV é completada seguindo os melhores lances guardados nela, enquanto forem legais;
  - o minimax também passou a devolver PV.
- **Eventos (`on_event`):**
  - `search_start`, `root_move` (lance, valor, bound, PV), `cutoff`, `depth_done` (nós, cortes, acertos da tabela, tempo) e `best_move`;
  - os eventos usam só tipos de JSON, e os lances vêm em notação algébrica.
- `damas/trace.py`: `Gravador` (callback que acumula os eventos), `gravar` e `carregar`.
- **Medições na posição inicial (função posicional):**

  | Profundidade | Alpha-beta direto | Iterative deepening + tabela | Iterative deepening sem tabela |
  |---|---|---|---|
  | 6 | 2 187 nós, 0.33 s | 1 641 nós, 0.25 s | 3 140 nós |
  | 7 | 6 179 nós, 0.85 s | 3 603 nós, 0.52 s | 9 099 nós |
  | 8 | 13 027 nós, 1.8 s | 7 631 nós, 1.0 s | 20 224 nós, 2.9 s |

  Os valores foram idênticos nas três versões.
- **Testes:**
  - Zobrist: transposição por ordens diferentes, lado a jogar e hash incremental igual ao calculado do zero;
  - mesmo resultado com e sem tabela, em posições de partidas, em partidas com histórico e num teste de estresse com finais só de damas e posições repetidas no histórico, comparado também com o minimax;
  - a tabela reduz os nós expandidos;
  - iterative deepening igual ao alpha-beta;
  - cada iteração começa pelo melhor lance da anterior;
  - limite de tempo;
  - PV legal; sem tabela, a folha da PV tem exatamente o valor do lance (253 folhas conferidas);
  - mesmo resultado com e sem `on_event`;
  - sequência de eventos;
  - evento de cutoff;
  - ida e volta do trace (`tests/test_trace.py`).
- **[Refeito]**
  - A primeira amostra de "partidas com histórico" não tinha nenhuma posição repetida no histórico, que é justamente o caso arriscado para a tabela. Foi acrescentado um teste dirigido, com finais de damas jogados ao acaso.
  - Esse teste levava 16 s com o minimax na profundidade 4; a comparação com o minimax passou para a profundidade 3.
- **Total: 162 testes passando, em cerca de 76 segundos.** As comparações com o minimax sem poda dominam o tempo.
- **Marco 4 (Etapas 8 e 9)** fica concluído com a Etapa 9 (scripts).
