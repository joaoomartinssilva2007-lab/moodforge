#!/usr/bin/env python3
"""
MoodForge - Compositor Musical por Emoção
Gera composições MIDI completas usando teoria musical real baseado em estados emocionais.

Instalação: pip install midiutil colorama
"""

import random
import os
import sys
import time
from dataclasses import dataclass
from typing import List, Tuple, Dict

try:
    from midiutil import MIDIFile
    MIDI_OK = True
except ImportError:
    MIDI_OK = False

try:
    from colorama import init
    init(autoreset=True)
except ImportError:
    pass

USE_COLORS = sys.stdout.isatty()

# ══════════════════════════════════════════════════════════
#  TEORIA MUSICAL
# ══════════════════════════════════════════════════════════

NOTAS = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']

ESCALAS: Dict[str, List[int]] = {
    'maior':             [0, 2, 4, 5, 7, 9, 11],
    'menor':             [0, 2, 3, 5, 7, 8, 10],
    'dorica':            [0, 2, 3, 5, 7, 9, 10],
    'frigia':            [0, 1, 3, 5, 7, 8, 10],
    'lidia':             [0, 2, 4, 6, 7, 9, 11],
    'mixolidia':         [0, 2, 4, 5, 7, 9, 10],
    'locria':            [0, 1, 3, 5, 6, 8, 10],
    'pent_maior':        [0, 2, 4, 7, 9],
    'pent_menor':        [0, 3, 5, 7, 10],
    'blues':             [0, 3, 5, 6, 7, 10],
    'harmonica_menor':   [0, 2, 3, 5, 7, 8, 11],
    'arabe':             [0, 1, 4, 5, 7, 8, 10],
    'japonesa':          [0, 1, 5, 7, 8],
}

# Grau -> (semitom relativo à tônica, tipo do acorde)
GRAUS: Dict[str, Tuple[int, str]] = {
    'I': (0, 'maj'), 'II': (2, 'maj'), 'III': (4, 'maj'),
    'IV': (5, 'maj'), 'V': (7, 'maj'), 'VI': (9, 'maj'), 'VII': (11, 'maj'),
    'i': (0, 'min'), 'ii': (2, 'min'), 'iii': (4, 'min'),
    'iv': (5, 'min'), 'v': (7, 'min'), 'vi': (9, 'min'), 'vii': (11, 'min'),
    'ii°': (2, 'dim'), 'vii°': (11, 'dim'),
    'V7': (7, 'dom7'),
}

ACORDES: Dict[str, List[int]] = {
    'maj':  [0, 4, 7],
    'min':  [0, 3, 7],
    'dim':  [0, 3, 6],
    'aug':  [0, 4, 8],
    'maj7': [0, 4, 7, 11],
    'min7': [0, 3, 7, 10],
    'dom7': [0, 4, 7, 10],
    'dim7': [0, 3, 6, 9],
}

PROGRESSOES: Dict[str, List[str]] = {
    'pop':       ['I', 'V', 'vi', 'IV'],
    'jazz':      ['ii', 'V7', 'I', 'IV'],
    'blues':     ['I', 'I', 'I', 'I', 'IV', 'IV', 'I', 'I', 'V', 'IV', 'I', 'V'],
    'classica':  ['I', 'IV', 'V', 'I'],
    'flamenco':  ['i', 'VII', 'VI', 'V'],
    'epica':     ['i', 'VI', 'III', 'VII'],
    'triste':    ['i', 'iv', 'VI', 'V'],
    'feliz':     ['I', 'IV', 'I', 'V'],
    'tensa':     ['i', 'ii°', 'V7', 'i'],
    'mistica':   ['i', 'VII', 'VI', 'VII'],
    'romantica': ['I', 'vi', 'IV', 'V'],
    'oriental':  ['i', 'II', 'i', 'VII'],
}

# ══════════════════════════════════════════════════════════
#  PERFIS EMOCIONAIS
# ══════════════════════════════════════════════════════════

@dataclass
class Emocao:
    nome: str
    emoji: str
    tonica: str
    escala: str
    bpm: int
    progressao: str
    oitava_mel: int
    densidade: float      # notas por compasso (0-1)
    variacao_ritmo: float # irregularidade rítmica (0-1)
    dissonancia: float    # notas fora da escala (0-1)
    volume: int           # velocidade MIDI base
    cor: str
    instrumento_mel: int  # número General MIDI
    instrumento_harm: int
    descricao: str


