from typing import List, Tuple, Optional, Dict
import time
import math
import random

ROWS, COLS = 6, 7
EMPTY, P1, P2 = 0, 1, 2

# -----------------------------------------------------------------------------
# Utilidades de tabuleiro (PRONTAS)
# -----------------------------------------------------------------------------
def copy_board(board: List[List[int]]) -> List[List[int]]:
    return [row[:] for row in board]

def valid_moves(board: List[List[int]]) -> List[int]:
    """Retorna as colunas ainda jogáveis (topo vazio)."""
    return [c for c in range(COLS) if board[0][c] == EMPTY]

def make_move(board: List[List[int]], col: int, player: int) -> Optional[List[List[int]]]:
    """Retorna um novo tabuleiro aplicando a gravidade na coluna col; None se inválido."""
    if col < 0 or col >= COLS or board[0][col] != EMPTY:
        return None
    nb = copy_board(board)
    for r in reversed(range(ROWS)):
        if nb[r][col] == EMPTY:
            nb[r][col] = player
            return nb
    return None

def winner(board: List[List[int]]) -> int:
    """0 se ninguém venceu; 1 ou 2 se há 4 em linha."""
    # Horizontais
    for r in range(ROWS):
        for c in range(COLS - 3):
            x = board[r][c]
            if x != EMPTY and x == board[r][c+1] == board[r][c+2] == board[r][c+3]:
                return x
    # Verticais
    for c in range(COLS):
        for r in range(ROWS - 3):
            x = board[r][c]
            if x != EMPTY and x == board[r+1][c] == board[r+2][c] == board[r+3][c]:
                return x
    # Diag ↘
    for r in range(ROWS - 3):
        for c in range(COLS - 3):
            x = board[r][c]
            if x != EMPTY and x == board[r+1][c+1] == board[r+2][c+2] == board[r+3][c+3]:
                return x
    # Diag ↗
    for r in range(3, ROWS):
        for c in range(COLS - 3):
            x = board[r][c]
            if x != EMPTY and x == board[r-1][c+1] == board[r-2][c+2] == board[r-3][c+3]:
                return x
    return 0

def is_full(board: List[List[int]]) -> bool:
    return all(board[0][c] != EMPTY for c in range(COLS))

def terminal(board: List[List[int]]) -> Tuple[bool, int]:
    """(é_terminal, vencedor) com vencedor=0 para empate/indefinido."""
    w = winner(board)
    if w != 0:
        return True, w
    if is_full(board):
        return True, 0
    return False, 0

def other(player: int) -> int:
    return P1 if player == P2 else P2

# -----------------------------------------------------------------------------
# ÚNICO PONTO A SER IMPLEMENTADO PELOS ALUNOS
# -----------------------------------------------------------------------------

# valor de uma vitória (a heurística deve ficar abaixo disso)
WIN_SCORE = 1000000

# métricas da última jogada (nós visitados, profundidade, tempo em ms)
# utilizado pelo script de experimentos
LAST_INFO = {}

class TempoEsgotado(Exception):
    """Lançada dentro da busca quando o prazo acaba (usada pelo Iterative Deepening)."""
    pass

# -----------------------------------------------------------------------------
# Heurística
# -----------------------------------------------------------------------------

# janela = lista de 4 pares (linha, coluna) que formam uma sequência de 4 casas no tabuleiro
janelas = []

# horizontais: 6 linhas x 4 posições iniciais = 24 janelas
for r in range(ROWS):
    for c in range(COLS - 3):
        janelas.append([(r, c + i) for i in range(4)])

# verticais: 7 colunas x 3 posições iniciais = 21 janelas
for c in range(COLS):
    for r in range(ROWS - 3):
        janelas.append([(r + i, c) for i in range(4)])

# diagonais ↘: 3 x 4 = 12 janelas (desce uma linha a cada coluna)
for r in range(ROWS - 3):
    for c in range(COLS - 3):
        janelas.append([(r + i, c + i) for i in range(4)])

# diagonais ↗: 3 x 4 = 12 janelas (sobe uma linha a cada coluna)
for r in range(3, ROWS):
    for c in range(COLS - 3):
        janelas.append([(r - i, c + i) for i in range(4)])

def heuristic(board, agent):
    """
    Score do ponto de vista de 'agent': positiva = bom para ele,
    negativa = bom para o oponente. É simétrica: heuristic(b, 1) == -heuristic(b, 2).
    """
    oponent = other(agent)
    score = 0
    for janela in janelas:
        # para cada janela, conta quantas casas pertencem a cada jogador
        agent_count = sum(1 for r, c in janela if board[r][c] == agent)
        oponent_count = sum(1 for r, c in janela if board[r][c] == oponent)

        # cálculo do score: 3 casos
        # 1. janela só com peças do agente: soma 10^n, onde n = número de peças do agente
        if agent_count > 0 and oponent_count == 0:
            score += 10 ** agent_count
        # 2. janela só com peças do oponente: subtrai com o mesmo peso
        elif oponent_count > 0 and agent_count == 0:
            score -= 10 ** oponent_count
        # 3. janela com peças dos dois lados ou vazia: vale 0
    return score

