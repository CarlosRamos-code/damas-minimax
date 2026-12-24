# Diário do projeto: evolução, decisões e retrabalho

Registro, em ordem, de como o plano de etapas (`PLANO_PROJETO_DAMAS.md`) foi executado na prática: o que foi feito, as escolhas tomadas e seus motivos, os problemas encontrados, o que precisou ser refeito e o que ficou de fora.

As medições citadas foram feitas com scripts descartáveis, que não fazem parte do repositório, sempre com semente fixa. Os resultados que importam viraram testes automatizados.

Legenda: **[Decisão]** escolha feita e seu motivo · **[Fonte]** fato tirado de documento oficial · **[Refeito]** algo corrigido depois · **[Fora do escopo]** considerado e não aplicado

---

## Etapa 0: ambiente e esqueleto

- **[Decisão]** O repositório fica em `damas-minimax/`, com o pacote principal em `damas-minimax/damas/`, como no plano.
- **[Decisão]** Python 3.12+, a versão disponível na máquina de desenvolvimento (3.12.3).
- **[Decisão]** Só a estrutura de pastas da Fase 1 foi criada. As pastas da Fase 2 serão criadas na Fase 2.
- **[Decisão]** Regra do projeto: nenhum dado confidencial no repositório. O arquivo `.env`, que vai guardar a chave da API na Fase 2, fica fora dele desde o início.
- Dependências diretas fixadas no `requirements.txt`: jupyter 1.1.1, matplotlib 3.11.2, pandas 3.1.2, pillow 13.0.0, pygame 2.6.1, pytest 9.2.0.
- O primeiro teste é trivial (`tests/test_trivial.py`), só para validar o ambiente.
- Verificação: `pip install -r requirements.txt` e `pytest` passaram no `.venv` e também num ambiente virtual novo.
- **[Refeito]** A Etapa 0 pede para anotar a versão do Python no README, que ainda não existia. Foi criado um README mínimo.

## Pesquisa das regras e da notação (antes da Etapa 1)

Antes de representar o tabuleiro, era preciso saber a convenção oficial: qual casa é `a1`, quem começa e como os lances são escritos.

