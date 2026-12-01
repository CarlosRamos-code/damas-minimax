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
