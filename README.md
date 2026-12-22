# Ligue-4: Busca Competitiva com Minimax, Alfa-Beta e Iterative Deepening

Agente de IA para jogar **Ligue-4 (Connect Four)** em tabuleiro 6×7, desenvolvido no Trabalho Prático 1 da disciplina **DCC642 – Introdução à Inteligência Artificial** (UFMG, 2026/2).

> 📄 **Relatório completo** (formato AAAI, com experimentos): [`docs/relatorio.pdf`](docs/relatorio.pdf)

## O agente

A implementação está em [`src/search.py`](src/search.py) e evolui em três etapas, cada uma em função separada para permitir os experimentos comparativos:

1. **Minimax** com profundidade limitada (`choose_move_minimax`)
2. **Poda alfa-beta** (`choose_move_alphabeta`) — mesma decisão, muito menos nós
3. **Iterative Deepening** com limite de tempo (`choose_move`, agente final) — aprofunda de 1 em 1 até o prazo, descartando a iteração incompleta e mantendo a melhor jogada da última iteração concluída

### Heurística

Avaliação por **janelas** de 4 casas consecutivas (69 no tabuleiro 6×7: 24 horizontais, 21 verticais, 24 diagonais). Cada janela ocupada só pelo agente soma `+10^n` (n = peças na janela); só pelo oponente, `-10^n`; janelas mistas ou vazias valem 0. A função é simétrica, limitada (`|h| ≤ 69·10³ < 10⁶`, nunca supera uma vitória real) e favorece o centro implicitamente, pois as casas centrais pertencem a mais janelas.

### Decisões de projeto

- **Ordenação centro-primeiro** `[3, 2, 4, 1, 5, 0, 6]`: aumenta os cortes da poda e serve de desempate
- **Prazo interno de 85%** de `max_time_ms`, com exceção `TempoEsgotado` verificada a cada nó — margem para o overhead do servidor, sem estourar o limite rígido
- **Parada antecipada** ao encontrar vitória/derrota forçada (±10⁶)

## Resultados

Protocolo: 20 jogos por confronto (10 pares com a mesma abertura, invertendo quem começa), semente 42.

**Minimax vs. aleatório** — 20/20 vitórias em todas as profundidades; o custo cresce ~6,7× em nós por nível (55 → 366 → 2.449 → 16.418).

**Alfa-beta vs. Minimax** (mesma profundidade, mesma decisão) — redução de nós de 38,9% (prof. 2) a **86,9%** (prof. 5); tempo de 1.199 ms para 144 ms em profundidade 5 (**8,3× mais rápido**). Fator de ramificação efetivo ≈4,2 contra ≈6,3.

**Iterative Deepening vs. alfa-beta fixo (prof. 5)**:

| Limite de tempo | Vitórias do ID | Prof. média atingida | Tempo médio |
|---|---|---|---|
| 1 s | 13/20 (65%) | 6,41 | 598 ms |
| 2 s | 14/20 (70%) | 6,56 | 1.164 ms |

**Contra humano:** 5 partidas, 5 vitórias do agente (profundidade máxima 42, 2 s/jogada).

## Como rodar

```bash
git clone https://github.com/marcelohpos/ligue4-busca-competitiva.git
cd ligue4-busca-competitiva/src
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
python server.py
```

Abra [http://localhost:5001](http://localhost:5001) para jogar humano vs. IA ou assistir IA vs. IA, controlando profundidade e tempo por jogada.

## Estrutura

```
├── src/
│   ├── search.py        # Agente: heurística, Minimax, alfa-beta, iterative deepening
│   ├── server.py        # Servidor Flask (código-base da disciplina)
│   ├── templates/       # Interface web (código-base)
│   └── static/          # p5.js, Bootstrap e assets (código-base)
└── docs/
    └── relatorio.pdf    # Relatório do trabalho (AAAI)
```

## Créditos

O servidor Flask, a interface web e as utilidades de tabuleiro são o **código-base fornecido pela disciplina** (DCC642/UFMG). A implementação do agente de busca (`search.py`: heurística, Minimax, alfa-beta e iterative deepening) e o relatório são de minha autoria. O script de experimentos foi gerado com apoio do Claude, conforme declarado no relatório.

## Autor

**Marcelo Henrique Pereira Oliveira e Silva** — estudante de Ciência de Dados na UFMG
[LinkedIn](https://www.linkedin.com/in/marcelo-henrique-pereira-oliveira-e-silva-192204398) · [GitHub](https://github.com/marcelohpos)
