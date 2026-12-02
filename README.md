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
python scripts/analyze.py --posicao "W:Wa3,e3,b4,d4:Bg5,e7,g7" --profundidade 8 --trace traces/minha_posicao.json
```

Imprime o melhor lance, o valor, a principal variation, os nodes expanded e o tempo. Com `--trace`, salva em JSON os eventos da busca. A busca usa iterative deepening com transposition table, na profundidade pedida.

## Limitações e próximos passos

- **Quiescence search (considerada, mas não aplicada a princípio).** A busca para no depth limit mesmo quando há uma captura obrigatória pendente. Assim, uma folha pode ser avaliada no meio de uma troca, antes de a peça ser recapturada (efeito de horizonte). A quiescence search prolongaria a busca enquanto houver captura obrigatória. Ela ficou de fora para manter o escopo do plano e para que a comparação entre minimax e alpha-beta não se misture com outra mudança na busca.