### Fontes consultadas
1. **Regras oficiais da FMJD/IDF para damas-64**: https://fmjd64.org/rules-of-the-game/ (página em inglês, sem data nem versão). Passou a ser a fonte principal das regras do jogo.
2. **CODEX: Regulamento Oficial de Competição de Damas** (cópia em https://damasciencias.com.br/codex/, deliberação de 9/5/2020).
   - Apesar do logo da CBD, o texto se apresenta como da Federação Paulista de Damas.
   - É um regulamento de **competição**, e o próprio Art. 89 remete as regras do jogo à FMJD.
   - A versão em PDF, em ratingdamas.org, não abriu (erro de SSL).
3. **Padrão PDN 3.0**: https://wiegerw.github.io/pdn/gametype.html e https://wiegerw.github.io/pdn/fen.html

### Fatos confirmados
- **[Fonte]** Tabuleiro: a grande diagonal começa à esquerda de cada jogador, e a primeira casa à esquerda é escura (FMJD 2.1.4).
- **[Fonte]** Nomes das casas: colunas `a`–`h` da esquerda para a direita, vistas pelo jogador das brancas. As linhas vão de 1 a 8, e a linha 1 é a mais próxima das brancas (FMJD 8.2).
- **[Fonte]** Posição inicial (FMJD 8.4):
  - brancas em a1, a3, b2, c1, c3, d2, e1, e3, f2, g1, g3, h2;
  - pretas em a7, b6, b8, c7, d6, d8, e7, f6, f8, g7, h6, h8.
- **[Fonte]** As brancas sempre fazem o primeiro lance (FMJD 3.3).
- **[Fonte]** Notação algébrica: lance simples com `-` (ex.: `a3-b4`) e captura com `:` (FMJD 8.5). O CODEX (Art. 06 A) também aceita `x`.
- **[Fonte]** No PDN, as damas brasileiras são o `GameType "26,W,8,8,A0,0"`: notação alfanumérica, com `a1` no canto inferior esquerdo de quem começa (as brancas), e esse canto é uma casa jogável.
- **[Fonte]** Regras de captura:
  - a pedra captura para frente e para trás (FMJD 4.1);
  - a dama é voadora e pode parar em qualquer casa livre depois da peça capturada (4.3 e 4.6);
  - uma mesma peça não pode ser saltada duas vezes (4.8);
  - as peças só saem do tabuleiro no fim da sequência, o "golpe turco" (4.11);
  - **regra brasileira (4.16.1):** é obrigatório capturar o maior número de peças, **sem importar a qualidade** (dama conta igual a pedra). Entre sequências de mesmo tamanho, a escolha é livre;
  - **regra brasileira (4.16.2):** a pedra que passa pela última linha e continua capturando segue como pedra.

### Problema: o plano usava números, a regra oficial usa nomes algébricos
O plano previa casas numeradas de 1 a 32 e exemplos como "26-23". A notação oficial das 64 casas, porém, é algébrica (`c3-d4`).

- **[Decisão]** Por dentro, as casas são numeradas de 1 a 32 (uma lista de 33 posições, com o índice 0 sem uso), porque é rápido e segue o plano. Tudo o que aparece para o usuário (lances, posições, terminal e visualizador) usa a notação algébrica. Os exemplos passam a usar `c3-d4` em vez de "26-23".
- **[Decisão]** O formato de posição é o FEN do PDN, com casas em notação algébrica, para ficar coerente com o `A0` do GameType 26.
  - Exemplo: `W:Wa1,c1,...:Bb6,...`, com `K` antes da casa quando a peça é dama.
  - Ressalva: a gramática do PDN aceita casas numéricas e algébricas e não amarra o formato ao GameType. As casas algébricas no FEN são uma **inferência** a partir do `A0`.

### Dúvidas que as fontes não resolviam
- **Regra de empate: as fontes divergem.**
  - FMJD 7.2.5: empate após **15** lances seguidos só de damas, sem mover pedras e sem captura.
  - CODEX Art. 59 B: **20** lances.
  - As duas preveem a tripla repetição (FMJD 7.2.3, CODEX 59 C).
  - **[Decisão]** Valem as regras da FMJD: 15 lances só de damas e tripla repetição da mesma posição com o mesmo lado a jogar. A FMJD é a fonte das regras do jogo; o CODEX é um regulamento regional de competição.
- **Captura que termina na última linha.** Nenhuma fonte diz isso com todas as letras.
  - **[Decisão]** A pedra cuja captura **termina** na última linha é promovida, conforme a leitura de FMJD 3.6 e 4.16.3. Só não há promoção quando ela passa pela última linha e continua capturando (4.16.2).

## Etapa 1: tabuleiro

- **[Decisão]** Um `pyproject.toml`, que contém só `[tool.pytest.ini_options] pythonpath = ["."]`, faz o pytest encontrar o pacote `damas/`. O comando de teste continua sendo só `pytest`.
- Numeração interna, um detalhe de implementação sem efeito na notação:
  - a casa 1 é `a1`, e a contagem segue da esquerda para a direita e de baixo para cima;
  - linha 1: casas 1–4 = a1, c1, e1, g1; linha 2: casas 5–8 = b2, d2, f2, h2; e assim por diante até a casa 32 = h8;
  - as brancas começam nas casas 1–12 e as pretas nas casas 21–32.
- Peças codificadas como inteiros com sinal:
  - brancas positivas: pedra = 1, dama = 2;
  - pretas negativas: pedra = −1, dama = −2;
  - vazio = 0;
  - o sinal indica a cor, o que simplifica a geração de lances.
- Os vizinhos diagonais de cada casa são pré-calculados uma única vez (`VIZINHOS`).
- Exibição no terminal: `b` = pedra branca, `B` = dama branca, `p` = pedra preta, `P` = dama preta, `.` = casa escura vazia. A linha 8 aparece em cima.
- O FEN é lido e escrito com ordem determinística. Textos inválidos geram erro claro: lado a jogar desconhecido, bloco faltando, casa clara, casa ocupada duas vezes e cor repetida.
- **Testes (`tests/test_board.py`):**
  - posição inicial conferida casa a casa contra a lista oficial (FMJD 8.4);
  - ida e volta entre casa e linha/coluna, e entre casa e nome algébrico, nas 32 casas;
  - casas claras e fora do tabuleiro;
  - vizinhos diagonais;
  - ida e volta do FEN, com damas e com a vez das pretas;
  - FEN inválido.
- **Total: 14 testes passando.**

## Etapa 2: lances simples

- `damas/rules.py`:
  - `Lance` é imutável, com `caminho` (origem, casas de pouso, destino), `capturadas` e `promove`;
  - `lances_simples(pos)` devolve os lances em ordem determinística (pelo caminho).
- `damas/board.py` ganhou duas tabelas pré-calculadas:
  - `RAIOS[casa][direção]`: as casas da diagonal até a borda, usadas pela dama voadora;
  - `linha_promocao(lado)`: a última linha de cada lado.
- **Promoção:** nesta etapa, o lance só **marca** a promoção (`promove=True` quando a pedra para na última linha). A troca da pedra pela dama no tabuleiro fica para "aplicar lance", na Etapa 4, como prevê o plano.
- A notação do lance simples é `c3-d4` (FMJD 8.5.2).
- **[Decisão]** Ainda não foi criada uma função de lances legais. Sem a captura obrigatória e a lei da maioria (Etapa 3), ela devolveria lances ilegais em posições com captura.
- **Testes:**
  - posição inicial com 7 lances para cada lado;
  - pedra isolada, na borda e bloqueada;
  - dama no centro (13 lances), no canto (grande diagonal), bloqueada, cercada e andando para trás;
  - promoção das brancas e das pretas.
- **Total: 31 testes passando. Marco 1 (Etapas 0–2) concluído.**

## Etapa 3: capturas por DFS

- **[Decisão]** A captura é escrita com `:` (FMJD 8.5.3) e **sempre com o caminho completo** (ex.: `c3:e5:c7`). O caminho completo nunca é ambíguo, é o que o visualizador vai desenhar e é simples de testar. A leitura (`encontrar_lance`) aceita `-`, `:` e `x`.
- `damas/rules.py`:
  - `_capturas_da_peca` faz uma DFS a partir de cada peça. A peça sai da origem antes da busca, então pode passar de novo por essa casa;
  - as peças capturadas **continuam no tabuleiro** durante a sequência: bloqueiam o caminho e não podem ser saltadas de novo (golpe turco);
  - a dama procura a primeira peça em cada diagonal e cria um ramo para cada casa livre depois dela;
  - só são registradas as sequências **completas**, aquelas em que não há mais captura a partir do último pouso.
- `analisar_legalidade(pos)` devolve os lances legais e os **motivos de regra**, sempre nesta ordem:
  - `unico_lance`: há exatamente um lance legal;
  - `lei_da_maioria`: capturas menores foram descartadas;
  - `captura_obrigatoria`: há captura, então os lances simples são ilegais.
  - Mais de um motivo pode valer ao mesmo tempo. A explicação da Etapa 12 escolhe qual destacar.
- **Problema: como testar o golpe turco?** Era preciso uma posição em que remover a peça na hora da captura mudasse o resultado.
  - Um script comparou a DFS com uma variante que remove a peça imediatamente, em 200 mil posições aleatórias (semente 1).
  - A primeira posição em que as duas divergiram foi simplificada para `W:WKb8:Bf2,b4,b6,c7`.
  - Nela, uma 4ª captura exigiria pousar em c7, a casa da primeira peça capturada, que ainda está no tabuleiro.
- **[Refeito]** O plano pedia para conferir as regras na fonte oficial da CBD. O texto de regras da CBD não estava acessível, e o CODEX remete as regras do jogo à FMJD (Art. 89). A fonte citada no README passou a ser a FMJD, seção 4.16 para a versão brasileira.
- O README ganhou a seção "Regras implementadas", com a fonte, as regras de captura e a notação.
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

## Etapa 4: partida e agentes

- **[Decisão]** O empate por lances só de damas conta **15 lances de cada lado, ou seja, 30 jogadas**. A FMJD 7.2.5 não diz se são 15 lances de cada lado ou 15 jogadas somadas; em damas, "lance" costuma contar as duas cores juntas.
- **[Decisão]** Só as duas regras de empate escolhidas foram implementadas. As outras regras da FMJD para finais específicos (7.2.4 e 7.2.6 a 7.2.8) ficaram como limitação no README. As duas escolhidas já garantem que toda partida termina.
- **[Decisão]** O teste de robustez usa 500 partidas aleatório × aleatório, com semente fixa 42.
- `damas/game.py`:
  - `fazer_lance` e `desfazer_lance` alteram a própria posição (é o que a busca usa);
  - `aplicar_lance` devolve uma cópia;
  - a classe `Partida` guarda o histórico, a contagem de jogadas só de damas, as repetições e o resultado (`vencedor` e `motivo`);
  - depois de cada lance, as verificações seguem esta ordem: sem peças → sem lances → tripla repetição → 30 jogadas só de damas;
  - a repetição usa como chave as casas e o lado a jogar, e conta também a posição inicial.
- `damas/agents.py`:
  - `AgenteAleatorio`, com semente;
  - `AgenteHumano`, que lê o lance do teclado e pergunta de novo se o lance for ilegal; a entrada e a saída podem ser trocadas, o que permite testá-lo;
  - `jogar_partida`. Toda partida termina: as pedras têm um número finito de lances para a frente, as capturas reduzem o material e a contagem só de damas encerra o resto.
- O README ganhou a subseção "Fim de jogo e empate".
- **Testes (`tests/test_game.py`):** este arquivo não estava listado no plano, mas a Etapa 4 precisava de testes próprios. Cobrem:
  - aplicar e desfazer, captura e promoção;
  - pedra que passa pela última linha e continua pedra;
  - derrota sem peças e sem lances;
  - lance ilegal rejeitado;
  - tripla repetição e as 30 jogadas só de damas;
  - lance de pedra zerando a contagem;
  - desfazer na partida;
  - reprodutibilidade do agente aleatório e o agente humano;
  - robustez com 500 partidas, que confere o resultado e, ao desfazer todos os lances, a volta exata à posição inicial.
- **[Refeito]** A primeira versão do teste das 30 jogadas falhou. A posição tinha pedras que pareciam bloqueadas mas podiam andar, e o ajudante do teste escolhia lances de pedra, que zeram a contagem. Agora o ajudante só escolhe lances de dama, e a posição tem só duas damas.
- **Total: 64 testes passando, em cerca de 3 segundos. Marco 2 (Etapas 3 e 4) concluído.**

## Etapa 5: evaluation functions

- **[Decisão]** Pesos iniciais. O plano só dava o exemplo "dama = 3"; os demais valores são um ponto de partida, a ser comparado no torneio da Etapa 10:
  - material: pedra = 1, dama = 3;
  - avanço: 0.1 × (linhas andadas ÷ 6), somado por pedra;
  - centro: 0.1 por peça em c5, d4, e5 ou f4;
  - proteção da última linha: 0.05 por pedra ainda na linha de origem;
  - mobilidade: 0.02 por lance de diferença;
  - vitória e derrota: ±1000. O ajuste pela distância até o fim fica na busca (Etapa 6).
- Cada componente é a diferença entre o jogador e o adversário, para que uma posição simétrica avalie 0.
- `damas/evaluation.py`:
  - `componentes(pos, jogador, funcao)` devolve as diferenças, sem peso;
  - `avaliar` faz a soma ponderada;
  - `PESOS` é o dicionário único com as três funções: `material`, `posicional` (= material + avanço + centro + última linha) e `mobilidade` (= posicional + mobilidade).
- **[Decisão]** Além dos testes do plano, os testes devem conferir se os pesos fazem sentido **em conjunto, principalmente quando o agente age com eles**.

### O que as medições mostraram
1. **Agente guloso de 1 jogada × aleatório (100 partidas):**
   - material: vence 51, perde 49;
   - posicional: vence 35, perde 65;
   - mobilidade: vence 15, perde 85.
   - O agente que olha só o próprio lance não vê a recaptura: avança peças para o centro e as perde. É o efeito de horizonte, e não um defeito dos pesos.
2. **Agente que olha 2 jogadas (seu lance + a melhor resposta) × aleatório:** vence 100 de 100 com as três funções. Quando a avaliação guia uma busca, mesmo curta, o agente joga com sentido.
3. **Confrontos diretos entre funções, com 2 jogadas e 40 partidas:** resultados dentro do ruído, sem conclusão possível. Por exemplo, posicional 13 × material 18, com 9 empates. Comparar funções fica para a Etapa 10.
4. **Maior variação da parte posicional num único lance simples**, em posições de 100 partidas reais:
   - posicional: 0.12;
   - mobilidade: 0.54.
   - Nos dois casos é menos que uma pedra (1), então o material domina.
5. **Maior |avaliação| observada:** cerca de 13.7. A vitória (1000) fica muito acima.
6. **Problema: a mobilidade premiava entregar peças.**
   - Com a captura obrigatória, quem tem uma captura disponível fica com poucos lances legais. Por isso, oferecer uma peça de graça **aumentava** a mobilidade de quem a oferecia.
   - Exemplo: `W:Wd4,a1,c1:Bf6,g7,b8`. O lance `d4-e5` entrega a pedra (as pretas só têm `f6:d4`) e dava mobilidade +3; o lance seguro `d4-c5` dava 0. Na avaliação, a entrega valia 0.227 e o lance seguro 0.167.
   - Na busca, o material vê a perda logo na jogada seguinte. Numa folha da busca, porém, uma posição com captura pendente ganhava um bônus falso.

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

### Correção da mobilidade
- **[Decisão]** A mobilidade passou a contar só os **lances simples** de cada lado, ignorando a obrigação de captura. Assim ela mede a liberdade das peças e deixa de premiar a entrega.
- **[Refeito]** Mudou `_num_lances` em `evaluation.py`. Novo teste: `test_mobilidade_nao_premia_entregar_peca`, com a posição `W:Wd4,a1,c1:Bf6,g7,b8`.
- **Dúvida levantada: e se entregar for de fato o melhor lance?**
  - A mudança não proíbe a entrega; só tira um bônus estático que a avaliação dava a qualquer entrega.
  - Quem decide se uma entrega vale a pena é a busca: ela joga a captura obrigatória do adversário e o que vem depois, e só então avalia o material.
  - **[Decisão]** Para garantir isso, a Etapa 6 inclui um teste com uma posição em que entregar uma peça é o melhor lance.

## Etapa 6: depth-limited minimax

- `damas/search.py`, com `minimax(raiz, profundidade, funcao)`:
  - os valores são sempre do ponto de vista de quem joga na raiz (MAX);
  - `raiz` pode ser uma `Partida`, e aí o histórico conta para os empates, ou só uma `Posicao`.
- **Fim de jogo, em qualquer nó, inclusive nas folhas e antes do depth limit:**
  - sem lances legais, perde quem joga: o valor é `VITORIA − ply` ou `DERROTA + ply` (vencer cedo vale mais, perder tarde vale mais);
  - tripla repetição e 30 jogadas só de damas valem 0, com as mesmas regras de `game.py`. A busca enxerga empates usando o histórico real da partida.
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
- **Problema: de onde tirar posições com "melhor lance conhecido" sem inventá-las?**
  - Um script gerou posições aleatórias só com pedras (3 ou 4 de cada lado) e selecionou as que tinham um único melhor lance na profundidade 4.
  - Cada uma foi confirmada nas profundidades 6, 8 e 10: o mesmo lance, único, em todas.
  - Captura que ganha material: `W:Wf4,e5,h6:Bg3,b4,d6`. `e5:c7` vale +2 e `f4:h2` vale 0 (na profundidade 8: +3 contra +1).
  - Vitória em 2 lances: `W:Wa3,e3,b4,d4:Bg5,e7,g7` → `e3-f4`, valor `VITORIA − 3`.
  - **Entrega que é o melhor lance:** `W:Wg3,h4,g5,f6:Be3,e7,d8,f8` → `g5-h6`. As pretas só podem capturar (`e7:g5`), e as brancas recuperam com saldo de +1. O segundo melhor lance vale −1 (na profundidade 6, −3). A busca encontra esse lance com as três funções de avaliação.
- **Testes (`tests/test_search.py`):**
  - as três posições acima;
  - derrota sem lances na raiz;
  - fim de jogo antes do depth limit;
  - o lado em desvantagem busca a tripla repetição (com histórico), e sem histórico a repetição não conta;
  - valores de todos os lances da raiz;
  - contagem exata de nós nas profundidades 1 e 2;
  - a busca não altera a partida;
  - o agente minimax é reprodutível com semente e vence o aleatório em 10 de 10.
- **Total: 114 testes passando, em cerca de 8 segundos.**

## Quiescence search: considerada, não aplicada

- **O que é:** uma extensão da busca que, ao chegar ao depth limit, continua enquanto houver captura obrigatória. Assim, a avaliação não é feita no meio de uma troca (efeito de horizonte).
- **Por que foi considerada:**
  - nas medições da Etapa 5, o agente que olhava só o próprio lance perdia peças por não ver a recaptura;
  - com a captura obrigatória, as combinações das damas são justamente sequências de capturas forçadas.
- **[Fora do escopo]** Ficou fora do projeto, a princípio. Está citada no README, em "Limitações e próximos passos", como algo considerado e não aplicado. Os motivos:
  - não está no plano;
  - a Etapa 7 compara alpha-beta e minimax valor por valor, e outra mudança na busca ao mesmo tempo misturaria as duas coisas;
  - o teste da entrega correta (`g5-h6`) já passa sem ela, com profundidade 4.

## Etapa 7: alpha-beta pruning e move ordering

- `alphabeta(raiz, profundidade, funcao, exato_na_raiz=False, ordenar=True)` em `damas/search.py`. É do tipo fail-soft e conta os cutoffs em `cortes`.
- **Move ordering** (`ordenar_lances`): capturas, depois promoções, depois o resto, mantendo a ordem original entre os iguais. O parâmetro `ordenar` permite desligá-la, para medir o ganho na Etapa 11.
- **Tipo de bound de cada lance da raiz** (`ValorRaiz(lance, valor, bound)`):
  - `exact`: valor exato;
  - `upper bound`: o lance é pior que o melhor, e o valor verdadeiro é no máximo o valor guardado;
  - `cut`: o lance não foi buscado.
- **Definições de implementação, sem efeito nas regras:**
  - como a raiz não tem limite superior, a única poda possível nela acontece depois de uma **vitória imediata** (`VITORIA − 1`, o maior valor possível); os lances restantes ficam marcados como `cut`;
  - cada lance da raiz é buscado com alpha = melhor − 1e-9, para que os lances empatados com o melhor também saiam `exact` e o sorteio entre empatados do torneio continue possível.
- `exato_na_raiz=True` busca cada lance da raiz com janela completa e sem poda na raiz. Todos os lances saem `exact`, com os mesmos valores do minimax.
- **`AgenteMinimax`:**
  - passou a usar o alpha-beta por padrão, com o parâmetro `algoritmo` (`"alphabeta"` ou `"minimax"`);
  - o desempate segue a ordem do caminho, para que os dois algoritmos escolham o mesmo lance.
- **Medições na posição inicial (função posicional):**

| Profundidade | Minimax: nós expandidos | Minimax: tempo | Alpha-beta: nós expandidos | Alpha-beta: tempo |
|---|---|---|---|---|
| 4 | 359 | 0.19 s | 207 | 0.08 s |
| 6 | 9 301 | 4.7 s | 2 187 | 0.66 s |
| 7 | não medido | não medido | 6 179 | 1.3 s |

Os valores foram idênticos em todas as profundidades.

- **Problema: o move ordering do plano quase não ajuda nas damas brasileiras.**
  - Como a captura é obrigatória, se existe captura todos os lances legais são capturas, e se não existe, nenhum é. "Capturas primeiro" nunca reordena nada; só "promoções primeiro" tem efeito.
  - Em posições de 30 partidas aleatórias, na profundidade 4: 60 634 nós expandidos com ordenação e 61 318 sem, cerca de **1%** de ganho.
  - O ganho maior viria da Etapa 8, que ordena pelo melhor lance da iteração anterior.
- **[Refeito]**
  - `exato_na_raiz` também podava a raiz depois de uma vitória imediata. Corrigido: no modo exato não há poda na raiz.
  - O teste "o agente escolhe o mesmo lance com os dois algoritmos" falhou em `W:WKf8:BKc5`, que tem duas vitórias imediatas: o alpha-beta poda a segunda e não a inclui entre os empatados. A regra foi documentada, e o teste passou a aceitar, nesse caso, qualquer lance ótimo.
  - `valores_raiz` deixou de ser uma tupla `(lance, valor)` e passou a ser `ValorRaiz(lance, valor, bound)`. Os testes da Etapa 6 foram adaptados.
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
- **Marco 3 (Etapas 5–7) concluído.**

## Etapa 8: iterative deepening, transposition table, PV e eventos

- **[Decisão]** O Zobrist hashing (`damas/zobrist.py`) usa a semente 42, a mesma dos demais testes. O hash é atualizado de forma incremental a cada lance.
- **Problema: a transposition table e os empates que dependem do histórico.**
  - O valor de uma posição pode depender do caminho até ela: tripla repetição e contagem de jogadas só de damas. Reaproveitar esse valor por outro caminho pode dar um resultado errado.
  - A primeira ideia foi não gravar na tabela as buscas em que um empate por histórico fosse detectado. Na implementação, ficou claro que isso não basta: um valor gravado a partir de um caminho sem repetições pode ser **lido** em outro caminho em que haveria uma tripla repetição mais adiante.
  - **[Decisão]** A tabela (consulta e gravação) só é usada em posições alcançadas por um **lance irreversível**: movimento de pedra ou captura, isto é, com contagem de jogadas só de damas igual a 0. Depois de um lance assim, nenhuma posição anterior pode se repetir e a contagem volta a zero, então o valor não depende do caminho. O teste "mesmo resultado com e sem tabela" fica garantido por construção.
  - Custo: a tabela não ajuda nos trechos só de damas.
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
  - `search_start`, `root_move` (lance, valor, bound e PV), `cutoff`, `depth_done` (nós, cortes, acertos da tabela e tempo) e `best_move`;
  - os eventos usam só tipos de JSON, e os lances vêm em notação algébrica.
- `damas/trace.py`: `Gravador` (callback que acumula os eventos), `gravar` e `carregar`.
- **Medições na posição inicial (função posicional):**

| Profundidade | Alpha-beta direto | Iterative deepening + tabela | Iterative deepening sem tabela |
|---|---|---|---|
| 6 | 2 187 nós, 0.33 s | 1 641 nós, 0.25 s | 3 140 nós |
| 7 | 6 179 nós, 0.85 s | 3 603 nós, 0.52 s | 9 099 nós |
| 8 | 13 027 nós, 1.8 s | 7 631 nós, 1.0 s | 20 224 nós, 2.9 s |

- Os valores foram idênticos nas três versões.
- Sozinho, o iterative deepening gasta mais que o alpha-beta direto, porque refaz as iterações rasas e só reaproveita o melhor lance da raiz.
- Com a tabela, cada posição começa pelo lance que já se mostrou melhor nas iterações anteriores, e o total fica abaixo do alpha-beta direto.
- **Testes:**
  - Zobrist: transposição por ordens diferentes, lado a jogar e hash incremental igual ao calculado do zero;
  - mesmo resultado com e sem tabela: em posições de partidas, em partidas com histórico e num teste de estresse com finais só de damas e posições repetidas no histórico, comparado também com o minimax;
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
  - A primeira amostra de "partidas com histórico" não tinha nenhuma posição repetida no histórico, justamente o caso arriscado para a tabela. Um teste dirigido foi acrescentado, com finais de damas jogados ao acaso.
  - Esse teste levava 16 s com o minimax na profundidade 4; a comparação com o minimax passou para a profundidade 3.
- **Total: 162 testes passando, em cerca de 76 segundos.** As comparações com o minimax sem poda dominam o tempo.
- **[Decisão, para a Etapa 9 em diante]** Os scripts e o agente do torneio usam o iterative deepening com tabela, sempre com profundidade fixa e sem limite de tempo nos experimentos. Dá o mesmo valor e é cerca de 2× mais rápido na profundidade 8. O alpha-beta direto e o minimax continuam disponíveis por parâmetro, para as comparações da Etapa 11.

## Etapa 9: scripts de uso

- **[Decisão]** O `AgenteMinimax` passou a usar por padrão o iterative deepening com transposition table até a profundidade fixa (`algoritmo="id"`). O alpha-beta direto (`"alphabeta"`) e o minimax (`"minimax"`) continuam disponíveis. Os três escolhem o mesmo lance, exceto quando há mais de uma vitória imediata; o teste do agente passou a cobrir também o `"id"`.
- `scripts/play.py`: humano × agente no terminal.
  - Opções: `--profundidade` (padrão 6), `--avaliacao` (padrão `posicional`), `--cor` do humano (padrão `brancas`), `--posicao` em FEN e `--semente` para o desempate.
  - A cada lance, o agente mostra o valor, os nós expandidos e o tempo. No fim, aparecem o resultado e o motivo.
- `scripts/analyze.py`: recebe uma posição em FEN e imprime o melhor lance, o valor (do ponto de vista de quem joga), a principal variation, a profundidade, os nodes expanded e o tempo.
  - `--trace <arquivo>` salva os eventos da busca em JSON.
  - Uma posição inválida gera uma mensagem de erro clara.
  - O `--explicar` entra na Etapa 12, quando a explicação existir.
- Vitória e derrota aparecem como "vitória em N jogadas" ou "derrota em N jogadas", em vez do valor bruto (ex.: 997).
- **Problema: `python scripts/play.py` não encontrava o pacote `damas`.** Executado assim, o Python só coloca a pasta `scripts/` no caminho de importação.
  - **[Decisão]** Um módulo comum, `scripts/_comum.py`, acrescenta a raiz do projeto ao caminho, e os comandos do README ficam exatamente como no plano. Um teste roda o `analyze.py` pela linha de comando para garantir isso.
- **[Decisão]** As duas funções `main()` recebem a entrada e a saída como parâmetros, o que permite testá-las sem teclado.
- O README ganhou a seção "Uso": o formato das posições e dos lances, e os comandos de `play.py` e `analyze.py` com as opções.
- **Testes (`tests/test_scripts.py`):**
  - `analyze.py`: imprime melhor lance, valor, PV, nós e tempo; salva o trace; recusa posição inválida; trata a posição sem lances; roda pela linha de comando;
  - `play.py`: o humano vence (com uma tentativa ilegal antes); o agente joga com as brancas quando o humano escolhe as pretas; recusa uma avaliação desconhecida.
- **[Refeito]** Dois testes da primeira versão estavam mal escritos: um tinha uma expressão confusa na entrada simulada, e o outro dependia de um empate incerto. Foram reescritos com entradas determinísticas.
- **Total: 170 testes passando, em cerca de 76 segundos. Marco 4 (Etapas 8 e 9) concluído.**

## Etapa 10: torneio

- **Configurações:** profundidades 2, 4 e 6 × as três evaluation functions = 9 configurações, todos contra todos (36 confrontos). Uma configuração não joga contra ela mesma, porque isso não entra na matriz de confronto.
- **Problema: com agentes determinísticos, as partidas de um confronto seriam quase iguais.** A variedade viria só dos desempates sorteados.
  - **[Decisão]** As aberturas são os 2 primeiros meio-lances (um lance das brancas e a resposta das pretas). Da posição inicial saem exatamente **49 aberturas**.
  - **[Decisão]** Inicialmente, o plano de 20 partidas por confronto cobriria só 10 das 49 aberturas. Como a variedade das partidas é um dado importante, o torneio joga **todas as 49 aberturas**, cada uma duas vezes por confronto, com as cores trocadas. São 98 partidas por confronto e **3 528 no total**. Todos os confrontos usam as mesmas aberturas, o que deixa a comparação mais justa que um sorteio.
  - Cada configuração joga metade das partidas com as brancas e metade com as pretas, como pede o plano ("alternar quem começa").
- **Semente fixa (42):** define a semente de desempate de cada agente em cada partida. Uma mesma partida, jogada de novo, sai idêntica (há teste para isso).
- **Profundidade fixa, nunca limite de tempo.** Os agentes usam iterative deepening com transposition table até a profundidade da configuração.
- **Estimativa de custo,** medida antes, numa partida em cada profundidade: 0.7 s na profundidade 2, 7.7 s na 4 e 20.5 s na 6. Jogadas uma de cada vez, as 3 528 partidas levariam cerca de 10 h.
  - **[Decisão]** As partidas rodam **em paralelo** (12 processos numa máquina de 16 núcleos). Cada partida é independente e tem semente própria, então os resultados e as contagens de nós não mudam. **O tempo medido por lance fica inflado pela concorrência**; por isso a análise se apoia nos nós, que não dependem da máquina. Com `--processos 1`, os tempos saem sem essa interferência.
  - As partidas mais caras (com maior profundidade) entram primeiro na fila, para equilibrar a carga entre os processos.
- **Retomável:** cada partida é gravada assim que termina. Ao rodar de novo, as partidas já gravadas são puladas, e os lances de uma partida interrompida antes do registro são descartados.
- **Saídas:**
  - `results/partidas.csv`: configurações das brancas e das pretas, abertura, sementes, vencedor (cor e configuração), motivo do fim e número de jogadas;
  - `results/lances.csv`: um lance por linha, com configuração, lance, valor, número de lances legais, nós visitados e expandidos, cortes, acertos da tabela, fator de ramificação efetivo e tempo.
- **[Decisão] Fator de ramificação:** são gravadas duas medidas.
  - `lances_legais`: o fator real da posição, usado no gráfico "ao longo da partida" da Etapa 11;
  - `fator_efetivo` = nós visitados^(1/profundidade): mostra quanto a poda reduziu a árvore.
- **[Decisão] Comparações entre algoritmos** (minimax × alpha-beta, ganho do move ordering e da tabela): ficam num script separado, que roda todos os algoritmos nas **mesmas posições, na mesma profundidade e com a mesma avaliação**. As posições saem das partidas do torneio, numa amostra separada por fase da partida (abertura, meio-jogo e final com damas). Como todos os algoritmos dão o mesmo valor (garantido pelos testes), a comparação mede a diferença real entre eles, que é de custo.
- **[Decisão] Fases da partida,** usadas na comparação entre algoritmos e, mais adiante, na Etapa 21:
  - **abertura:** até a jogada 20 (10 lances de cada lado) e sem nenhuma dama no tabuleiro;
  - **final com damas:** pelo menos uma dama no tabuleiro;
  - **meio-jogo:** todo o resto.
  - A presença de dama define o final porque a dama voadora muda a natureza da busca: aumenta muito o número de lances possíveis.
- **Testes (`tests/test_tournament.py`):**
  - 49 aberturas distintas;
  - o plano completo joga cada abertura com as duas cores e não tem autoconfronto (3 528 partidas);
  - plano reduzido reprodutível;
  - uma partida jogada de ponta a ponta;
  - a mesma partida sai idêntica (exceto o tempo);
  - os CSVs são gravados e a retomada não repete partidas;
  - a retomada descarta lances de uma partida incompleta.
- **Total: 178 testes passando, em cerca de 75 segundos.**
- O torneio completo foi executado com `python scripts/tournament.py --semente 42`.

### Dimensionamento da comparação entre algoritmos

- **Medição prévia:** 3 posições por fase, tiradas das primeiras partidas do torneio, avaliação posicional. O torneio rodava ao mesmo tempo, então os tempos saíram um pouco inflados.

**Profundidade 6:**

| Fase | Minimax | Alpha-beta sem ordenação | Alpha-beta com ordenação | ID sem tabela | ID com tabela |
|---|---|---|---|---|---|
| Abertura | 2.23 s, 2 996 nós | 0.27 s, 669 | 0.27 s, 669 | 0.42 s, 949 | 0.16 s, 373 |
| Meio-jogo | 2.32 s, 5 238 | 0.22 s, 1 088 | 0.30 s, 1 088 | 0.34 s, 1 362 | 0.15 s, 783 |
| Final com damas | 9.05 s, 22 111 | 1.03 s, 4 604 | 1.20 s, 4 579 | 1.12 s, 5 788 | 0.94 s, 5 148 |

- Somando todos os algoritmos e as profundidades 2, 4 e 6, uma posição custa cerca de 3.6 s na abertura, 3.5 s no meio-jogo e 14 s no final. Com 300 posições por fase, isso dá cerca de 1h45 num único processo ou cerca de 10 min em 12 processos.
- **[Decisão]** **300 posições por fase** (900 no total), rodando em paralelo depois do fim do torneio. A amostra é grande o bastante para que poucas posições atípicas não distorçam as médias.
- **Primeiros sinais** (ainda com 3 posições por fase):
  - a ordenação de lances não muda o número de nós na abertura nem no meio-jogo, confirmando o achado da Etapa 7;
  - no final com damas, a transposition table quase não ajuda, que é o custo esperado de usá-la só depois de lances irreversíveis.
- `scripts/compare_search.py`:
  - extrai as posições **distintas** das partidas do torneio, separa por fase e sorteia o mesmo número por fase (semente 42);
  - roda os cinco algoritmos em cada posição e profundidade: minimax, alpha-beta sem e com ordenação, ID sem e com tabela;
  - grava `results/buscas.csv`;
  - cada busca tem um limite de 300 s; quando ele estoura, a linha fica marcada como `estourou`, em vez de travar a execução;
  - é retomável.
- `damas/game.py` ganhou `fase(pos, jogadas)`, com a definição das fases, para ser reaproveitada na Etapa 21.
- **Testes (`tests/test_compare_search.py`):**
  - definição das fases;
  - posições distintas por fase;
  - amostra reprodutível e erro quando faltam posições;
  - todos os algoritmos dão o mesmo valor, e o alpha-beta nunca expande mais nós que o minimax;
  - registro de estouro do limite de tempo;
  - o CSV é gravado e a retomada não repete medições.

## Etapa 12: explicação do lance

A Etapa 11 (análise exploratória) depende dos dados do torneio, que ainda estava rodando. Por isso a Etapa 12 foi feita antes dela.

- `damas/explain.py`: `explicar(raiz, resultado)` devolve uma `Explicacao` estruturada:
  - frase principal;
  - motivo de regra;
  - principal variation;
  - segundo melhor lance e margem, com a indicação "pelo menos" quando o segundo só tem um bound;
  - tabela de componentes do melhor × segundo melhor;
  - eventos da PV.
  - O método `texto()` formata tudo para o terminal. A mesma estrutura vai servir ao visualizador.
- **Problema: o plano dá prioridade aos casos de regra, mas não diz a ordem entre eles.** Com duas capturas de tamanhos diferentes, o lance legal é único **por causa** da lei da maioria; dizer só "único lance legal" esconderia a razão real.
  - **[Decisão]** Ordem de prioridade: lei da maioria > captura obrigatória > único lance legal. Quando o lance também é o único legal por causa de uma regra de captura, isso entra como complemento ("É o único lance legal.").
- **Componentes:**
  - são calculados na folha da principal variation do melhor lance e do segundo melhor;
  - a frase principal vem do componente com a maior diferença **ponderada** (peso × diferença), a partir de modelos fixos ("Ganha material…", "Avança as pedras rumo à promoção…", "Ocupa o centro…", "Preserva a defesa da última linha…", "Deixa as peças com mais liberdade…").
- **Casos especiais:**
  - **vitória forçada:** "Leva a uma vitória forçada em N jogadas";
  - **derrota inevitável:** "este adia a derrota o máximo possível";
  - **empate de valor com o segundo:** a explicação diz isso com honestidade ("Tem o mesmo valor que X; foi escolhido pela ordem de busca"), em vez de inventar uma vantagem.
- **Segundo melhor lance:** o de maior valor entre os demais, ignorando os podados. Quando ele só tem um upper bound, o valor verdadeiro dele é no máximo o guardado, então a margem é "pelo menos X".
- **Eventos da PV:** capturas de cada lado (ou troca, quando os dois capturam), promoções, vitória ou derrota forçada.
- `scripts/analyze.py --explicar` imprime a explicação. O README ganhou a seção "Como a explicação é gerada".
- **Exemplo**, na posição da entrega (`W:Wg3,h4,g5,f6:Be3,e7,d8,f8`, profundidade 4): "Ganha material: ao fim da variante principal, fica com 2 ponto(s) de material a mais (pedra = 1, dama = 3) do que com g3-f4. Vale pelo menos 1.97 a mais que g3-f4. Na variante principal: há troca de peças (você captura 2, o adversário captura 1)."
- **Testes (`tests/test_explain.py`):**
  - os do plano: único lance legal, captura obrigatória, lei da maioria, lance que ganha uma peça fala de material (com as três funções), mesma entrada gera sempre a mesma explicação;
  - tabela calculada nas folhas das PVs;
  - "pelo menos" quando o segundo é bound, e margem exata com `exato_na_raiz`;
  - vitória forçada;
  - empate de valor;
  - promoção na PV;
  - posição sem lances;
  - formato do texto;
  - `analyze.py --explicar`.
- **[Refeito]** O teste do "pelo menos" usava o alpha-beta direto, no qual o segundo lance é buscado antes do melhor e sai exato. Passou a usar o iterative deepening, no qual o melhor da iteração anterior vem primeiro e o segundo fica só com um bound.
- **Total: 200 testes passando.** A suíte levou 3m20s porque o torneio rodava ao mesmo tempo.

## Etapa 13: visualizador

- **Estrutura** (`viewer/`): `__main__.py` (modos e laço principal), `render_board.py` (tabuleiro, peças e setas), `render_panel.py` (painel) e `controls.py` (teclado), como no plano.
- **[Decisão]** Um arquivo a mais, `viewer/state.py`.
  - Ele transforma a lista de eventos no estado da tela (posição, candidatos, melhor lance, métricas, explicação), sem usar pygame. Assim pode ser testado diretamente.
  - A `LinhaDoTempo` guarda os eventos e o estado depois de cada um. Os três modos viram "uma lista de eventos sendo percorrida", e por isso ←/→ funcionam em todos.
- **[Decisão]** Dois eventos próprios do visualizador, além dos cinco da busca: `lance_jogado` (a peça anda e a explicação fica congelada) e `fim_de_partida`. Os eventos da busca não mudaram.
- **[Decisão]** No replay, a explicação é **recalculada a partir do próprio trace** (posição, lances da raiz, bounds e PVs), sem rodar a busca. Um teste garante que ela é idêntica à explicação gerada direto da busca.
- **Modos:**
  - **partida:** a busca roda numa thread e entrega os eventos por uma fila. A cada `depth_done`, as setas e o painel mudam. No `lance_jogado`, a peça anda salto por salto, e as peças capturadas só somem no fim do lance (golpe turco);
  - **analise:** busca com `exato_na_raiz=True`, tela parada no fim;
  - **replay:** carrega um trace JSON.
  - `--gravar` salva os eventos exibidos como trace em qualquer modo.
- **Setas:**
  - o melhor lance em verde e mais grosso; os outros em cinza; os podados tracejados;
  - etiqueta com o valor, `≤ valor` ou `cut`;
  - as peças capturadas pelo melhor lance têm destaque em vermelho;
  - a tecla P mostra a PV em setas numeradas;
  - a cor azul fica reservada para um "lance externo" (Etapa 21).
- **Painel:**
  - melhor lance, lado a jogar e valor;
  - métricas: depth, nodes expanded, % de cutoffs (cortes ÷ nós expandidos) e tempo;
  - motivo de regra numa faixa em destaque;
  - "Por que este lance", tabela de componentes e PV;
  - linha de controles.
- `formatar_valor` passou de `scripts/_comum.py` para `damas/search.py`, porque agora é usado pelos scripts e pelo visualizador.
- `traces/exemplo.json` foi gerado pelo produtor do modo partida: 12 lances, profundidade 4, avaliação posicional, semente 42. São 308 eventos e 86 KB. Uma partida inteira daria alguns megabytes.
- `scripts/make_gif.py` monta `docs/demo.gif` a partir dos frames salvos com a tecla S (Pillow).
- **Verificação visual:** capturas de tela geradas sem janela (SDL dummy), no modo análise e num replay com captura e PV ligada. As cores das casas foram conferidas pixel a pixel: `a1` é escura e `h1` é clara, conforme FMJD 2.1.4.
- **[Refeito]** Na primeira tela, a linha de ajuda do painel saía cortada à direita. Foi dividida em duas linhas.
- **Testes (`tests/test_viewer.py`):**
  - casa → pixel, sem abrir janela;
  - interpolação do caminho e etiquetas;
  - setas atualizadas a cada `depth_done`;
  - explicação do trace igual à da busca;
  - voltar um evento;
  - trace de exemplo com 12 lances e explicações congeladas;
  - o visualizador abre e fecha em modo replay com `SDL_VIDEODRIVER=dummy`;
  - modo análise com valores exatos e trace gravado;
  - modo partida ao vivo;
  - `make_gif` com e sem frames.

## Etapa 11: análise exploratória

### Execução do torneio
- As 3 528 partidas terminaram em 77.7 minutos, com 12 processos.
- **Integridade conferida:** as partidas batem exatamente com o plano, sem repetição, e o número de lances de cada partida confere com o `lances.csv`.
- **Resultados:** brancas 1 522, pretas 1 536, empates 470.
- **Motivos de fim:** sem peças 2 506, sem lances 552, 15 lances só de damas 417, tripla repetição 53.
- O `results/lances.csv` ficou com 37 MB.

### Comparação de buscas
- 300 posições por fase, profundidades 2, 4 e 6, cinco algoritmos: 13 500 medições em 14 minutos, nenhuma estourou o limite de tempo.

### Problema: a transposition table trazia informação de além do depth limit
- A comparação mostrou que, em **2 das 2 700 medições** (posição × profundidade), todas no final com damas, o iterative deepening com tabela **não deu o mesmo valor** que o minimax:
  - `W:WKe1:BKc1,Kd4,g5,Kf6,Ke7`, profundidade 6: −992 (uma derrota em 8 jogadas) com a tabela, contra −10.47 no minimax;
  - `B:Wa3,c3,Kf6:BKa5,h6`, profundidade 6: −0.067 com a tabela, contra −0.083 no minimax.
- **Causa:** a tabela aceitava uma entrada gravada com profundidade restante **maior ou igual** à necessária. Quando a mesma posição reaparecia mais fundo na árvore (transposição), a entrada trazia o resultado de uma busca mais profunda, que enxergava além do limite. É um efeito conhecido das tabelas de transposição. Ele quebra o princípio do projeto de que todos os algoritmos dão o mesmo valor na mesma profundidade.
- **Por que os testes não pegaram:** as amostras dos testes não tinham transposições desse tipo. Elas são raras e aparecem em finais com damas, que têm muitos caminhos para a mesma posição.
- **[Refeito]**
  - a tabela só reaproveita valores de entradas com profundidade restante **exatamente igual**;
  - a entrada mais recente sempre substitui a anterior;
  - o melhor lance guardado continua servindo para ordenar os lances, em qualquer profundidade.
  - Na posição inicial, o desempenho não mudou (1 641 nós na profundidade 6 e 7 631 na 8, como antes).
- As duas posições viraram testes de regressão (`test_tt_nao_traz_informacao_de_alem_da_profundidade`). **Total: 214 testes passando.**
- **Consequência:** o torneio foi jogado com a versão antiga da tabela, e as posições da comparação vieram dele. Em casos raros de final com damas, os agentes podem ter decidido com informação além da profundidade nominal.
- **[Decisão]** O torneio e a comparação foram refeitos com a tabela corrigida. Os resultados antigos foram descartados.

### Nova execução, com a tabela corrigida
- **Torneio:** 3 528 partidas em 73.4 minutos, sem repetição; o número de lances de cada partida confere com o `lances.csv`.
  - **Resultados:** brancas 1 522, pretas 1 535, empates 471.
  - **Motivos de fim:** sem peças 2 500, sem lances 557, 15 lances só de damas 417, tripla repetição 54.
  - Comparadas com a execução antiga, **63 partidas mudaram** (número de lances ou resultado), e o vencedor mudou em 15. Todas têm pelo menos um agente de profundidade 6; nenhuma partida só entre profundidades 2 e 4 mudou.
- **Comparação:** 13 500 medições em 13 minutos, nenhuma estourou o limite de tempo. Em **todas as 2 700** combinações de posição e profundidade, os cinco algoritmos deram o mesmo valor.
- **Nós expandidos em média, profundidade 6:**

| Fase | Minimax | Alpha-beta sem ordenação | Alpha-beta | ID sem tabela | ID com tabela |
|---|---|---|---|---|---|
| Abertura | 7 509 | 1 528 | 1 527 | 1 861 | 1 000 |
| Meio-jogo | 3 756 | 834 | 822 | 999 | 598 |
| Final com damas | 30 828 | 3 624 | 3 487 | 4 210 | 3 751 |

- No final com damas, o iterative deepening com tabela gasta mais que o alpha-beta direto. A tabela só é usada depois de lances irreversíveis, e nos trechos só de damas ela quase não ajuda, enquanto as iterações rasas continuam custando.
- Os dados ficam em `results/` também comprimidos (`partidas.csv.gz`, `lances.csv.gz`, `buscas.csv.gz`), que o pandas lê diretamente; o `lances.csv` cai de 37 MB para cerca de 8 MB.

### Notebook de análise
- `analysis/analise_resultados.ipynb` lê os dados de `results/*.csv.gz` e salva os gráficos em `docs/img/`.
- **Matriz de confronto:** percentual de vitórias de cada configuração contra cada adversária, em 98 partidas.
  - Quem busca 2 níveis a mais vence 87% das partidas (4 contra 2) e 72% (6 contra 4).
  - Na profundidade 6, `posicional` e `mobilidade` fazem 70% e 71% dos pontos contra `material`.
- **[Decisão]** As comparações entre avaliações trazem intervalos de 95% por bootstrap, sorteando **aberturas** e não partidas, porque as duas partidas de uma abertura compartilham o começo. Com isso, a vantagem da mobilidade sobre a posicional só fica demonstrada na profundidade 4.
- **Branching factor:** a média sobe bastante depois da jogada 60, mas a essa altura restam só as partidas longas.
  - Para saber se a subida era só esse efeito, a média foi refeita apenas com as 511 partidas de 100 jogadas ou mais. A subida continua lá: de 5.7 lances (jogadas 41 a 60) para 11.6 (81 a 100).
- **Problema: a média escondia o comportamento da tabela no meio-jogo.**
  - Pelo total de nós, o iterative deepening com tabela gasta menos que o alpha-beta direto no meio-jogo (1.37 vez menos). Na posição típica acontece o contrário: a mediana é 0.88, ou seja, ele gasta mais. O ganho vem de poucas posições muito caras.
  - **[Decisão]** Os ganhos aparecem sempre nas duas medidas, total e mediana.
- **Move ordering:** ganho total de 0% a 4% na profundidade 6, o que confirma em 900 posições o achado da Etapa 7.
- Os tempos não entram nas conclusões, porque foram medidos com 12 processos em paralelo.

### GIF de demonstração
- **[Decisão]** O `docs/demo.gif` é gerado por um comando, a partir do `traces/exemplo.json`, sem abrir janela: `python scripts/make_gif.py --trace traces/exemplo.json --saida docs/demo.gif`. Assim qualquer pessoa consegue refazê-lo. A montagem a partir dos frames salvos com a tecla S continua disponível.
- O desenho de um quadro saiu do laço principal do visualizador para uma função própria, `desenhar_quadro`, usada pelos dois. O GIF mostra exatamente a mesma tela.
- **[Refeito]** Na primeira versão, o verde da seta do melhor lance e o vermelho das peças capturadas viraram cinza e marrom: ocupam poucos pixels e sumiram na redução de cores do formato GIF. As cores do visualizador passaram a entrar sempre na paleta, e um teste confere o verde.
- O GIF tem 108 quadros, 58 segundos e 0.7 MB.
- **Total: 215 testes passando. Marco 5 (Etapas 10 e 11) concluído.**

## Etapa 14: README e CI

- **README reescrito** na ordem do plano: GIF no topo, descrição, resultados com os três gráficos principais, instalação, comandos de uso, regras, algoritmos, explicação e limitações.
  - **[Decisão]** Os resultados vêm logo depois da descrição, antes da instalação, para que quem abre o projeto veja primeiro o que ele mostra.
  - O link de um vídeo de demonstração ficou de fora: o plano só o pede se houver exigência de um curso.
- **[Refeito]** O `docs/demo.gif` foi encurtado dos 12 lances do trace para os 6 primeiros: de 58 para 29 segundos, e de 0.7 para 0.4 MB. Um minuto era longo demais para o topo de um README, e os 6 lances já mostram capturas e explicações.
- **CI (`.github/workflows/tests.yml`):** a cada push, instala o `requirements.txt` no Python 3.12 e roda o `pytest` com `SDL_VIDEODRIVER=dummy`. A primeira execução passou, em 2 minutos e meio, e o selo de status entrou no topo do README.
- **Problema: num projeto recém-baixado, o `compare_search.py` não achava os dados.** Ele lê os CSVs sem compressão, e só os comprimidos acompanham o projeto. O README passou a explicar como descomprimir, com `python -m gzip`, que funciona em qualquer sistema.
- O README traz também uma versão curta do torneio, que termina em segundos, para testar o comando sem esperar mais de uma hora.
- **Verificação:** os arquivos do projeto foram copiados para uma pasta limpa, com um ambiente virtual novo.
  - Os 215 testes passaram.
  - Rodaram sem erro: `analyze.py`, o visualizador (replay e análise, sem tela), o torneio curto, o notebook, o GIF e a comparação, esta com uma amostra pequena.
  - O GIF e os cinco gráficos saíram idênticos, byte a byte, aos do projeto.

## Etapa 15: teste de reconstrução

- O projeto foi baixado do repositório publicado para uma pasta nova, e os comandos do README foram seguidos sem conhecimento prévio.
- **Reprodutibilidade:** 60 partidas publicadas do torneio foram jogadas de novo com as mesmas sementes. Os 4 342 lances saíram idênticos, com os mesmos valores e contagens de nós.
- **Comparação de algoritmos refeita por inteiro:** as 13 500 medições deram os mesmos valores, lances e contagens de nós. Só os tempos mudam.
- **Gráficos e GIF:** refeitos no projeto baixado, saíram idênticos aos publicados, inclusive a partir da comparação nova.
- O torneio completo não foi repetido, por levar mais de uma hora; a versão curta e as 60 partidas conferidas cobrem o comando e os resultados.
- O visualizador abriu numa janela de verdade nos modos partida, análise, replay e jogar.
- **Problemas encontrados no README:**
  - não dizia como sair do jogo no terminal (`Ctrl+C`);
  - sem ativar o ambiente virtual, o comando `python` não é encontrado. O README passou a lembrar de ativá-lo a cada novo terminal e mostra os erros que aparecem quando isso é esquecido.

### Modo jogar (acréscimo ao plano)
- **Problema:** ao jogar contra o agente no terminal, o autor achou a experiência ruim: o tabuleiro em letras é difícil de ler, e cada lance precisa ser digitado.
- **[Decisão]** O visualizador ganhou um quarto modo, `python -m viewer jogar`, com o mesmo tabuleiro do replay e as peças movidas com o mouse, por clique ou arraste. O `play.py` continua disponível para quem quiser jogar no terminal.
- **Estrutura:** `viewer/jogo.py` tem as regras de interação, sem pygame, e pode ser testado sem tela; `viewer/jogar.py` trata o mouse e desenha.
- **Ajuda ao jogador:** as casas de destino ficam marcadas, as peças que podem capturar ganham contorno, e um lance recusado vem com o motivo (captura obrigatória, lei da maioria ou peça presa). Com as pretas, o tabuleiro gira.
- **Captura múltipla:** pode ser feita casa a casa ou direto à casa final. Se houver mais de um caminho até ela, o jogo pede para passar pelas casas uma a uma. As peças capturadas só saem no fim (golpe turco).
- **[Decisão]** Neste modo, o agente tem um limite de 5 segundos por lance e sorteia entre os lances de mesmo valor. Aqui a fluidez e a variedade valem mais que a reprodutibilidade; os experimentos continuam só com profundidade e semente fixas.
- **[Refeito]** Depois de jogar na primeira versão, o autor sentiu falta de duas coisas:
  - **saber o que muda entre os níveis:** passar o mouse sobre um nível mostra quantas jogadas ele enxerga e o resultado no torneio. O nível Expert (profundidade 8) não jogou o torneio, e a dica diz isso;
  - **ver o agente pensando:** as setas e o painel do replay passaram a aparecer também aqui, uma profundidade por vez, antes de a peça andar. Setas e análise podem ser desligadas em separado.
- **[Refeito]** Todo o painel ficava sob o título "Sua vez", inclusive as métricas e a explicação do agente, e parecia que tudo era sobre o jogador. Foi dividido em duas seções: "Sua vez", com a orientação e a contagem de peças, e "Ação do agente", com o lance e a análise dele. Uma faixa verde marca de quem é a vez.
- As explicações tratavam por "você" quem faz o lance. No modo jogar, quem lê é o adversário do agente, então o texto é ajustado: "o agente captura 1, você captura 2".
- **Testes (`tests/test_jogar.py`):** 23, entre eles uma partida inteira jogada com eventos de mouse. **Total: 238 testes.**

**Marco 7 (Etapas 14 e 15) concluído: Fase 1 completa.**

# Fase 2

## Limite de profundidade para quem joga

- **Problema:** os comandos aceitavam qualquer profundidade. Um valor alto deixava o agente pensando por minutos, e um texto no lugar do número gerava um erro em inglês.
- **[Decisão]** A profundidade vai de 1 a 10 na tela do jogo, no `play.py`, no `analyze.py` e no visualizador. A regra fica num só lugar (`damas/limites.py`) e vale também para a API.
- **Na tela do jogo,** um campo ao lado dos níveis aceita o número digitado. Um valor inválido mostra o motivo, e o campo volta vazio para tentar de novo. Enquanto ele está aberto, as teclas de atalho não agem.
- **Nos comandos,** o programa mostra o erro e pergunta de novo. Sem um terminal para perguntar (um script ou o CI), ele termina com o erro, em vez de ficar esperando para sempre.
- O torneio e a comparação de buscas ficaram fora do limite: lá a profundidade é parte do experimento.

## Etapa 16: motor como serviço

- `api/main.py` tem os endpoints `/legal-moves`, `/analyze`, `/explain` e `/health`; `api/schemas.py`, os formatos de entrada e saída. A documentação em `/docs` é gerada a partir deles.
- **[Decisão] Limites: profundidade 10 e 10 segundos por requisição.** O plano pedia os limites sem dizer os valores. A medição prévia, com 60 posições e 8 buscas ao mesmo tempo, mostrou que na profundidade 8 a mediana fica abaixo de 1 segundo em todas as fases. Na 10, metade dos finais com damas não termina em 10 segundos. Os dois valores mudam por variável de ambiente.
- **[Decisão] O que acontece no limite:**
  - profundidade acima do máximo é recusada com o erro 422. Reduzir em silêncio faria quem chama pensar que recebeu uma análise mais profunda;
  - se o tempo acaba, a resposta traz a última profundidade concluída e avisa com `tempo_esgotado`.
- **[Decisão]** As mensagens de erro foram traduzidas e simplificadas: cada uma traz só o campo e o motivo.
- **[Decisão]** `requirements-api.txt` separado, incluído pelo `requirements.txt`. A imagem do Docker leva só o que a API usa, sem Jupyter nem pygame, e fica com 202 MB, dos quais a maior parte é o próprio Python.
- **[Decisão]** A API não tem autenticação, então o `docker-compose.yml` a abre só para o próprio computador. O processo roda com um usuário sem privilégios, e o `.env` não entra na imagem.
- As buscas rodam em threads: o `/health` respondeu em 0.1 segundo durante uma busca de 10 segundos.
- **[Refeito]** O primeiro teste da lei da maioria falhou porque a posição escolhida tinha duas capturas de duas peças. O motor estava certo; a posição do teste foi trocada.
- **Testes (`tests/test_api.py`):** cada endpoint com posições conhecidas, igualdade com o motor chamado direto, posições e profundidades inválidas, tempo esgotado e limites pelo ambiente.
- O CI ganhou um segundo trabalho, que constrói a imagem, sobe a API e confere uma análise.

## Etapa 17: MCP server

- `mcp_server/server.py` expõe as três operações da API como ferramentas MCP: `legal_moves`, `analyze_position` e `explain_move`. O servidor roda com `python -m mcp_server`.
- **[Decisão]** O transporte é só stdio: o cliente inicia o servidor como um processo e conversa pela entrada e saída padrão. Não abre porta e não precisa de autenticação, como a API, que fica só no próprio computador.
- **[Decisão]** As três operações saíram do `api/main.py` para `api/servico.py`, chamado pela API e pelo MCP server. Assim os dois devolvem o mesmo resultado sem que o MCP precise da API rodando.
- Os formatos de saída são os modelos Pydantic da API, como o plano pede. Os limites também são os mesmos: profundidade até 10, 10 segundos por busca e as mesmas variáveis de ambiente.
- **Descrições para LLMs,** em português: cada ferramenta diz o que faz, explica a notação dos lances (`c3-d4`, `c3:e5:c7`), de que lado é o valor e o que acontece quando o tempo acaba. O servidor também manda instruções gerais, entre elas a de não afirmar um lance, valor ou variante que uma ferramenta não tenha devolvido.
- **[Decisão]** Um pedido inválido volta como erro da ferramenta, com o campo e o motivo em português, as mesmas mensagens da API.
- **[Refeito]** Na primeira versão, o SDK conferia os tipos antes do motor: uma profundidade "abc" voltava com o erro do Pydantic em inglês. Agora o tipo e os limites aparecem no esquema que o modelo lê, mas quem confere os valores são os modelos da API. Só a falta da posição, que o esquema marca como obrigatória, ainda é recusada pelo próprio SDK.
- As ferramentas são marcadas como só leitura, e as buscas rodam em threads, como na API.
- **[Decisão] Clientes documentados no README:**
  - o MCP Inspector, ferramenta oficial do protocolo, para testar o servidor sem LLM;
  - o Claude Code, pelo `.mcp.json` na raiz do projeto. O arquivo entra no repositório porque não leva nenhum caminho da máquina do autor: o caminho do Python vem da pasta do projeto, que o Claude Code informa.
  O Cursor também foi considerado, mas a configuração dele exigiria o caminho completo da máquina e ficaria fora do repositório.
- **Testes (`tests/test_mcp_server.py`):** lista as ferramentas, chama cada uma com posições conhecidas e compara a resposta com a da API, além dos pedidos inválidos, do tempo esgotado e de uma conexão de verdade por stdio.

## Mudança no plano: provedores de LLM

- **Problema:** o plano limitava a Fase 2 à OpenAI. Com isso, o benchmark "LLMs sabem jogar damas?" mediria só os modelos de um provedor.
- **[Decisão]** A regra "só OpenAI" caiu. Os modelos do Claude, pela API da Anthropic, entram no benchmark de posições (Etapa 20) e nas partidas LLM × motor (Etapa 21), na mesma lista de modelos da OpenAI, com o mesmo prompt, as mesmas posições e as mesmas métricas.
- O resto da Fase 2 continua com a OpenAI: o agente treinador (Etapa 18), o juiz dos evals (Etapa 19) e os embeddings do RAG (Etapa 22).
- Os testes automáticos continuam sem chave e sem custo, com LLM simulado, para os dois provedores.
- A chave da Anthropic segue a mesma regra da chave da OpenAI: fica no `.env`, fora do repositório, e o `.env.example` traz só o nome da variável.

## O plano inicial no repositório

- O plano que guiou o projeto desde o começo passou a fazer parte dele, sem nenhuma alteração, em `docs/plano_projeto_damas_inicial.md`.
- **[Decisão]** As mudanças continuam registradas só neste diário. No fim do projeto, `docs/plano_projeto_damas_final.md` vai trazer o plano inicial com todas as mudanças aplicadas. Com os dois planos e este diário, dá para seguir o caminho da ideia original até o resultado.