EMOCOES: Dict[str, Emocao] = {
    'alegria': Emocao(
        'Alegria', '😊', 'C', 'maior', 128, 'pop', 5,
        0.70, 0.30, 0.05, 90, '\033[93m',
        0, 48,  # Piano, Strings
        'Dó maior · 128 BPM · Pop I-V-vi-IV · Energia alta'
    ),
    'tristeza': Emocao(
        'Tristeza', '😢', 'A', 'menor', 58, 'triste', 4,
        0.35, 0.08, 0.15, 52, '\033[94m',
        73, 52,  # Flute, Choir
        'Lá menor · 58 BPM · Descendente i-iv-VI-V · Lento e melancólico'
    ),
    'raiva': Emocao(
        'Raiva', '😡', 'E', 'blues', 162, 'blues', 4,
        0.92, 0.65, 0.55, 112, '\033[91m',
        29, 49,  # Overdriven Guitar, Strings 2
        'Mi blues · 162 BPM · 12-bar blues · Agressivo e intenso'
    ),
    'calma': Emocao(
        'Calma', '😌', 'G', 'maior', 70, 'classica', 5,
        0.28, 0.04, 0.03, 58, '\033[96m',
        0, 89,  # Piano, Pad Warm
        'Sol maior · 70 BPM · Clássica I-IV-V-I · Suave e tranquilo'
    ),
    'medo': Emocao(
        'Medo', '😱', 'C', 'locria', 98, 'tensa', 3,
        0.50, 0.82, 0.75, 72, '\033[35m',
        78, 88,  # Whistle, Pad New Age
        'Dó lócrio · 98 BPM · Tensão i-ii°-V7-i · Muita dissonância'
    ),
    'epico': Emocao(
        'Épico', '⚔️', 'D', 'menor', 100, 'epica', 4,
        0.80, 0.42, 0.18, 105, '\033[33m',
        25, 19,  # Steel Guitar, Rock Organ
        'Ré menor · 100 BPM · Épica i-VI-III-VII · Grandioso'
    ),
    'misterioso': Emocao(
        'Misterioso', '🔮', 'D', 'arabe', 78, 'oriental', 4,
        0.42, 0.55, 0.48, 62, '\033[95m',
        75, 88,  # Recorder, Pad New Age
        'Ré árabe · 78 BPM · Oriental i-II-i-VII · Exótico'
    ),
    'romantico': Emocao(
        'Romântico', '❤️', 'F', 'maior', 78, 'romantica', 5,
        0.48, 0.18, 0.10, 68, '\033[31m',
        4, 52,  # Electric Piano, Choir
        'Fá maior · 78 BPM · Romântica I-vi-IV-V · Suave e apaixonado'
    ),
    'japones': Emocao(
        'Japonês', '🌸', 'D', 'japonesa', 88, 'mistica', 5,
        0.38, 0.45, 0.25, 65, '\033[97m',
        107, 48,  # Koto, Strings
        'Ré pentatônica japonesa · 88 BPM · Minimalista e contemplativo'
    ),
    'flamenco': Emocao(
        'Flamenco', '💃', 'A', 'frigia', 130, 'flamenco', 4,
        0.85, 0.70, 0.30, 100, '\033[33m',
        25, 40,  # Steel Guitar, Violin
        'Lá frígia · 130 BPM · Flamenco i-VII-VI-V · Fogo e paixão'
    ),
}

# ══════════════════════════════════════════════════════════
#  TERMINAL — CORES E UTILITÁRIOS
# ══════════════════════════════════════════════════════════

C = {
    'reset':   '\033[0m',
    'bold':    '\033[1m',
    'dim':     '\033[2m',
    'amarelo': '\033[93m',
    'azul':    '\033[94m',
    'verde':   '\033[92m',
    'vermelho':'\033[91m',
    'ciano':   '\033[96m',
    'roxo':    '\033[35m',
    'laranja': '\033[33m',
    'magenta': '\033[95m',
    'branco':  '\033[97m',
    'cinza':   '\033[90m',
}


def cor(texto: str, codigo: str) -> str:
    if USE_COLORS:
        return f"{codigo}{texto}{C['reset']}"
    return texto


def limpar():
    os.system('cls' if os.name == 'nt' else 'clear')