def ordered_moves(board):
    """Ordena colunas pela distância ao centro: [3, 2, 4, 1, 5, 0, 6]."""
    # jogadas centrais costumam ser melhores
    # alfa-beta corta mais quando examina primeiro as jogadas mais promissoras
    # o desempate nas raízes cai no centro
    return sorted(valid_moves(board), key=lambda c: abs(c - 3))

# -----------------------------------------------------------------------------
# Minimax (sem poda)
# -----------------------------------------------------------------------------
def minimax(board, depth, is_max, agent, stats):
    """
    Valor do tabuleiro para 'agent' olhando 'depth' jogadas à frente.
    is_max=True  -> vez do agente (escolhe o maior valor)
    is_max=False -> vez do oponente (escolhe o menor valor)
    """
    stats['nodes'] += 1   # conta os nós visitados (métrica dos experimentos)

    # fim de jogo: valores extremos para vitória/derrota e 0 para empate
    is_terminal, winner_player = terminal(board)
    if is_terminal:
        if winner_player == agent:
            return WIN_SCORE
        elif winner_player == other(agent):
            return -WIN_SCORE
        else:
            return 0

    # limite de profundidade: estima o valor com a heurística
    if depth == 0:
        return heuristic(board, agent)

    # a ordem das jogadas não altera o resultado do minimax (visita todos os nós)
    legal_moves = valid_moves(board)
    if is_max:
        max_score = -math.inf
        for move in legal_moves:
            new_board = make_move(board, move, agent)
            score = minimax(new_board, depth - 1, False, agent, stats)
            max_score = max(max_score, score)
        return max_score
    else:
        min_score = math.inf
        for move in legal_moves:
            new_board = make_move(board, move, other(agent))
            score = minimax(new_board, depth - 1, True, agent, stats)
            min_score = min(min_score, score)
        return min_score

# -----------------------------------------------------------------------------
# Alfa-Beta
# -----------------------------------------------------------------------------
def alphabeta(board, depth, alpha, beta, is_max, agent, stats):
    """
    Mesmo valor do Minimax, visitando menos nós.
      alpha = melhor valor que o MAX já tem garantido neste caminho
      beta  = melhor valor que o MIN já tem garantido neste caminho
    Se alpha >= beta, o resto dos filhos não pode mudar a decisão e é cortado.
    """
    stats['nodes'] += 1

    # controle de tempo para o iterative deepening: se há deadline e ele passou, aborta a busca
    # sem deadline não há limite de tempo
    prazo = stats.get('deadline')
    if prazo is not None and time.time() > prazo:
        raise TempoEsgotado()

    # fim de jogo: igual ao minimax.
    is_terminal, winner_player = terminal(board)
    if is_terminal:
        if winner_player == agent:
            return WIN_SCORE
        elif winner_player == other(agent):
            return -WIN_SCORE
        else:
            return 0

    # limite de profundidade: estima com a heurística
    if depth == 0:
        return heuristic(board, agent)

    # ordem importa: melhores jogadas primeiro = mais cortes
    legal_moves = ordered_moves(board)
    if is_max:
        max_score = -math.inf
        for move in legal_moves:
            new_board = make_move(board, move, agent)
            score = alphabeta(new_board, depth - 1, alpha, beta, False, agent, stats)
            max_score = max(max_score, score)
            alpha = max(alpha, score)   # o MAX melhorou sua garantia
            if beta <= alpha:           # o MIN acima nunca deixaria chegar aqui: corta
                break
        return max_score
    else:
        min_score = math.inf
        for move in legal_moves:
            new_board = make_move(board, move, other(agent))
            score = alphabeta(new_board, depth - 1, alpha, beta, True, agent, stats)
            min_score = min(min_score, score)
            beta = min(beta, score)     # o MIN melhorou sua garantia
            if beta <= alpha:           # o MAX acima nunca deixaria chegar aqui: corta
                break
        return min_score

