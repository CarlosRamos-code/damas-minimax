# Motor e Analisador de Damas Brasileiras

> Projeto em construção.

## Requisitos

- Python 3.12+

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

## Uso

As posições são escritas no formato FEN do PDN, com as casas em notação algébrica: o lado a jogar (`W` ou `B`), as casas das brancas e as casas das pretas, com `K` antes das damas. A posição inicial, por exemplo, é `W:Wa1,c1,e1,g1,b2,d2,f2,h2,a3,c3,e3,g3:Bb6,d6,f6,h6,a7,c7,e7,g7,b8,d8,f8,h8`.

Os lances são escritos com o caminho completo: `c3-d4` para um lance simples, `c3:e5:c7` para uma captura (também se aceita `x` no lugar de `:`).

### Jogar contra o agente no terminal

```bash
python scripts/play.py --profundidade 6 --avaliacao posicional
python scripts/play.py --cor pretas --profundidade 4
```

Opções: `--profundidade` (padrão 6), `--avaliacao` (`material`, `posicional` ou `mobilidade`; padrão `posicional`), `--cor` (`brancas` ou `pretas`), `--posicao` (posição inicial em FEN) e `--semente` (desempate entre lances de mesmo valor).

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
python scripts/make_gif.py --trace traces/exemplo.json --saida docs/demo.gif
python scripts/make_gif.py --frames docs/frames --saida docs/demo.gif
```

O `make_gif.py` monta um GIF de duas formas: com `--trace`, desenha o replay de um trace sem abrir janela (é assim que o `docs/demo.gif` é gerado); com `--frames`, usa os quadros salvos com a tecla S.

- **partida:** agente × agente ao vivo. A cada profundidade concluída, as setas e o painel são atualizados. Depois a peça anda, salto por salto nas capturas, e a explicação do lance fica no painel. Opções: `--semente`, `--max-lances`, `--posicao`.
- **analise:** a tela parada numa posição, com o valor exato de todos os lances da raiz.
- **replay:** reproduz um trace JSON salvo, sem rodar a busca. O `traces/exemplo.json` traz os 12 primeiros lances de uma partida (profundidade 4, avaliação posicional, semente 42).
- Em qualquer modo, `--gravar arquivo.json` salva os eventos exibidos como trace.

**Controles:**

| Tecla | Ação |
|---|---|
| Espaço | pausar/continuar |
| → / ← | avançar/voltar um evento |
| + / − | velocidade |
| P | principal variation em setas numeradas |
| S | salvar o frame em `docs/frames/` |
| Esc | sair |

## Análise dos resultados

O notebook `analysis/analise_resultados.ipynb` traz a matriz de confronto, o custo dos algoritmos, o branching factor e as conclusões. Ele lê os dados já prontos de `results/*.csv.gz`, então não é preciso rodar o torneio antes. Para executá-lo de novo e refazer os gráficos de `docs/img/`:

```bash
jupyter nbconvert --to notebook --execute --inplace analysis/analise_resultados.ipynb
```

## Como a explicação é gerada

A explicação é montada por regras, sem LLM: é determinística e testável (`damas/explain.py`).

1. **Regras do jogo, quando se aplicam:** lei da maioria, depois captura obrigatória, depois único lance legal.
2. **Componentes da evaluation function** (material, avanço, centro, última linha, mobilidade): são calculados na folha da principal variation do melhor lance e do segundo melhor. A frase principal vem do componente com a maior diferença ponderada (ex.: "Ganha material…", "Ocupa o centro…").
3. **Eventos da principal variation:** capturas, trocas, promoções, vitória ou derrota forçada.
4. **Margem para o segundo melhor:** "vale 1.10 a mais que c3-d4". Se o segundo lance só tem um limite (por causa da poda), a frase diz "pelo menos".

## Limitações e próximos passos

- **Quiescence search (considerada, mas não aplicada a princípio).** A busca para no depth limit mesmo quando há uma captura obrigatória pendente. Assim, uma folha pode ser avaliada no meio de uma troca, antes de a peça ser recapturada (efeito de horizonte). A quiescence search prolongaria a busca enquanto houver captura obrigatória. Ela ficou de fora para manter o escopo do plano e para que a comparação entre minimax e alpha-beta não se misture com outra mudança na busca.