def barra(valor: float, total: float = 1.0, larg: int = 32,
          cor_on: str = '', rotulo: str = '') -> str:
    pct = max(0.0, min(1.0, valor / total if total else 0))
    on = int(pct * larg)
    s = '█' * on + '░' * (larg - on)
    s_colorido = cor(s, cor_on) if cor_on else s
    return f"  {rotulo:<12} {s_colorido} {pct * 100:>3.0f}%"


# ══════════════════════════════════════════════════════════
#  COMPOSITOR
# ══════════════════════════════════════════════════════════

class Compositor:
    def __init__(self, emocao_id: str, n_compassos: int = 16):
        self.em = EMOCOES[emocao_id]
        self.n_compassos = n_compassos
        self.tonica_idx = NOTAS.index(self.em.tonica)
        self.intervalos = ESCALAS[self.em.escala]
        self.escala_midi = self._construir_escala()

    def _construir_escala(self) -> List[int]:
        notas = []
        for oitava in range(2, 8):
            for iv in self.intervalos:
                m = 12 * oitava + self.tonica_idx + iv
                if 21 <= m <= 108:
                    notas.append(m)
        return sorted(set(notas))

    def _acorde_midi(self, grau: str, oitava: int = 3) -> List[int]:
        semitom, tipo = GRAUS[grau]
        raiz = 12 * oitava + (self.tonica_idx + semitom) % 12
        # Estende para 7ª em jazz/romântico
        if self.em.progressao in ('jazz', 'romantica') and tipo in ('maj', 'min'):
            tipo = 'maj7' if tipo == 'maj' else 'min7'
        return [raiz + i for i in ACORDES.get(tipo, ACORDES['maj'])]

    def _nota_proxima_escala(self, alvo: int) -> int:
        return min(self.escala_midi, key=lambda n: abs(n - alvo))

    def _ritmo_compasso(self) -> List[float]:
        """Gera padrão rítmico para um compasso de 4 beats."""
        v = self.em.variacao_ritmo
        d = self.em.densidade

        if v < 0.15:
            return [1.0, 1.0, 1.0, 1.0]
        if d > 0.75:
            padroes = [
                [0.5] * 8,
                [0.5, 0.5, 0.5, 0.5, 0.5, 0.5, 1.0],
                [0.5, 0.5, 1.0, 0.5, 0.5, 1.0],
            ]
        elif d > 0.45:
            padroes = [
                [1.0, 1.0, 1.0, 1.0],
                [0.5, 0.5, 1.0, 1.0, 1.0],
                [1.5, 0.5, 1.0, 1.0],
                [1.0, 0.5, 0.5, 1.0, 1.0],
            ]
        else:
            padroes = [
                [2.0, 2.0],
                [1.0, 1.0, 2.0],
                [2.0, 1.0, 1.0],
            ]

        # Pesos: maior variação → padrões mais complexos
        pesos = [1 + i * v for i in range(len(padroes))]
        total_pesos = sum(pesos)
        r = random.random() * total_pesos
        acc = 0
        for p, w in zip(padroes, pesos):
            acc += w
            if r <= acc:
                return p
        return padroes[-1]

    def gerar_progressao(self) -> List[Tuple[str, List[int]]]:
        template = PROGRESSOES[self.em.progressao]
        return [
            (template[i % len(template)],
             self._acorde_midi(template[i % len(template)], oitava=3))
            for i in range(self.n_compassos)
        ]

    def gerar_melodia(self, progressao: List[Tuple[str, List[int]]]) -> List[Tuple[int, float, float]]:
        """Retorna lista de (nota_midi, beat_inicio, duracao)."""
        oitava = self.em.oitava_mel
        notas_mel = [n for n in self.escala_midi
                     if 12 * oitava <= n < 12 * (oitava + 2)]
        if not notas_mel:
            notas_mel = self.escala_midi[-10:]

        melodia: List[Tuple[int, float, float]] = []
        nota_atual = notas_mel[len(notas_mel) // 2]
        beat = 0.0

        for grau, acorde in progressao:
            # Notas do acorde transpostas para a oitava da melodia
            alvo_acorde = [self._nota_proxima_escala(n + 12) for n in acorde]
            ritmo = self._ritmo_compasso()

            for dur in ritmo:
                if random.random() < self.em.dissonancia:
                    # Cromatismo de passagem
                    nota = max(21, min(108, nota_atual + random.choice([-1, 1])))
                elif random.random() < 0.35:
                    nota = random.choice(alvo_acorde)
                else:
                    idx = min(range(len(notas_mel)),
                              key=lambda j: abs(notas_mel[j] - nota_atual))
                    step = random.randint(-3, 3)
                    idx = max(0, min(len(notas_mel) - 1, idx + step))
                    nota = notas_mel[idx]

                nota_atual = nota
                melodia.append((nota, beat, dur))
                beat += dur

        return melodia

    def gerar_baixo(self, progressao: List[Tuple[str, List[int]]]) -> List[Tuple[int, float, float]]:
        """Linha de baixo baseada nos acordes."""
        baixo: List[Tuple[int, float, float]] = []

        for i, (grau, acorde) in enumerate(progressao):
            raiz = acorde[0]
            quinta = acorde[2] if len(acorde) > 2 else raiz + 7
            beat = float(i * 4)

            if self.em.bpm > 120:
                # Walking bass para músicas rápidas
                baixo += [
                    (raiz,  beat,       0.5),
                    (quinta, beat + 0.5, 0.5),
                    (raiz,  beat + 1.0, 0.5),
                    (quinta, beat + 1.5, 0.5),
                    (raiz,  beat + 2.0, 1.0),
                    (quinta, beat + 3.0, 1.0),
                ]
            else:
                # Baixo sustentado para músicas lentas
                nota2 = quinta if random.random() > 0.25 else raiz
                baixo += [
                    (raiz,  beat,       2.0),
                    (nota2, beat + 2.0, 2.0),
                ]

        return baixo

    def compor(self) -> Dict:
        progressao = self.gerar_progressao()
        melodia = self.gerar_melodia(progressao)
        baixo = self.gerar_baixo(progressao)
        return {
            'emocao_id': self.em.nome,
            'emocao': self.em,
            'progressao': progressao,
            'melodia': melodia,
            'baixo': baixo,
        }


# ══════════════════════════════════════════════════════════
#  EXPORTADOR MIDI
# ══════════════════════════════════════════════════════════

def exportar_midi(comp: Dict, caminho: str) -> bool:
    if not MIDI_OK:
        return False

    em: Emocao = comp['emocao']
    midi = MIDIFile(3)

    for trilha, nome in enumerate(['Melodia', 'Harmonia', 'Baixo']):
        midi.addTempo(trilha, 0, em.bpm)
        midi.addTrackName(trilha, 0, nome)

    # Instrumentos
    midi.addProgramChange(0, 0, 0, em.instrumento_mel)
    midi.addProgramChange(1, 1, 0, em.instrumento_harm)
    midi.addProgramChange(2, 2, 0, 32)  # Acoustic Bass

    vel = em.volume

    # Melodia
    for nota, inicio, dur in comp['melodia']:
        v = min(127, max(20, vel + random.randint(-12, 18)))
        midi.addNote(0, 0, nota, inicio, dur * 0.88, v)

    # Harmonia (acordes)
    for i, (grau, acorde) in enumerate(comp['progressao']):
        beat = float(i * 4)
        v_harm = max(35, vel - 25)
        for nota in acorde:
            midi.addNote(1, 1, nota, beat, 3.75, v_harm)

    # Baixo
    for nota, inicio, dur in comp['baixo']:
        midi.addNote(2, 2, nota, inicio, dur * 0.90, min(127, vel + 8))

    try:
        with open(caminho, 'wb') as f:
            midi.writeFile(f)
        return True
    except Exception as e:
        print(cor(f"  Erro MIDI: {e}", C['vermelho']))
        return False


# ══════════════════════════════════════════════════════════
#  VISUALIZAÇÕES TERMINAIS
# ══════════════════════════════════════════════════════════

BANNER = r"""
  ╔══════════════════════════════════════════════════════╗
  ║  ███╗   ███╗ ██████╗  ██████╗ ██████╗ ███████╗      ║
  ║  ████╗ ████║██╔═══██╗██╔═══██╗██╔══██╗██╔════╝      ║
  ║  ██╔████╔██║██║   ██║██║   ██║██║  ██║█████╗        ║
  ║  ██║╚██╔╝██║██║   ██║██║   ██║██║  ██║██╔══╝        ║
  ║  ██║ ╚═╝ ██║╚██████╔╝╚██████╔╝██████╔╝██║           ║
  ║  ╚═╝     ╚═╝ ╚═════╝  ╚═════╝ ╚═════╝ ╚═╝           ║
  ║                                                      ║
  ║        🎵  Compositor Musical por Emoção  🎵         ║
  ╚══════════════════════════════════════════════════════╝
"""


def exibir_banner():
    print(cor(BANNER, C['ciano']))


def animar_composicao(nome: str, emoji: str, cor_emocao: str):
    simbolos = ['♩', '♪', '♫', '♬', '🎵', '🎶', '🎼', '🎹']
    print()
    for i in range(24):
        s = simbolos[i % len(simbolos)]
        barra_anim = cor('█' * (i + 1), cor_emocao) + cor('░' * (23 - i), C['cinza'])
        print(f"\r  {s} Compondo {emoji} {nome}... [{barra_anim}] {(i+1)*4:>3}%",
              end='', flush=True)
        time.sleep(0.05)
    print(f"\r  ✓ Composição pronta!                                            ")


def piano_roll(melodia: List[Tuple[int, float, float]], larg: int = 58, alt: int = 18):
    if not melodia:
        return

    notas = [n[0] for n in melodia]
    n_min, n_max = min(notas), max(notas)
    t_max = max(n[1] + n[2] for n in melodia)

    if n_max == n_min:
        n_min -= 6; n_max += 6
    if t_max == 0:
        return

    grid = [[' '] * larg for _ in range(alt)]

    for nota, inicio, dur in melodia:
        col = int((inicio / t_max) * (larg - 1))
        row = int(((n_max - nota) / (n_max - n_min)) * (alt - 1))
        row = max(0, min(alt - 1, row))
        col = max(0, min(larg - 1, col))
        w = max(1, int((dur / t_max) * larg))
        for dc in range(w):
            if col + dc < larg:
                grid[row][col + dc] = '█' if dc == 0 else '▓'

    print(cor("    ┌" + "─" * larg + "┐", C['cinza']))
    for i, linha in enumerate(grid):
        ratio = i / max(1, alt - 1)
        n_linha = int(n_max - ratio * (n_max - n_min))
        nome_n = NOTAS[n_linha % 12]
        prefix = cor(f" {nome_n:>2} │", C['cinza'])
        conteudo = cor(''.join(linha), C['verde'])
        sufixo = cor("│", C['cinza'])
        print(f"    {prefix}{conteudo}{sufixo}")
    print(cor("    └" + "─" * larg + "┘", C['cinza']))
    print(cor(f"    {'0':>4}" + " " * (larg // 2 - 4) + "tempo ►", C['cinza']))


def exibir_resultado(comp: Dict):
    em: Emocao = comp['emocao']

    print(cor(f"\n  {'═' * 56}", em.cor))
    print(cor(f"  {em.emoji}  COMPOSIÇÃO: {em.nome.upper()}", em.cor))
    print(cor(f"  {'═' * 56}", em.cor))

    print(cor("\n  ♪ PARÂMETROS MUSICAIS", C['branco']))
    print(f"  Tonalidade  : {cor(f'{em.tonica} {em.escala}', C['ciano'])}")
    print(f"  Andamento   : {cor(f'{em.bpm} BPM', C['amarelo'])}")
    print(f"  Progressão  : {cor(em.progressao, C['magenta'])}")
    print(f"  Compassos   : {cor(str(len(comp['progressao'])), C['verde'])}")
    print(f"  Notas/mel.  : {cor(str(len(comp['melodia'])), C['verde'])}")
    print(f"\n  {cor(em.descricao, C['cinza'])}")

    print(cor("\n  ♩ INDICADORES", C['branco']))
    print(barra(em.densidade,      rotulo='Densidade  ', cor_on=C['verde']))
    print(barra(em.variacao_ritmo, rotulo='Variação   ', cor_on=C['amarelo']))
    print(barra(em.dissonancia,    rotulo='Dissonância', cor_on=C['vermelho']))
    print(barra(em.volume / 127,   rotulo='Volume     ', cor_on=C['ciano']))

    print(cor("\n  ♫ PROGRESSÃO DE ACORDES (primeiros 8)", C['branco']))
    linha = ""
    for i, (grau, acorde) in enumerate(comp['progressao'][:8]):
        notas_nomes = ' '.join(NOTAS[n % 12] for n in acorde)
        bloco = f"[{grau}:{notas_nomes}]"
        c = em.cor if i % 2 == 0 else C['ciano']
        linha += cor(f" {bloco}", c)
        if (i + 1) % 4 == 0:
            print("  " + linha)
            linha = ""
    if linha:
        print("  " + linha)

    print(cor("\n  ♬ PIANO ROLL — MELODIA GERADA\n", C['branco']))
    piano_roll(comp['melodia'])


# ══════════════════════════════════════════════════════════
#  MENUS
# ══════════════════════════════════════════════════════════

def menu_emocoes() -> str:
    print(cor("\n  🎭 ESCOLHA A EMOÇÃO DA COMPOSIÇÃO\n", C['branco']))

    lista = list(EMOCOES.items())
    for i, (chave, em) in enumerate(lista, 1):
        n = cor(f"  {i:>2}.", C['cinza'])
        emoji_n = cor(f" {em.emoji} ", em.cor)
        nome = cor(f"{em.nome:<14}", em.cor)
        desc = cor(em.descricao, C['cinza'])
        print(f"{n}{emoji_n}{nome} {desc}")

    print(cor(f"\n   0.  🔀  Aleatório\n", C['verde']))

    while True:
        try:
            entrada = input(cor("  » Opção (0-10): ", C['amarelo'])).strip()
            if entrada == '0' or not entrada:
                return random.choice(list(EMOCOES.keys()))
            n = int(entrada)
            if 1 <= n <= len(lista):
                return lista[n - 1][0]
            # Tenta por nome
            if entrada.lower() in EMOCOES:
                return entrada.lower()
            print(cor("  ✗ Número inválido. Tente novamente.", C['vermelho']))
        except ValueError:
            ent = entrada.lower()
            if ent in EMOCOES:
                return ent
            print(cor("  ✗ Entrada inválida.", C['vermelho']))


def menu_compassos() -> int:
    print(cor("\n  ♩ COMPASSOS: quantos compassos gerar?\n", C['branco']))
    opcoes = [(1, 8), (2, 16), (3, 24), (4, 32), (5, 48)]
    for n, v in opcoes:
        print(cor(f"  {n}. {v} compassos", C['ciano']))
    print()

    while True:
        try:
            ent = input(cor("  » Opção (1-5) ou número direto [padrão: 2]: ", C['amarelo'])).strip()
            if not ent:
                return 16
            n = int(ent)
            for op, val in opcoes:
                if n == op:
                    return val
            if 4 <= n <= 64:
                return n
            print(cor("  ✗ Use entre 4 e 64 compassos.", C['vermelho']))
        except ValueError:
            return 16


# ══════════════════════════════════════════════════════════
#  MAIN
# ══════════════════════════════════════════════════════════

def main():
    limpar()
    exibir_banner()

    if not MIDI_OK:
        print(cor("  ⚠  midiutil não encontrado — sem exportação MIDI.", C['amarelo']))
        print(cor("     Instale: pip install midiutil\n", C['cinza']))
    else:
        print(cor("  ✓  Exportação MIDI disponível (midiutil OK)\n", C['verde']))

    print(cor("  Cada emoção gera uma composição única com teoria musical real.", C['cinza']))
    print(cor("  Escalas, progressões, melodias e baixo gerados algoritmicamente.\n", C['cinza']))

    emocao_id = menu_emocoes()
    n_compassos = menu_compassos()
    em = EMOCOES[emocao_id]

    animar_composicao(em.nome, em.emoji, em.cor)

    compositor = Compositor(emocao_id, n_compassos)
    composicao = compositor.compor()

    limpar()
    exibir_banner()
    exibir_resultado(composicao)

    if MIDI_OK:
        nome_arquivo = f"moodforge_{emocao_id}_{n_compassos}c.mid"
        print(cor(f"\n  💾 Salvando: {nome_arquivo}", C['branco']))
        if exportar_midi(composicao, nome_arquivo):
            print(cor(f"  ✓ Arquivo MIDI salvo: {nome_arquivo}", C['verde']))
            print(cor("    Abra com: VLC, GarageBand, FL Studio, MuseScore, etc.", C['cinza']))
        else:
            print(cor("  ✗ Falha ao salvar MIDI.", C['vermelho']))

    print(cor("\n" + "─" * 58, C['cinza']))
    rep = input(cor("\n  » Criar outra composição? (s/N): ", C['amarelo'])).strip().lower()
    if rep in ('s', 'sim', 'y'):
        main()
    else:
        print(cor(f"\n  🎵 Obrigado por usar o MoodForge! Boa música!\n", C['ciano']))


if __name__ == '__main__':
    main()