# -----------------------------------------------------------------------------
# Agentes (um por etapa, para os experimentos)
# -----------------------------------------------------------------------------
def choose_move_minimax(board: List[List[int]], turn: int, config: Dict) -> int:
    """Minimax sem poda, profundidade fixa (max_depth), sem controle de tempo."""
    max_depth = int(config.get("max_depth"))
    turn = int(turn)
    start = time.time()

    legal = ordered_moves(board)
    if not legal:
        return 0   # sem jogadas: convenção do servidor

    stats = {'nodes': 0}
    best_score = -math.inf
    move = legal[0]
    # raiz: testa cada coluna
    # depois da jogada do agente é a vez do oponente
    for m in legal:
        new_board = make_move(board, m, turn)
        score = minimax(new_board, max_depth - 1, False, turn, stats)
        if score > best_score:
            best_score = score
            move = m

    LAST_INFO.clear()
    LAST_INFO.update(nodes=stats['nodes'], depth=max_depth,
                     time_ms=(time.time() - start) * 1000.0)
    return move

def choose_move_alphabeta(board: List[List[int]], turn: int, config: Dict) -> int:
    """Alfa-Beta, profundidade fixa (max_depth), sem controle de tempo."""
    max_depth = int(config.get("max_depth"))
    turn = int(turn)
    start = time.time()

    legal = ordered_moves(board)
    if not legal:
        return 0

    stats = {'nodes': 0}
    best_score = -math.inf
    alpha = -math.inf                      # a raiz é um nível max
    move = legal[0]
    for m in legal:
        new_board = make_move(board, m, turn)
        score = alphabeta(new_board, max_depth - 1, alpha, math.inf, False, turn, stats)
        if score > best_score:
            best_score = score
            move = m
        alpha = max(alpha, best_score)     # passa a melhor garantia às próximas colunas

    LAST_INFO.clear()
    LAST_INFO.update(nodes=stats['nodes'], depth=max_depth,
                     time_ms=(time.time() - start) * 1000.0)
    return move

def choose_move(board: List[List[int]], turn: int, config: Dict) -> int:
    """
    Agente final: Alfa-Beta + Iterative Deepening com limite de tempo.
    (Chamada pelo servidor)

    Retorna: col (int 0..6)
    """
    max_time_ms = int(config.get("max_time_ms"))
    max_depth = int(config.get("max_depth"))
    turn = int(turn)
    start = time.time()

    colunas = ordered_moves(board)
    if not colunas:
        return 0

    # prazo = 85% do tempo: margem para o overhead do servidor (que mata o agente
    # em max_time_ms + 200 ms)
    prazo = start + 0.85 * (max_time_ms / 1000.0) if max_time_ms > 0 else None
    melhor_jogada = colunas[0]
    prof_atingida = 0
    stats = {'nodes': 0, 'deadline': prazo}

    # Iterative Deepening: busca com profundidade 1, 2, 3, ... até max_depth ou o prazo
    for d in range(1, max_depth + 1):
        try:
            melhor_valor_d = -math.inf
            melhor_jogada_d = colunas[0]
            alpha = -math.inf
            for m in colunas:
                new_board = make_move(board, m, turn)
                score = alphabeta(new_board, d - 1, alpha, math.inf, False, turn, stats)
                if score > melhor_valor_d:
                    melhor_valor_d = score
                    melhor_jogada_d = m
                alpha = max(alpha, melhor_valor_d)
            # a iteração d foi completada sem estourar o prazo: atualiza a melhor jogada
            melhor_jogada = melhor_jogada_d
            prof_atingida = d
            if abs(melhor_valor_d) >= WIN_SCORE:
                break   # vitória ou derrota forçada já decidida: aprofundar não muda nada
        except TempoEsgotado:
            break       # o tempo acabou no meio da iteração: descarta e usa a anterior

    LAST_INFO.clear()
    LAST_INFO.update(nodes=stats['nodes'], depth=prof_atingida,
                     time_ms=(time.time() - start) * 1000.0)
    return melhor_jogada

def choose_move_infinity(board: List[List[int]], turn: int, config: Dict) -> Tuple[int, Dict]:
    """
    Decide a coluna (0..6) para jogar agora.

    Parâmetros:
      - board: matriz 6x7 com valores {0,1,2}
      - turn: 1 ou 2
      - config: {"max_time_ms": int, "max_depth": int}

    Retorna:
      - col: int (0..6)
    """
    max_time_ms = int(config.get("max_time_ms"))
    max_depth = int(config.get("max_depth"))
    turn = int(turn)

    print(f"AI choose_move called with max_time_ms={max_time_ms}, max_depth={max_depth}, player={turn}")
    
    start = time.time()

    # Função auxiliar para checar tempo decorrido   
    def time_exceeded():
        return max_time_ms > 0 and (time.time() - start) * 1000.0 >= max_time_ms
    
    legal = valid_moves(board)

    move = 0
    if not legal:
        # Sem jogadas: devolve 0 por convenção (servidor lida com isso)
        return move
    
    # VERSÃO INICIAL: escolhe aleatoriamente entre as jogadas legais
    i = 0
    while True:
        i += 1
    return move