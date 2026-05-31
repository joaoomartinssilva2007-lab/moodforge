#!/usr/bin/env python3
"""MoodForge Web — Compositor Musical por Emocao (Flask)"""

from flask import Flask, render_template, jsonify, request
import os, uuid, random, time as _time
from dataclasses import dataclass
from typing import List, Dict, Tuple, Optional

try:
    from midiutil import MIDIFile
    MIDI_OK = True
except ImportError:
    MIDI_OK = False

# ── Teoria Musical ───────────────────────────────────────────────────────────

NOTAS = ['C','C#','D','D#','E','F','F#','G','G#','A','A#','B']

ESCALAS = {
    'maior':           [0,2,4,5,7,9,11],
    'menor':           [0,2,3,5,7,8,10],
    'dorica':          [0,2,3,5,7,9,10],
    'frigia':          [0,1,3,5,7,8,10],
    'lidia':           [0,2,4,6,7,9,11],
    'mixolidia':       [0,2,4,5,7,9,10],
    'locria':          [0,1,3,5,6,8,10],
    'pent_maior':      [0,2,4,7,9],
    'pent_menor':      [0,3,5,7,10],
    'blues':           [0,3,5,6,7,10],
    'harmonica_menor': [0,2,3,5,7,8,11],
    'arabe':           [0,1,4,5,7,8,10],
    'japonesa':        [0,1,5,7,8],
}

GRAUS = {
    'I':(0,'maj'),'II':(2,'maj'),'III':(4,'maj'),
    'IV':(5,'maj'),'V':(7,'maj'),'VI':(9,'maj'),'VII':(11,'maj'),
    'i':(0,'min'),'ii':(2,'min'),'iii':(4,'min'),
    'iv':(5,'min'),'v':(7,'min'),'vi':(9,'min'),'vii':(11,'min'),
    'ii°':(2,'dim'),'vii°':(11,'dim'),'V7':(7,'dom7'),
}

ACORDES = {
    'maj':[0,4,7],'min':[0,3,7],'dim':[0,3,6],'aug':[0,4,8],
    'maj7':[0,4,7,11],'min7':[0,3,7,10],'dom7':[0,4,7,10],'dim7':[0,3,6,9],
}

PROGRESSOES = {
    'pop':        ['I','V','vi','IV'],
    'jazz':       ['ii','V7','I','IV'],
    'blues':      ['I','I','I','I','IV','IV','I','I','V','IV','I','V'],
    'classica':   ['I','IV','V','I'],
    'flamenco':   ['i','VII','VI','V'],
    'epica':      ['i','VI','III','VII'],
    'triste':     ['i','iv','VI','V'],
    'tensa':      ['i','ii°','V7','i'],
    'mistica':    ['i','VII','VI','VII'],
    'romantica':  ['I','vi','IV','V'],
    'oriental':   ['i','II','i','VII'],
    'gospel':     ['I','IV','I','V','IV','I','V','I'],
    'modal':      ['I','II','I','VII'],
    'circulo':    ['I','IV','vii°','iii','vi','ii','V','I'],
    'descida':    ['I','vii','vi','V'],
    'subida':     ['i','II','III','IV'],
    'rock':       ['I','VII','IV','I'],
    'nao_res':    ['i','VII','VI','VII'],
}

# ── Emocao dataclass ─────────────────────────────────────────────────────────

@dataclass
class Emocao:
    nome: str
    emoji: str
    tonica: str
    escala: str
    bpm: int
    progressao: str
    oitava_mel: int
    densidade: float
    variacao_ritmo: float
    dissonancia: float
    volume: int
    cor: str
    instrumento_mel: int
    instrumento_harm: int
    descricao: str

# ── Gerador de sub-emocoes ────────────────────────────────────────────────────

def _lerp(a, b, t): return a + (b - a) * t

def gerar_subs(nd, bpm_r, esc_seq, prog_seq, dens_r, var_r, diss_r, vol_r, oitava=5):
    """
    nd: list of (nome, desc) – exactly 40
    bpm_r: (min_bpm, max_bpm) absolute values
    esc_seq, prog_seq: lists to cycle through across the 40 items
    dens_r, var_r, diss_r: (min, max) float ranges
    vol_r: (min_offset, max_offset) integer
    """
    n = len(nd)
    result = []
    for i, (nome, desc) in enumerate(nd):
        t = i / max(1, n - 1)
        bpm  = int(_lerp(bpm_r[0], bpm_r[1], t))
        esc  = esc_seq[min(len(esc_seq)-1, int(t * len(esc_seq)))]
        prog = prog_seq[min(len(prog_seq)-1, int(t * len(prog_seq)))]
        dens = round(_lerp(dens_r[0], dens_r[1], t), 3)
        var  = round(_lerp(var_r[0],  var_r[1],  t), 3)
        diss = round(_lerp(diss_r[0], diss_r[1], t), 3)
        vol  = int(_lerp(vol_r[0], vol_r[1], t))
        result.append((nome, desc, bpm, esc, prog, dens, var, diss, vol, oitava))
    return result

# ── Nomes e descricoes das sub-emocoes (20 categorias x 40) ──────────────────

_SUBS = {

'alegria': [
    ('Contentamento',    'Paz profunda e duradoura'),
    ('Satisfacao',       'Prazer por conquista real'),
    ('Bem-Estar',        'Equilibrio e leveza interior'),
    ('Calma Alegre',     'Serenidade com leveza'),
    ('Paz Interior',     'Quietude que flutua'),
    ('Ternura',          'Carinho suave e genuino'),
    ('Gratidao',         'Agradecimento que toca o peito'),
    ('Leveza',           'Desprendimento gracioso'),
    ('Prazer',           'Felicidade nas pequenas coisas'),
    ('Harmonia',         'Equilibrio musical e interno'),
    ('Deleite',          'Prazer genuino e vivo'),
    ('Diversao',         'Brincadeira e alegria leve'),
    ('Animacao',         'Energia que contagia'),
    ('Alegria Comum',    'Felicidade do dia a dia'),
    ('Vitalidade',       'Vigor que transborda'),
    ('Entusiasmo',       'Paixao que motiva'),
    ('Empolgacao',       'Excitacao crescente'),
    ('Vivacidade',       'Espirito que brilha e pula'),
    ('Alegria Festiva',  'Celebracao com ritmo e calor'),
    ('Jubilo',           'Alegria que se expande'),
    ('Exaltacao',        'Espirito elevado e radiante'),
    ('Triunfo',          'Vitoria com alegria total'),
    ('Gloria',           'Grandiosidade feliz'),
    ('Euforia',          'Estado alem do comum'),
    ('Extase',           'Pico puro de felicidade'),
    ('Alegria Lirica',   'Melodia que encanta a alma'),
    ('Alegria Jazz',     'Swing e improviso luminoso'),
    ('Alegria Classica', 'Beleza formal e refinada'),
    ('Alegria Blues',    'Felicidade com alma no blues'),
    ('Alegria Infantil', 'Inocencia jubilante e pura'),
    ('Alegria Latina',   'Calor e movimento contagiante'),
    ('Alegria Epica',    'Heroismo radiante'),
    ('Alegria Zen',      'Paz contemplativa e viva'),
    ('Amor Jovial',      'Carinho vibrante e gracioso'),
    ('Plenitude',        'Completude que realiza tudo'),
    ('Radianciaa',       'Brilho que transborda'),
    ('Celebracao',       'Festa e alegria partilhada'),
    ('Regozijo',         'Alegria que salta e canta'),
    ('Felicidade Pura',  'Simples e verdadeiramente boa'),
    ('Suprema Alegria',  'O pico da existencia humana'),
],

'tristeza': [
    ('Pensativo',        'Momento de reflexao suave'),
    ('Melancolia Leve',  'Sombra suave no coracao'),
    ('Nostalgia',        'Memorias que doem bem'),
    ('Saudade',          'Longing tipicamente lusitano'),
    ('Introspecao',      'Mergulho interno e quieto'),
    ('Solidao Suave',    'Distancia silenciosa'),
    ('Lamento Leve',     'Choro que mal aparece'),
    ('Tristeza Suave',   'Nuvem passageira no peito'),
    ('Delusao',          'Expectativa quebrada'),
    ('Magoa',            'Dor de quem amou demais'),
    ('Pesar',            'Peso real e silencioso'),
    ('Arrependimento',   'Remorso que persiste'),
    ('Desgosto',         'Desapontamento profundo'),
    ('Abatimento',       'Forca que abandona suave'),
    ('Desanimo',         'Vontade que se apaga'),
    ('Tristeza Comum',   'O peso cotidiano da vida'),
    ('Tristeza Funda',   'Dor que aperta mais forte'),
    ('Choro',            'Lagrimas que correm livres'),
    ('Amargura',         'Ressentimento que doi'),
    ('Luto Suave',       'Perda que transforma devagar'),
    ('Desolacao',        'Vazio que se instala fundo'),
    ('Sofrimento',       'Dor que persiste calada'),
    ('Angustia Triste',  'Medo misturado a tristeza'),
    ('Dor Interior',     'Ferida interna que arde'),
    ('Tristeza Profunda','Escuridao que cobre tudo'),
    ('Dor Intensa',      'Sofrimento real e fundo'),
    ('Amargura Funda',   'Fel antigo no coracao'),
    ('Luto',             'Perda que nao se repara'),
    ('Agonia',           'Dor que consome por dentro'),
    ('Desespero Triste', 'Sem esperanca no horizonte'),
    ('Tristeza Blues',   'Dor com alma no blues'),
    ('Tristeza Classica','Sofrimento refinado e belo'),
    ('Tristeza Lirica',  'Beleza que doi e encanta'),
    ('Tristeza Oriental','Melancolia misticaa e funda'),
    ('Tristeza Invernal','Frio profundo dentro da alma'),
    ('Lamento',          'Choro limpo e antigo'),
    ('Saudade Eterna',   'Longing que nunca termina'),
    ('Dor da Alma',      'A ferida mais funda que ha'),
    ('Lagrimas',         'Choro puro e silencioso'),
    ('Tristeza Sublime', 'Beleza na dor mais profunda'),
],

'raiva': [
    ('Irritacao',        'Leve incodo que coça'),
    ('Impaciencia',      'Espera que incomoda muito'),
    ('Aborrecimento',    'Tedio que vira raiva'),
    ('Contrariedade',    'Obstrucao que frustra'),
    ('Frustracao',       'Meta que nao se alcanca'),
    ('Descontentamento', 'Insatisfacao crescente'),
    ('Raiva Suave',      'Agitacao ainda controlada'),
    ('Indignacao',       'Revolta com dignidade'),
    ('Raiva Firme',      'Determinacao raivosa clara'),
    ('Hostilidade',      'Agressividade latente'),
    ('Rancor',           'Raiva que nao passa jamais'),
    ('Ressentimento',    'Magoa acumulada no tempo'),
    ('Ira Contida',      'Furia sob controle tenso'),
    ('Raiva Intensa',    'Explosao iminente e clara'),
    ('Colera',           'Temperamento aceso demais'),
    ('Indignacao Justa', 'Raiva moral e legitima'),
    ('Furia Suave',      'Raiva que comeca a estourar'),
    ('Revolta',          'Rejeicao irada e total'),
    ('Raiva Blues',      'Dor que virou furia'),
    ('Furia',            'Tempestade emocional'),
    ('Furia Epica',      'Batalha de forcas internas'),
    ('Ira',              'Colera antiga e potente'),
    ('Violencia Latente','Forca prestes a explodir'),
    ('Explosao',         'Descarga total de raiva'),
    ('Furia Total',      'Tempestade sem qualquer freio'),
    ('Raiva Fria',       'Calma mais assustadora ainda'),
    ('Raiva Triste',     'Raiva que esconde dor funda'),
    ('Raiva Apaixonada', 'Amor que virou tempestade'),
    ('Metal',            'Peso e distorcao total'),
    ('Punk',             'Revolta crua e direta'),
    ('Raiva Controlada', 'Energia canalizada com foco'),
    ('Determinacao Brava','Foco com forca interior'),
    ('Combate',          'Disposicao plena pra luta'),
    ('Desafio',          'Enfrentamento direto e duro'),
    ('Tempestade',       'Caos emocional absoluto'),
    ('Ira Divina',       'Julgamento moral intenso'),
    ('Colera Ultima',    'O topo da raiva humana'),
    ('Berserker',        'Raiva alem de qualquer razao'),
    ('Furia Primeva',    'Instinto que explode puro'),
    ('Incendio Interno', 'Tudo que queima por dentro'),
],

'medo': [
    ('Preocupacao',      'Inquietacao ainda suave'),
    ('Hesitacao',        'Incerteza que paralisa leve'),
    ('Inseguranca',      'Falta de certeza interna'),
    ('Nervosismo',       'Agitacao ansiosa no corpo'),
    ('Apreensao',        'Mau pressentimento sutil'),
    ('Cautela',          'Cuidado com o desconhecido'),
    ('Receio',           'Medo leve e ainda racional'),
    ('Inquietacao',      'Desassossego que cresce'),
    ('Angustia Leve',    'Aperto suave no peito'),
    ('Temor',            'Respeito misturado a medo'),
    ('Medo Suave',       'Calafrio gentil e gelado'),
    ('Trepidacao',       'Vibracao de nervos a flor'),
    ('Ansiedade',        'Medo sem objeto definido'),
    ('Pavor Suave',      'Medo que aperta bem mais'),
    ('Susto',            'Choque subito e gelado'),
    ('Medo Real',        'Perigo percebido claramente'),
    ('Fobia',            'Medo irracional e intenso'),
    ('Pavor',            'Medo que paralisa o corpo'),
    ('Horror',           'Repulsa com terror misturado'),
    ('Panico Leve',      'Controle comecando a falhar'),
    ('Panico',           'Descontrole quase total'),
    ('Terror',           'Medo em estado mais puro'),
    ('Pavor Noturno',    'Pesadelo com os olhos abertos'),
    ('Medo da Morte',    'Finitude que aterroriza fundo'),
    ('Claustrofobia',    'Aprisionamento aterrador'),
    ('Acrofobia',        'Vertigem e queda iminente'),
    ('Horror Cosmico',   'Medo do vasto e infinito'),
    ('Medo Eterno',      'Terror que nunca termina'),
    ('Medo Epico',       'Confronto com o impossivel'),
    ('Medo Oscuro',      'Sombra que tudo consome'),
    ('Medo Psicologico', 'O medo de si mesmo fundo'),
    ('Medo do Silencio', 'Quietude que aterroriza'),
    ('Medo do Vazio',    'Nada que tudo devora'),
    ('Assombracao',      'Presenca que aterroriza'),
    ('Pesadelo',         'Visao do pior possivel'),
    ('Medo Atavico',     'Instinto primitivo de fuga'),
    ('Abismo',           'Queda sem fim possivel'),
    ('Terror Final',     'O medo absoluto e ultimo'),
    ('Medo Cosmico',     'Diante do vasto e incognito'),
    ('Aniquilacao',      'Medo de deixar de existir'),
],

'surpresa': [
    ('Curiosidade',      'Vontade de descobrir algo'),
    ('Interesse',        'Atencao despertada de repente'),
    ('Estranheza',       'Algo fora do esperado leve'),
    ('Surpresa Boa',     'Inesperado agradavel suave'),
    ('Espanto Leve',     'Olhos que se abrem um pouco'),
    ('Novidade',         'Algo novo e interessante'),
    ('Admiracao Leve',   'Encantamento suave e breve'),
    ('Perplexidade',     'Confusao com interesse'),
    ('Surpresa Alegre',  'Inesperado que alegra muito'),
    ('Descoberta',       'Algo novo e revelador'),
    ('Assombro Leve',    'Maravilha que cresce devagar'),
    ('Estupefacao',      'Nao pode acreditar no que ve'),
    ('Surpresa Intensa', 'Choque agradavel total'),
    ('Encantamento',     'Magia encontrada de repente'),
    ('Revelacao',        'Verdade oculta que aparece'),
    ('Espanto',          'Olhos bem abertos e fixos'),
    ('Choque Bom',       'Impacto positivo e forte'),
    ('Admiracao',        'Respeito e admiracao fundos'),
    ('Maravilha',        'Algo alem do compreensivel'),
    ('Assombro',         'Grandeza que impressiona'),
    ('Surpresa Cosmica', 'O universo revelando algo'),
    ('Boquiaberto',      'Sem palavras para expressar'),
    ('Incredulidade',    'Nao crer no que aconteceu'),
    ('Fascinacao',       'Atracao irresistivel pela coisa'),
    ('Epifania',         'Compreensao subita e total'),
    ('Revelacao Divina', 'Verdade maior que se mostra'),
    ('Surpresa Oscura',  'Inesperado que perturba fundo'),
    ('Surpresa Epica',   'Virada que muda tudo'),
    ('Surpresa Triste',  'Inesperado que causa dor'),
    ('Surpresa Aterrante','Choque que aterroriza'),
    ('Surpresa Comica',  'Inusitado que faz rir'),
    ('Surpresa Musical', 'Modulacao inesperada e bela'),
    ('Twistl',           'Reviravolta dramatica total'),
    ('Reversal',         'Tudo mudou de repente'),
    ('Insight',          'Lampejo de compreensao'),
    ('Revelacao Final',  'A ultima verdade revelada'),
    ('Surpresa Absurda', 'Alem de qualquer expectativa'),
    ('Choque Total',     'Sistema completamente abalado'),
    ('Pasmo',            'Imobilidade de puro espanto'),
    ('Suprema Surpresa', 'Nunca se esperava isso'),
],

'nojo': [
    ('Estranheza',       'Algo levemente fora do lugar'),
    ('Descaso',          'Indiferenca com leve repulsa'),
    ('Desagrado',        'Algo que nao agrada nada'),
    ('Distancia',        'Vontade de se afastar'),
    ('Desdenhoa',        'Menosprezo suave e seco'),
    ('Desgostoo',        'Falta de aprecio real'),
    ('Repulsa Leve',     'Algo que incomoda fisicamente'),
    ('Aversao',          'Rejeicao interna clara'),
    ('Repulsa',          'Reacao de afastamento forte'),
    ('Nojo Suave',       'Estomago que torce um pouco'),
    ('Repudio',          'Rejeicao moral firme'),
    ('Contaminacao',     'Sensacao de ser sujado'),
    ('Asqueado',         'Nojo fisico que se instala'),
    ('Repugnancia',      'Repulsa intensa e visceral'),
    ('Nojo Moral',       'Repulsa por falta de etica'),
    ('Desprezoo',        'Menosprezo profundo e seco'),
    ('Nojo Social',      'Repulsa por comportamento'),
    ('Nojo Existencial', 'Tedio com a propria existencia'),
    ('Repulsa Visceral', 'Reacao de entranhas mesmo'),
    ('Asco',             'Nojo que paralisa o corpo'),
    ('Nojo Profundo',    'Repulsa que vai fundo'),
    ('Indignacao Moral', 'Repulsa pela injustica vista'),
    ('Nojo Cosmico',     'Repulsa pelo estado das coisas'),
    ('Cinismo',          'Descrenca ironica do mundo'),
    ('Nihilismo',        'Tudo e sem sentido real'),
    ('Nojo Existencial', 'A existencia nauseia fundo'),
    ('Repulsa Total',    'Nao aguenta mais nada'),
    ('Nojo Extremo',     'O limite do suportavel'),
    ('Nojo Absurdo',     'Realidade que revolta tudo'),
    ('Revolta Visceral', 'Indignacao mais profunda'),
    ('Asco Cosmico',     'Repulsa do estado do mundo'),
    ('Nauseaa',          'Mal estar total e profundo'),
    ('Desgosto Fundo',   'Decepção que entristece'),
    ('Asco Blues',       'Desencanto com alma funda'),
    ('Repulsa Crua',     'Nojo sem filtros ou graca'),
    ('Distancia Fria',   'Afastamento gelado e total'),
    ('Nojo Lirico',      'Beleza na repulsa e no vazio'),
    ('Rejeicao Total',   'Afastamento completo de algo'),
    ('Separacao',        'Corte definitivo com aquilo'),
    ('Abominacao',       'O nojo mais fundo possivel'),
],

'amor': [
    ('Carinho',          'Afeto suave e genuino'),
    ('Afeto',            'Sentimento caloroso e bom'),
    ('Afeicao',          'Gostar muito de alguem'),
    ('Ternura',          'Cuidado delicado e puro'),
    ('Simpatia',         'Atracao positiva inicial'),
    ('Admiracao Amorosa','Respeito que vira afeto'),
    ('Cuidado',          'Proteger quem se ama'),
    ('Apego',            'Vinculo que se fortalece'),
    ('Paixao Leve',      'Chama que comeca a arder'),
    ('Amor Amigo',       'Afeto de quem compartilha tudo'),
    ('Amor Materno',     'Protecao incondicional plena'),
    ('Amor Romantico',   'Entrega e cumplicidade bela'),
    ('Paixao',           'Fogo que consume e eleva'),
    ('Desejo',           'Atracao que chama e puxa'),
    ('Encantamento',     'Perder-se em alguem belo'),
    ('Amor Intenso',     'Sentimento que toma tudo'),
    ('Devocao',          'Entrega total e sagrada'),
    ('Veneracao',        'Amor que eleva e venera'),
    ('Amor Eterno',      'Sentimento que nao passa'),
    ('Amor Divino',      'Amor que transcende tudo'),
    ('Amor Jazz',        'Cumplicidade sincopada'),
    ('Amor Blues',       'Amor que doi e transforma'),
    ('Amor Classico',    'Sentimento refinado e belo'),
    ('Amor Epico',       'Grande historia de amor'),
    ('Amor Lirico',      'Poesia em cada gesto dado'),
    ('Amor Mistico',     'Uniao alem do fisico e real'),
    ('Amor Nostalgico',  'Saudade de amor vivido'),
    ('Amor Adolescente', 'Intensidade do primeiro amor'),
    ('Amor Maduro',      'Afeto tranquilo e profundo'),
    ('Amor Secreto',     'Sentimento guardado fundo'),
    ('Amor Platonico',   'Amor que so existe na mente'),
    ('Amor Perdido',     'Sentimento que foi e volta'),
    ('Amor Proibido',    'Desejo intenso e cerceado'),
    ('Amor Ciumento',    'Paixao misturada a inseguranca'),
    ('Amor Louco',       'Entrega irracional total'),
    ('Amor Sagrado',     'Amor como pratica espiritual'),
    ('Amor Universal',   'Amor a tudo e a todos'),
    ('Amor Filial',      'Amor entre pai e filho'),
    ('Amor Fraternal',   'Amor de irmaos e amigos'),
    ('Amor Absoluto',    'Amor que transcende tudo'),
],

'antecipacao': [
    ('Atencao',          'Foco no que pode acontecer'),
    ('Curiosidade',      'Vontade de descobrir algo'),
    ('Interesse Ativo',  'Atencao voltada ao futuro'),
    ('Vigilancia',       'Estado de alerta atento'),
    ('Preparacao',       'Estar pronto para o que vem'),
    ('Expectativa Leve', 'Aguardar com leveza e calma'),
    ('Espera',           'Aguardar com alguma ansiedade'),
    ('Antecipacao Suave','Horizonte que se aproxima'),
    ('Anseio',           'Vontade de que algo aconteca'),
    ('Expectativa',      'Projecao do que pode ser'),
    ('Ansiedade Boa',    'Nervosismo positivo e leve'),
    ('Excitacao Leve',   'Energia por algo que vem'),
    ('Impaciencia Boa',  'Querer que logo aconteca'),
    ('Entusiasmo Futuro','Alegria pelo que esta por vir'),
    ('Antecipacao Media','Construcao crescente da espera'),
    ('Excitacao',        'Energia que cresce com espera'),
    ('Euforia Antecipada','Alegria antes do evento'),
    ('Ansiedade Crescente','Nervosismo que sobe junto'),
    ('Urgencia',         'Pressa pelo que esta chegando'),
    ('Iminencia',        'Algo enorme esta para ocorrer'),
    ('Tensao Positiva',  'Energia que espera o estouro'),
    ('Countdown',        'Contagem regressiva tensa'),
    ('Vespera',          'O dia antes do grande dia'),
    ('Auge da Espera',   'Nao aguenta mais de esperara'),
    ('Frenesil',         'Excitacao caotioca de espera'),
    ('Pre-Extase',       'Quase la, quase tudo'),
    ('Antecipacao Epica','Virada que vai mudar tudo'),
    ('Antecipacao Triste','Esperar o que dara errado'),
    ('Antecipacao Medrosa','Esperar o que se teme'),
    ('Antecipacao Amorosa','Esperar o ser amado'),
    ('Antecipacao Sonora','Silencio antes da musica'),
    ('Antecipacao Jazz', 'Tensao que pede resolucao'),
    ('Antecipacao Blues','Espera cheia de experiencia'),
    ('Antecipacao Epica2','Pre-batalha grandioso'),
    ('Visionaria',       'Ver o que ainda nao existe'),
    ('Profetica',        'Sentir o que ha de vir'),
    ('Pre-Revelacao',    'Antes da grande verdade'),
    ('Climax Iminente',  'A resolucao esta logo ali'),
    ('Tensao Maxima',    'Sistema no limite do limite'),
    ('Ponto de Ruptura', 'O instante antes de tudo'),
],

'confianca': [
    ('Conforto',         'Sentir-se seguro e em casa'),
    ('Tranquilidade',    'Calma que vem de dentro'),
    ('Seguranca',        'Certeza de estar bem protegido'),
    ('Familiaridade',    'O conhecido que abraca'),
    ('Aceitacao',        'Aceitar o que e e o que vem'),
    ('Abertura',         'Disposicao para o outro'),
    ('Receptividade',    'Acolher sem defesas rigidas'),
    ('Lealdade',         'Fidelidade solida e testada'),
    ('Fe',               'Crenca que sustenta tudo'),
    ('Compromisso',      'Dedicacao que persiste firme'),
    ('Confianca Mutua',  'Dois que dependem um do outro'),
    ('Integridade',      'Ser o mesmo em qualquer lugar'),
    ('Honra',            'Valor que nao se negocia'),
    ('Autoconfianca',    'Crença em si mesmo e firme'),
    ('Confianca Solida', 'Certeza que nao abala'),
    ('Credibilidade',    'Ser digno de confianca plena'),
    ('Dignidade',        'Valor proprio reconhecido'),
    ('Autoridade',       'Confianca que comanda'),
    ('Estabilidade',     'Base firme em que se apoia'),
    ('Firmeza',          'Nao ceder diante do adverso'),
    ('Coragem Tranquila','Enfrentar sem desespero'),
    ('Resiliencia',      'Voltar sempre mais forte'),
    ('Serenidade Firme', 'Paz que nao se abala facilmente'),
    ('Maestria',         'Confianca do que conhece bem'),
    ('Competencia',      'Saber fazer e saber ser'),
    ('Sabedoria',        'Confianca nascida de experiencia'),
    ('Maturidade',       'Seguranca de quem ja viveu'),
    ('Confianca Epica',  'Fe que move montanhas'),
    ('Confianca Divina', 'Crenca no que e maior'),
    ('Fe Inabalavel',    'Certeza que nada desfaz'),
    ('Confianca Blues',  'Fe nascida da superacao da dor'),
    ('Confianca Jazz',   'Improviso com total seguranca'),
    ('Confianca Lirica', 'Entrega suave e certa'),
    ('Confianca Stoica', 'Aceitacao serena do destino'),
    ('Autodominio',      'Controle total de si mesmo'),
    ('Soberania',        'Ser o rei de si mesmo'),
    ('Invulnerabilidade','Nada pode me derrubar agora'),
    ('Poder Interior',   'Forca que vem de dentro'),
    ('Graca',            'Leveza de quem se conhece bem'),
    ('Confianca Maxima', 'Estado de plena autoconfianca'),
],

'admiracao': [
    ('Interesse',        'Algo que chama atencao'),
    ('Aprecio',          'Reconhecer qualidade em algo'),
    ('Apreço',           'Valor que se percebe no outro'),
    ('Respeito',         'Reconhecimento profundo e firme'),
    ('Admiracao Leve',   'Algo que impressiona suave'),
    ('Encantamento',     'Ser tocado pelo belo'),
    ('Fascinacao',       'Nao conseguir parar de olhar'),
    ('Estupefacao',      'Parar diante do maravilhoso'),
    ('Admiracao Forte',  'Grandeza que toca a alma'),
    ('Reverencia',       'Inclinar-se diante do belo'),
    ('Veneracao',        'Amor que eleva e respeita'),
    ('Extase Estetico',  'Beleza que paralisa e encanta'),
    ('Maravilha',        'Algo alem do que se esperava'),
    ('Assombro',         'Grandeza que supera tudo'),
    ('Deslumbramento',   'Luz que ofusca e maravilha'),
    ('Admiracao Cosmica','Contemplar o universo pleno'),
    ('Adoracao',         'Amor e respeito totais'),
    ('Beatitude',        'Bencao em estado de admiracao'),
    ('Contemplacao',     'Silencio diante do sublime'),
    ('Sublimidade',      'Beleza tao grande que doi'),
    ('Trascendencia',    'Ir alem do que se pode'),
    ('Admiracao Divina', 'Sentir o sagrado na beleza'),
    ('Epifania',         'Compreensao total e subita'),
    ('Revelacao',        'Verdade que se mostra linda'),
    ('Iluminacao',       'Clareza que chega de repente'),
    ('Admiracao Jazz',   'Improvisacao que surpreende'),
    ('Admiracao Classica','Perfeicao formal admirada'),
    ('Admiracao Blues',  'Beleza nascida da dor vivida'),
    ('Admiracao Epica',  'Heroismo que impressiona fundo'),
    ('Admiracao Lirica', 'Poesia que para o mundo'),
    ('Adoracao Musical', 'Musica que encanta a alma'),
    ('Adoracao Natural', 'Natureza que maravilha'),
    ('Adoracao Humana',  'Humanidade em seu melhor'),
    ('Adoracao Cosmica', 'O universo como obra de arte'),
    ('Adoracao Artistica','Arte que toca o eterno'),
    ('Adoracao Total',   'Tudo inspira reverencia'),
    ('Beatitude Plena',  'Bencao total e permanente'),
    ('Iluminacao Total', 'Saber e sentir tudo claro'),
    ('Graca Divina',     'Presente do que e maior'),
    ('Admiracao Suprema','O mais puro assombro humano'),
],

'nostalgia': [
    ('Remembranca',      'Lembrar algo bom com leveza'),
    ('Recordacao',       'Memória querida que retorna'),
    ('Saudade Leve',     'Longing suave por algo bom'),
    ('Nostalgia Suave',  'Passado que visita com carinho'),
    ('Memoria Boa',      'Imagem boa do que foi'),
    ('Saudade de Casa',  'Longing pelo lar que foi'),
    ('Saudade de Amor',  'Longing por quem amou'),
    ('Saudade Infantil', 'Longing pela infancia perdida'),
    ('Regressao',        'Voltar em mente ao passado'),
    ('Nostalgia Media',  'Passado que pesa e encanta'),
    ('Saudade da Juventude','Longing pelos anos vividos'),
    ('Saudade Coletiva', 'Longing compartilhado de era'),
    ('Saudade Cultural', 'Longing por um tempo de cultura'),
    ('Melancolias',      'Tristeza doce do que foi'),
    ('Pesar Nostalgico', 'Tristeza pelo que nao ha mais'),
    ('Nostalgia Funda',  'Passado que doi muito bonito'),
    ('Saudade Intensa',  'Longing que ocupa tudo dentro'),
    ('Dor da Ausencia',  'Sentir falta com intensidade'),
    ('Longing',          'A saudade em seu estado puro'),
    ('Saudade da Beleza','Longing pelo que era lindo'),
    ('Perda Nostalgica', 'O que havia se foi para sempre'),
    ('Lamento do Tempo', 'O tempo que passou sem voltar'),
    ('Nostalgia Romantica','Amor do passado que ainda doa'),
    ('Nostalgia Amarga', 'Passado bom que virou dor'),
    ('Nostalgia Eterna', 'Saudade que nunca passa'),
    ('Nostalgia Blues',  'Saudade com alma no blues'),
    ('Nostalgia Classica','Longing pelo beleza formal'),
    ('Nostalgia Lirica', 'Poesia da saudade cantada'),
    ('Nostalgia Epica',  'Tempo heroico que se perdeu'),
    ('Nostalgia Musical','Musica que transporta ao antes'),
    ('Revisao',          'Reimaginar o que foi real'),
    ('Saudade do Futuro','Longing pelo que nao chegou'),
    ('Saudade Universal','Longing pelo paraiso perdido'),
    ('Saudade Existencial','Querer o que nunca foi'),
    ('Dor da Memoria',   'Lembrar que faz doer e encantar'),
    ('Lagrima Nostalgica','Choro suave da saudade'),
    ('Nostalgia Funda2', 'Profundidade maxima do longing'),
    ('Saudade da Alma',  'Longing que vem de dentro'),
    ('Saudade Eterna',   'Longing que dura a vida toda'),
    ('Saudade Suprema',  'A maior saudade que pode ser'),
],

'esperanca': [
    ('Otimismo Leve',    'Ver o lado bom com gentileza'),
    ('Expectativa Boa',  'Crer que o bom vira'),
    ('Abertura',         'Disposicao para o possivel'),
    ('Positividade',     'Foco no que pode dar certo'),
    ('Crenca',           'Acreditar no que nao se ve'),
    ('Fe Leve',          'Crenca suave e persistente'),
    ('Esperanca Suave',  'Luz suave no horizonte'),
    ('Confianca Futura', 'Crenca no que vira a ser'),
    ('Otimismo',         'Visao positiva do futuro'),
    ('Aspiracao',        'Querer ser e ir mais longe'),
    ('Sonho',            'Imaginar o que pode ser belo'),
    ('Visao',            'Ver o que ainda nao existe'),
    ('Esperanca Media',  'Crenca firme e crescente'),
    ('Anseio Positivo',  'Querer com forca o bem'),
    ('Ambicao Saudavel', 'Buscar o melhor de si mesmo'),
    ('Projecao',         'Construir o futuro na mente'),
    ('Inspiracao',       'Sopro que motiva e eleva'),
    ('Proposito',        'Ter razao para seguir em frente'),
    ('Motivacao',        'Forca para continuar o caminho'),
    ('Determinacao',     'Nao desistir do que se quer'),
    ('Perseveranca',     'Continuar mesmo no adverso'),
    ('Resiliencia',      'Voltar mais forte do tombo'),
    ('Esperanca Forte',  'Crenca que nao abala mais'),
    ('Fe Inabalavel',    'Certeza do bem que ha de vir'),
    ('Visao Epica',      'Futuro grandioso e possivel'),
    ('Esperanca Cosmica','O universo conspirar junto'),
    ('Esperanca Divina', 'Fe em forca maior de amar'),
    ('Esperanca Blues',  'Fe nascida do sofrimento real'),
    ('Esperanca Jazz',   'Improvisacao do futuro'),
    ('Esperanca Classica','Construcao paciente e bela'),
    ('Esperanca Lirica', 'Poesia do que pode ser'),
    ('Esperanca Jovem',  'Primeiro acreditar em algo'),
    ('Esperanca Madura', 'Fe testada e purificada'),
    ('Esperanca Eterna', 'Nao largar nunca o bom'),
    ('Utopia',           'Sonho do mundo que devia ser'),
    ('Visao Transformadora','Ver o que precisa mudar'),
    ('Profecia',         'Certeza do que ha de vir'),
    ('Fe Radical',       'Crer sem qualquer prova'),
    ('Esperanca Final',  'A ultima luz no final do tunel'),
    ('Esperanca Suprema','A crenca mais pura e total'),
],

'desespero': [
    ('Decepção Leve',    'Expectativa que nao se cumpriu'),
    ('Desanimo',         'Perda da vontade de tentar'),
    ('Desencanto',       'Ilusao que se desfez'),
    ('Pessimismo',       'Ver o pior em tudo ao redor'),
    ('Resignacao',       'Aceitar o inevitavel com peso'),
    ('Abdicacao',        'Desistir do que se queria'),
    ('Abandono',         'Sentir que foi esquecido'),
    ('Impotencia',       'Nao poder fazer nada de nada'),
    ('Desamparo',        'Sem ninguem para ajudar'),
    ('Derrota',          'Tentar e nao conseguir mesmo'),
    ('Fracasso',         'A meta que definitivamente sumiu'),
    ('Desesperanca',     'Sem esperanca alguma a vista'),
    ('Solidao Total',    'Completamente so no mundo'),
    ('Vazio',            'Ausencia de sentido e proposito'),
    ('Niilismo',         'Nada tem sentido nenhum mais'),
    ('Escuridao',        'Luz que apagou completamente'),
    ('Abismo Emocional', 'Queda sem fundo ou parada'),
    ('Desolacao Funda',  'Tudo perdido e sem retorno'),
    ('Morte Interior',   'Algo dentro que acabou ja'),
    ('Desespero Medio',  'Luta que perdeu o sentido'),
    ('Afogamento',       'Overwhelmed e sem ar possivel'),
    ('Colapso',          'Sistemas falhando todos'),
    ('Ruptura',          'Tudo que segurava se foi'),
    ('Naufragio',        'Tudo que construiu afundou'),
    ('Fim',              'Certeza de que acabou mesmo'),
    ('Desespero Fundo',  'A fundura do sofrimento'),
    ('Angustia Maxima',  'Aperto que nao deixa respirar'),
    ('Tormento',         'Tortura interna e constante'),
    ('Agonia',           'Dor que consome sem parar'),
    ('Caos Total',       'Ordem que se foi para sempre'),
    ('Desespero Blues',  'Dor sem saida cantada ao blues'),
    ('Desespero Lirico', 'Beleza no fundo do abismo'),
    ('Desespero Mistico','Escuridao que transcende tudo'),
    ('Desolacao Cosmica','O universo indiferente e frio'),
    ('Abandono Divino',  'Deus se foi e nao volta'),
    ('Desespero Final',  'O ponto de nao retorno'),
    ('Extinçao',         'Sentir que vai deixar de ser'),
    ('Aniquilacao',      'Ser destruido por dentro'),
    ('Escuridao Absoluta','Sem uma unica luz restante'),
    ('Desespero Supremo','A mais funda dor humana'),
],

'orgulho': [
    ('Satisfacao Propria','Apreciar o que se fez bem'),
    ('Autoestima',       'Se valorizar como se deve'),
    ('Autoaprecio',      'Reconhecer o proprio valor'),
    ('Dignidade',        'Valor proprio que se tem'),
    ('Honor',            'Integridade que se manteve'),
    ('Merecimento',      'Saber que conquistou de fato'),
    ('Autorreconhecimento','Ver o proprio progresso'),
    ('Orgulho Suave',    'Satisfacao pelo que se e'),
    ('Amor Proprio',     'Gostar genuinamente de si'),
    ('Autoconfianca',    'Fe nas proprias capacidades'),
    ('Competencia',      'Saber que sabe fazer bem'),
    ('Maestria',         'Dominar algo com excelencia'),
    ('Orgulho Medio',    'Conquista que se celebra'),
    ('Superacao',        'Ir alem do que se acreditava'),
    ('Vitoria',          'Ganhar o que se disputou'),
    ('Conquista',        'Alcancar o que se buscava'),
    ('Realizacao',       'Chegar aonde se queria ir'),
    ('Orgulho Forte',    'Sentir muito de si mesmo'),
    ('Brio',             'Honra que se carrega alta'),
    ('Soberba Suave',    'Confianca que beira o excess'),
    ('Grandiosidade',    'Sentir-se maior que se e'),
    ('Arrogancia Leve',  'Excesso de confianca proprio'),
    ('Vaidade',          'Excesso de amor proprio mesmo'),
    ('Orgulho Epico',    'Heroi em sua propria historia'),
    ('Orgulho Nacional', 'Orgulho pela propria origem'),
    ('Orgulho Familiar', 'Orgulho de quem vem'),
    ('Orgulho Cultural', 'Orgulho pela heranca cultural'),
    ('Orgulho Blues',    'Orgulho nascido da superacao'),
    ('Orgulho Jazz',     'Maestria improvisada com graca'),
    ('Orgulho Classico', 'Perfeicao conquistada com rigor'),
    ('Orgulho Lirico',   'Beleza criada com as proprias maos'),
    ('Orgulho Mistico',  'Orgulho espiritual de ser'),
    ('Grandeza',         'Ser verdadeiramente grande'),
    ('Majestade',        'Dignidade real e plena'),
    ('Gloria',           'O auge do que se pode ser'),
    ('Imortalidade',     'Deixar algo que dure alem'),
    ('Legado',           'O que fica quando se vai'),
    ('Orgulho Supremo',  'O pico do sentir-se grande'),
    ('Triunfo Maximo',   'A vitoria mais plena possivel'),
    ('Apoteose',         'Ascensao ao mais alto nivel'),
],

'vergonha': [
    ('Timidez',          'Inibicao social suave e leve'),
    ('Rubor',            'Corar com leveza ao ser visto'),
    ('Acanhamento',      'Se sentir pequeno no momento'),
    ('Inibicao',         'Frear-se por medo do julgamento'),
    ('Autoconciência',   'Saber que esta sendo julgado'),
    ('Desconforto Social','Mal-estar em grupo ou fora'),
    ('Vergonha Suave',   'Constrangimento que passa logo'),
    ('Embaraco',         'Situacao que causa vergonha'),
    ('Constrangimento',  'Sentir o olhar dos outros'),
    ('Vergonha Propria', 'Desgosto de si mesmo fundo'),
    ('Humilhacao',       'Ser diminuido na frente de outros'),
    ('Arrependimento',   'Lamentar o que fez de errado'),
    ('Culpa',            'Responsabilidade moral que pesa'),
    ('Remorso',          'Dor por ter feito algo mau'),
    ('Vergonha Media',   'Peso de nao ter sido melhor'),
    ('Auto-Critica',     'Julgamento duro de si mesmo'),
    ('Autodesvalorizacao','Sentir que nao vale nada'),
    ('Vergonha Intensa', 'Querer que o chao engula'),
    ('Desonra',          'Ser visto como falho demais'),
    ('Indignidade',      'Sentir que perdeu o valor'),
    ('Exposicao',        'Ser visto sem suas defesas'),
    ('Vulnerabilidade',  'Fraqueza exposta ao mundo'),
    ('Humilhacao Funda', 'Ser reduzido na frente de todos'),
    ('Vergonha Cronica', 'Sentir vergonha de existir'),
    ('Vergonha Existencial','O proprio ser e uma vergonha'),
    ('Vergonha Blues',   'Dor da falha cantada com alma'),
    ('Vergonha Lirica',  'Beleza amarga do proprio erro'),
    ('Vergonha Classica','Queda formal de honra e graca'),
    ('Vergonha Misticaa','Imperfeicao perante o sagrado'),
    ('Vergonha Social',  'Julgamento da comunidade toda'),
    ('Exclusao',         'Ser colocado de fora do grupo'),
    ('Rejeicao Social',  'Nao ser aceito por quem quer'),
    ('Ostracismo',       'Ser ignorado como se nao existisse'),
    ('Vergonha Maxima',  'O nivel mais extremo de vergonha'),
    ('Autodissolucao',   'Querer nao ter existido jamais'),
    ('Abjeção',          'Sentir-se abjeto e indigno'),
    ('Vergonha Final',   'Tudo que se tem e e vergonha'),
    ('Auto-Odeio',       'Nao se suportar de jeito nenhum'),
    ('Desaparecimento',  'Querer sumir completamente'),
    ('Vergonha Suprema', 'A vergonha mais profunda possivel'),
],

'gratidao': [
    ('Reconhecimento',   'Ver o bem que existe ao redor'),
    ('Aprecio',          'Valorizar o que se recebe'),
    ('Apreço Simples',   'Gratidao pelo cotidiano bom'),
    ('Gentileza',        'Gentileza que gera gentileza'),
    ('Cortesia',         'Agradecimento suave e educado'),
    ('Gracas',           'Dar gracas pelo que existe'),
    ('Gratidao Suave',   'Sentir o bem de forma leve'),
    ('Agradecimento',    'Reconhecer o presente recebido'),
    ('Reconhecimento Fundo','Ver o quanto recebeu na vida'),
    ('Gratidao Media',   'Sentimento forte de ser grato'),
    ('Gratidao Profunda','Reconhecer a riqueza recebida'),
    ('Gratidao Plena',   'Estar cheio de agradecimento'),
    ('Gratidao Espiritual','Agradecer ao que e maior'),
    ('Gratidao Cosmica', 'Grato por existir no universo'),
    ('Gratidao Divina',  'Gracas ao que criou e sustenta'),
    ('Gratidao Amorosa', 'Grato pelo amor que se tem'),
    ('Gratidao Familiar','Grato por quem esteve sempre'),
    ('Gratidao por Superar','Grato por ter sobrevivido'),
    ('Gratidao Blues',   'Grato apesar da dor que houve'),
    ('Gratidao Jazz',    'Improviso com gracas no ritmo'),
    ('Gratidao Classica','Agradecimento refinado e belo'),
    ('Gratidao Lirica',  'Poesia nascida do agradecimento'),
    ('Gratidao Mistica', 'Gratidao como pratica sagrada'),
    ('Humildade',        'Reconhecer o quanto recebeu'),
    ('Servico',          'Gratidao que vira acao no mundo'),
    ('Doacao',           'Dar de volta o que recebeu'),
    ('Generosidade',     'Partir de um coracao grato'),
    ('Devocao Grata',    'Entrega que nasce do receber'),
    ('Beatitude',        'Bencao que se derrama em gratidao'),
    ('Gratidao Total',   'Ser grato por absolutamente tudo'),
    ('Plenitude Grata',  'Completude que nasce do receber'),
    ('Alegria Grata',    'Felicidade que nasce da gratidao'),
    ('Paz Grata',        'Serenidade que surge no reconhecer'),
    ('Amor Grato',       'Amor que nasce do reconhecer'),
    ('Gratidao Eterna',  'Nunca parar de ser grato'),
    ('Gratidao Final',   'Grato pelo tempo que teve'),
    ('Grao de Graca',    'O menor presente reconhecido'),
    ('Gratidao Suprema', 'A mais plena das gracas'),
    ('Bendicao',         'Ser e dar bencao ao mundo todo'),
    ('Abundancia Grata', 'Vida plena e reconhecida'),
],

'solidao': [
    ('Isolamento Leve',  'Preferir ficar a sos suave'),
    ('Introversao',      'Recarregar na quietude propria'),
    ('Privacidade',      'O prazer do espaco so seu'),
    ('Silencio',         'Quietude como espaco de ser'),
    ('Contemplacao',     'Estar so e pensar com calma'),
    ('Distancia Social', 'Se afastar do mundo pouco'),
    ('Solidao Suave',    'Estar so com leveza e paz'),
    ('Recolhimento',     'Buscar o interior com intencao'),
    ('Melancolia Solitaria','Tristeza de estar so mesmo'),
    ('Distancia Emocional','Barreira entre si e o outro'),
    ('Incompreensao',    'Nao ser entendido por ninguem'),
    ('Solidao Media',    'Sentir-se so mesmo com outros'),
    ('Isolamento',       'Separacao do mundo ao redor'),
    ('Exilio',           'Estar fora de onde pertence'),
    ('Estranhamento',    'Nao se sentir do mesmo lugar'),
    ('Alienacao',        'Fora de si e do mundo junto'),
    ('Abandono',         'Ser deixado para tras e so'),
    ('Solidao Profunda', 'A fundura do estar sozinho'),
    ('Solidao Existencial','A solidao de ser um individuo'),
    ('Solidao Cosmica',  'So no universo vasto e frio'),
    ('Vazio Social',     'Ausencia de conexao real'),
    ('Desconexao',       'Links quebrados com os outros'),
    ('Orfandade',        'Sem lar ou familia que ampare'),
    ('Abandono Divino',  'Deus que se foi e nao volta'),
    ('Solidao Filosofica','Pensar sobre a propria solidao'),
    ('Solidao Blues',    'Solidao cantada com alma'),
    ('Solidao Classica', 'Isolamento refinado e belo'),
    ('Solidao Lirica',   'Poesia nascida da ausencia'),
    ('Solidao Misticaa', 'Solidao como caminho sagrado'),
    ('Deserto',          'Vastidao sem ninguem ao redor'),
    ('Solidao Invernal', 'Frio externo e frio interno'),
    ('Solidao Noturna',  'Escuridao que amplifica o so'),
    ('Silencio do Mundo','O mundo calou e sumiu'),
    ('Solidao Final',    'A ultima e mais funda solidao'),
    ('Apagamento',       'Sentir que sumiu para todos'),
    ('Inexistencia',     'Como se nunca tivesse existido'),
    ('Solidao Absoluta', 'Completamente so em tudo'),
    ('Vazio Total',      'Ausencia de tudo e de todos'),
    ('Silencio Eterno',  'Quietude que nunca termina'),
    ('Solidao Suprema',  'A mais profunda das solidoes'),
],

'serenidade': [
    ('Quietude',         'Ausencia de agitacao interna'),
    ('Calma',            'Paz no corpo e na mente'),
    ('Tranquilidade',    'Estado de repouso interior'),
    ('Sossego',          'Ambiente e mente em paz'),
    ('Relaxamento',      'Libertar a tensao do corpo'),
    ('Descanso',         'Recuperar as forcas com paz'),
    ('Paz',              'Ausencia de conflito interno'),
    ('Equilaibrio',      'Homeostase emocional plena'),
    ('Serenidade Suave', 'Paz que brota devagar'),
    ('Graca',            'Leveza com elegancia interna'),
    ('Fluidez',          'Ir com o fluxo sem resistir'),
    ('Aceitacao',        'O que e e como deve ser'),
    ('Presenca',         'Estar plenamente no agora'),
    ('Atenção Plena',    'Mindfulness em seu estado puro'),
    ('Contemplacao',     'Observar sem julgar nada'),
    ('Serenidade Media', 'Paz que sustenta o dia a dia'),
    ('Quietude Profunda','Silencio que faz profundamente'),
    ('Paz Interior',     'Conflito que finalmente cedeu'),
    ('Paz Espiritual',   'Harmonia com o que e sagrado'),
    ('Paz Cosmica',      'Em harmonia com o universo'),
    ('Beatitude',        'Bencao que descansa na paz'),
    ('Nirvana',          'Desapego que libera totalmente'),
    ('Samadhi',          'Concentracao que leva a paz'),
    ('Serenidade Funda', 'A mais profunda das quietudes'),
    ('Paz Total',        'Nao ha nada que perturbe mais'),
    ('Serenidade Jazz',  'Improviso que chega ao calmo'),
    ('Serenidade Classica','Beleza serena e equilibrada'),
    ('Serenidade Lirica','Poesia da quietude interior'),
    ('Serenidade Zenite','Topo calmo da montanha interna'),
    ('Serenidade Oriental','Paz do oriente que contempla'),
    ('Serenidade Aquatica','Paz que flui como agua'),
    ('Serenidade Eterea','Paz que flutua como nuvem'),
    ('Serenidade Noturna','Paz do silencio da madrugada'),
    ('Serenidade Matinal','Paz do amanhecer e da luz'),
    ('Serenidade Natural','Em paz com a natureza toda'),
    ('Serenidade Sagrada','A paz do templo e do sagrado'),
    ('Serenidate Eterna','Paz que nao tem fim nenhum'),
    ('Serenidade Suprema','A mais plena quietude humana'),
    ('Tranquilidade Total','Nada agita mais por dentro'),
    ('Paz Absoluta',     'O mais completo estado de paz'),
],

'ansiedade': [
    ('Preocupacao',      'Pensamento que nao para nunca'),
    ('Inquietacao',      'Corpo que nao encontra sossego'),
    ('Nervosismo',       'Agitacao que se instala no corpo'),
    ('Intranquilidade',  'Paz que se vai sem aviso'),
    ('Tensao',           'Musculo e mente em alerta'),
    ('Apreensao',        'Mau pressentimento que cresce'),
    ('Ansiedade Suave',  'Preocupacao ainda gerenciavel'),
    ('Insegurança Social','Medo do julgamento alheio'),
    ('Ansiedade de Desempenho','Medo de nao ser bom'),
    ('Ruminacao',        'Pensamento que gira em loop'),
    ('Hipervigiliancia', 'Estado de alerta maximal'),
    ('Catastrofizacao',  'Ver sempre o pior cenario'),
    ('Ansiedade Media',  'Preocupacao que impacta o dia'),
    ('Espiral Mental',   'Pensamentos em espiral acelerada'),
    ('Sobrecarga',       'Mais do que se pode processar'),
    ('Overthinking',     'Pensar demais em tudo sempre'),
    ('Ansiedade Social', 'Medo das interacoes humanas'),
    ('Ansiedade de Saude','Preocupacao com o proprio corpo'),
    ('Ansiedade Existencial','Medo do que e e sera'),
    ('Ansiedade Forte',  'Dificuldade real para funcionar'),
    ('Ataque de Panico', 'Pico de ansiedade avassalador'),
    ('Ansiedade Cronica','Ansiedade que nunca abandona'),
    ('Tensao Total',     'Corpo e mente completamente ativos'),
    ('Pico de Ansiedade','No limite do suportavel agora'),
    ('Colapso Ansioso',  'Sistema que entrou em colapso'),
    ('Ansiedade Blues',  'Desespero ansioso cantado'),
    ('Ansiedade Classica','Preocupacao refinada e cronica'),
    ('Ansiedade Lirica', 'Beleza na angustia do ser'),
    ('Ansiedade Misticaa','Escuridao transcendente'),
    ('Ansiedade Cosmica','Panico diante do vasto infinito'),
    ('Ansiedade Existencial2','O peso de existir consciente'),
    ('Ansiedade Temporal','O tempo passando e o medo'),
    ('Ansiedade Mortal', 'Consciencia aguda da finitude'),
    ('Ansiedade Social2','Mundo que parece ameacador'),
    ('Ansiedade Postmoderna','Sobrecarga de informacao'),
    ('Ansiedade Climatica','Medo pelo futuro do planeta'),
    ('Ansiedade Total',  'Nada parece seguro ou certo'),
    ('Espiral Final',    'Pensamentos que nao param mais'),
    ('Colapso Total',    'Sistema completamente esgotado'),
    ('Ansiedade Suprema','A mais intensa das ansiedades'),
],

'melancolia': [
    ('Pensativo',        'Reflexao suave sobre a vida'),
    ('Contemplativo',    'Olhar para dentro com calma'),
    ('Recolhimento',     'Buscar o interior quietamente'),
    ('Introspecção',     'Viagem interior silenciosa'),
    ('Melancolia Leve',  'Sombra suave que nao sufoca'),
    ('Tristeza Doce',    'A beleza que reside na tristeza'),
    ('Nostalgia Melancolica','Saudade com amargura'),
    ('Pesar Suave',      'Peso que nao esmaga mas doi'),
    ('Melancolia Suave', 'Como chuva fina em tarde cinza'),
    ('Blues Leve',       'Tristeza com ritmo e alma'),
    ('Desgosto Suave',   'Decepção que se aceita devagar'),
    ('Apatia',           'Indiferença e falta de impulso'),
    ('Melancolia Media', 'O peso cresce mas suporta'),
    ('Amargura Doce',    'Ressentimento que tem beleza'),
    ('Desencanto',       'Ilusao que se desfez bonito'),
    ('Tristeza Cinza',   'Sem cor no sentimento agora'),
    ('Melancolia Romantica','Tristeza que encanta e doi'),
    ('Spleen',           'A melancolia baudelairiana'),
    ('Weltschmerz',      'Dor do mundo que se carrega'),
    ('Melancolia Funda', 'O fundo da tina cinzenta'),
    ('Desilusao',        'O real que desapontou demais'),
    ('Tedio Existencial','A vida que perdeu o brilho'),
    ('Angustia Suave',   'Aperto que nao para'),
    ('Exaustao Emocional','Cansado de sentir por dentro'),
    ('Melancolia Cosmica','Tristeza do estado do mundo'),
    ('Melancolia Blues', 'Tristeza com alma no blues'),
    ('Melancolia Classica','Tristeza refinada e bela'),
    ('Melancolia Lirica','Poesia da tristeza profunda'),
    ('Melancolia Misticaa','Tristeza transcendente'),
    ('Melancolia Oriental','Tristeza do pensamento zen'),
    ('Melancolia Invernal','Frio que penetra na alma'),
    ('Melancolia Noturna','Escuridao que amplifica tudo'),
    ('Melancolia Filosofica','Pensar sobre a condicao'),
    ('Nihilismo Suave',  'Desapego gradual do sentido'),
    ('Melancolia Eterna','Tristeza que veio para ficar'),
    ('Cinzas',           'O que restou do que ardeu antes'),
    ('Melancoliaa Final','A despedida gradual do mundo'),
    ('Escuridao Bela',   'Noite que tem sua propria graca'),
    ('Melancolia Ultima','A tristeza que resume tudo'),
    ('Melancolia Suprema','O mais fundo da tristeza bela'),
],

}  # fim de _SUBS

# ── Parametros musicais das 20 categorias ─────────────────────────────────────

_PARAMS = {
#  cat_id:   (nome,       emoji, cor,       tonica, bpm_range,   escala_seq,                                     prog_seq,                                    dens_r,         var_r,          diss_r,         vol_r,      vol_base, oitava, im,  ih)
'alegria':    ('Alegria',    '😊','#f59e0b','C',(52,170), ['maior','maior','lidia','maior','pent_maior'],          ['classica','romantica','pop','pop','epica'],   (0.18,0.92),(0.03,0.58),(0.02,0.12),(-18,+20), 82, 5,  0, 48),
'tristeza':   ('Tristeza',   '😢','#3b82f6','A',(34,76),  ['menor','menor','menor','harmonica_menor','menor'],    ['classica','triste','triste','mistica','triste'],(0.15,0.60),(0.03,0.22),(0.03,0.40),(-22,-2), 52, 4, 73, 52),
'raiva':      ('Raiva',      '😡','#ef4444','E',(88,198), ['blues','menor','blues','blues','blues'],               ['blues','blues','epica','tensa','blues'],       (0.45,0.95),(0.25,0.85),(0.15,0.75),(-8,+22),  95, 4, 29, 49),
'medo':       ('Medo',       '😱','#7c3aed','C',(52,148), ['menor','locria','locria','locria','locria'],          ['classica','tensa','tensa','tensa','mistica'],  (0.20,0.70),(0.10,0.88),(0.10,0.85),(-15,+5),  65, 3, 78, 88),
'surpresa':   ('Surpresa',   '😲','#06b6d4','G',(80,178), ['maior','maior','lidia','mixolidia','maior'],          ['classica','pop','pop','jazz','epica'],         (0.38,0.88),(0.35,0.80),(0.05,0.45),(-8,+15),  82, 5,  0, 48),
'nojo':       ('Nojo',       '🤢','#65a30d','B',(55,118), ['locria','menor','locria','locria','blues'],           ['tensa','mistica','tensa','oriental','blues'],  (0.25,0.65),(0.20,0.72),(0.25,0.82),(-20,+0),  60, 3, 70, 88),
'amor':       ('Amor',       '❤️','#ec4899','F',(48,112), ['maior','maior','maior','lidia','maior'],              ['romantica','classica','jazz','romantica','pop'],(0.25,0.68),(0.04,0.38),(0.02,0.20),(-15,+8),  72, 5,  4, 52),
'antecipacao':('Antecipacao','⏰','#f97316','D',(72,162), ['dorica','maior','mixolidia','maior','maior'],         ['classica','pop','jazz','pop','epica'],         (0.32,0.82),(0.18,0.65),(0.05,0.35),(-10,+15), 78, 5,  0, 48),
'confianca':  ('Confianca',  '🤝','#10b981','G',(58,128), ['maior','maior','mixolidia','dorica','maior'],         ['classica','pop','jazz','gospel','pop'],        (0.28,0.72),(0.05,0.40),(0.02,0.15),(-12,+10), 75, 5,  0, 48),
'admiracao':  ('Admiracao',  '🌟','#8b5cf6','A',(48,128), ['lidia','maior','lidia','arabe','lidia'],              ['classica','mistica','romantica','oriental','epica'],(0.22,0.68),(0.08,0.55),(0.04,0.42),(-14,+10),70,5,75,88),
'nostalgia':  ('Nostalgia',  '🌅','#d97706','D',(44,92),  ['menor','menor','pent_menor','harmonica_menor','menor'],['triste','classica','mistica','triste','romantica'],(0.22,0.60),(0.05,0.35),(0.05,0.30),(-18,-2),62,4,73,52),
'esperanca':  ('Esperanca',  '🌱','#34d399','A',(58,132), ['maior','maior','lidia','mixolidia','maior'],          ['classica','romantica','pop','gospel','epica'], (0.25,0.72),(0.05,0.42),(0.02,0.15),(-12,+12), 72, 5,  0, 48),
'desespero':  ('Desespero',  '💔','#6366f1','D',(36,95),  ['menor','menor','locria','harmonica_menor','locria'],  ['triste','tensa','mistica','tensa','tensa'],    (0.18,0.62),(0.05,0.55),(0.15,0.72),(-20,-2),  58, 3, 73, 88),
'orgulho':    ('Orgulho',    '🏆','#eab308','D',(72,150), ['maior','maior','lidia','maior','maior'],              ['classica','pop','epica','gospel','epica'],     (0.38,0.82),(0.12,0.55),(0.03,0.20),(-8,+18),  85, 4, 25, 19),
'vergonha':   ('Vergonha',   '😔','#dc2626','F#',(40,90), ['menor','menor','harmonica_menor','locria','menor'],  ['triste','tensa','mistica','tensa','triste'],   (0.15,0.55),(0.04,0.40),(0.08,0.55),(-22,-5),  52, 4, 73, 52),
'gratidao':   ('Gratidao',   '🙏','#a3e635','F',(50,115), ['maior','maior','lidia','mixolidia','maior'],          ['classica','romantica','gospel','pop','jazz'],  (0.25,0.68),(0.05,0.38),(0.02,0.12),(-15,+8),  72, 5,  4, 52),
'solidao':    ('Solidao',    '🌙','#0ea5e9','C#',(36,84), ['menor','menor','pent_menor','harmonica_menor','locria'],['triste','mistica','classica','tensa','mistica'],(0.15,0.52),(0.04,0.35),(0.08,0.55),(-22,-5),50,4,73,88),
'serenidade': ('Serenidade', '🌊','#67e8f9','G',(38,88),  ['maior','maior','lidia','japonesa','pent_maior'],      ['classica','romantica','mistica','classica','jazz'],(0.15,0.48),(0.02,0.22),(0.01,0.10),(-20,-5),58,5,0,89),
'ansiedade':  ('Ansiedade',  '😰','#c026d3','B',(78,170), ['menor','locria','menor','locria','locria'],           ['tensa','tensa','mistica','tensa','oriental'],  (0.35,0.82),(0.42,0.90),(0.20,0.78),(-8,+12),  75, 4, 78, 88),
'melancolia': ('Melancolia', '🌧','#475569','E',(36,82),  ['menor','menor','harmonica_menor','pent_menor','menor'],['triste','classica','mistica','triste','oriental'],(0.18,0.55),(0.04,0.30),(0.08,0.45),(-20,-3),55,4,73,52),
}

# ── Construir CATEGORIAS ──────────────────────────────────────────────────────

def _build_categorias():
    cats = {}
    for cid, nd in _SUBS.items():
        p = _PARAMS[cid]
        nome, emoji, cor, tonica, bpm_r, esc_seq, prog_seq, dens_r, var_r, diss_r, vol_r, vol_base, oitava, im, ih = p
        subs = gerar_subs(nd, bpm_r, esc_seq, prog_seq, dens_r, var_r, diss_r, vol_r, oitava)
        cats[cid] = {
            'nome': nome, 'emoji': emoji, 'cor': cor, 'tonica': tonica,
            'vol_base': vol_base, 'instr_mel': im, 'instr_harm': ih,
            'subs': subs,
        }
    return cats

CATEGORIAS = _build_categorias()

# ── Criar Emocao a partir de categoria + sub ──────────────────────────────────

def make_emocao(cat_id: str, sub_idx: int) -> Emocao:
    cat = CATEGORIAS[cat_id]
    sub = cat['subs'][sub_idx]
    nome, desc, bpm, escala, prog, dens, var, diss, vol_off, oitava = sub
    return Emocao(
        nome=f"{cat['nome']} — {nome}",
        emoji=cat['emoji'],
        tonica=cat['tonica'],
        escala=escala,
        bpm=max(28, min(220, bpm)),
        progressao=prog,
        oitava_mel=oitava,
        densidade=dens,
        variacao_ritmo=var,
        dissonancia=diss,
        volume=max(30, min(127, cat['vol_base'] + vol_off)),
        cor=cat['cor'],
        instrumento_mel=cat['instr_mel'],
        instrumento_harm=cat['instr_harm'],
        descricao=desc,
    )

# ── Compositor ────────────────────────────────────────────────────────────────

class Compositor:
    def __init__(self, em: Emocao, n_compassos: int = 16):
        self.em = em
        self.n = n_compassos
        self.tonica = NOTAS.index(em.tonica)
        self.ivs = ESCALAS[em.escala]
        self.escala = self._build_escala()

    def _build_escala(self):
        ns = []
        for oct in range(2, 8):
            for iv in self.ivs:
                m = 12 * oct + self.tonica + iv
                if 21 <= m <= 108:
                    ns.append(m)
        return sorted(set(ns))

    def _acorde(self, grau, oct=3):
        st, tp = GRAUS[grau]
        raiz = 12 * oct + (self.tonica + st) % 12
        if self.em.progressao in ('jazz','romantica') and tp in ('maj','min'):
            tp = 'maj7' if tp == 'maj' else 'min7'
        return [raiz + i for i in ACORDES.get(tp, ACORDES['maj'])]

    def _prox(self, alvo):
        return min(self.escala, key=lambda n: abs(n - alvo))

    def _ritmo(self):
        v, d = self.em.variacao_ritmo, self.em.densidade
        if v < 0.12:
            return [1.0] * 4
        if d > 0.75:
            ps = [[0.5]*8,[0.5,0.5,0.5,0.5,0.5,0.5,1.0],[0.5,0.5,1.0,0.5,0.5,1.0]]
        elif d > 0.45:
            ps = [[1.0]*4,[0.5,0.5,1.0,1.0,1.0],[1.5,0.5,1.0,1.0],[1.0,0.5,0.5,1.0,1.0]]
        else:
            ps = [[2.0,2.0],[1.0,1.0,2.0],[2.0,1.0,1.0]]
        ws = [1 + i * v for i in range(len(ps))]
        tot = sum(ws)
        r = random.random() * tot
        acc = 0
        for p, w in zip(ps, ws):
            acc += w
            if r <= acc:
                return p
        return ps[-1]

    def _progressao(self):
        tpl = PROGRESSOES[self.em.progressao]
        return [(tpl[i % len(tpl)], self._acorde(tpl[i % len(tpl)], oct=3))
                for i in range(self.n)]

    def _melodia(self, prog):
        oct = self.em.oitava_mel
        ns = [n for n in self.escala if 12*oct <= n < 12*(oct+2)] or self.escala[-10:]
        mel, nota, beat = [], ns[len(ns)//2], 0.0
        for _, acorde in prog:
            alvo = [self._prox(n + 12) for n in acorde]
            for dur in self._ritmo():
                if random.random() < self.em.dissonancia:
                    nota = max(21, min(108, nota + random.choice([-1,1])))
                elif random.random() < 0.35:
                    nota = random.choice(alvo)
                else:
                    idx = min(range(len(ns)), key=lambda j: abs(ns[j]-nota))
                    idx = max(0, min(len(ns)-1, idx + random.randint(-3,3)))
                    nota = ns[idx]
                mel.append([nota, beat, dur])
                beat += dur
        return mel

    def _baixo(self, prog):
        bx = []
        for i, (_, acorde) in enumerate(prog):
            raiz = acorde[0]
            quinta = acorde[2] if len(acorde) > 2 else raiz + 7
            b = float(i * 4)
            if self.em.bpm > 120:
                bx += [[raiz,b,0.5],[quinta,b+0.5,0.5],[raiz,b+1.0,0.5],
                        [quinta,b+1.5,0.5],[raiz,b+2.0,1.0],[quinta,b+3.0,1.0]]
            else:
                n2 = quinta if random.random() > 0.25 else raiz
                bx += [[raiz,b,2.0],[n2,b+2.0,2.0]]
        return bx

    def compor(self):
        prog = self._progressao()
        return {
            'emocao': self.em,
            'progressao': prog,
            'melodia': self._melodia(prog),
            'baixo': self._baixo(prog),
        }

# ── MIDI Export ───────────────────────────────────────────────────────────────

def exportar_midi(comp, caminho):
    if not MIDI_OK:
        return False
    em = comp['emocao']
    midi = MIDIFile(3)
    for t, n in enumerate(['Melodia','Harmonia','Baixo']):
        midi.addTempo(t, 0, em.bpm)
        midi.addTrackName(t, 0, n)
    midi.addProgramChange(0, 0, 0, em.instrumento_mel)
    midi.addProgramChange(1, 1, 0, em.instrumento_harm)
    midi.addProgramChange(2, 2, 0, 32)
    vel = em.volume
    for nota, ini, dur in comp['melodia']:
        v = min(127, max(20, vel + random.randint(-12, 18)))
        midi.addNote(0, 0, nota, ini, dur * 0.88, v)
    for i, (_, acorde) in enumerate(comp['progressao']):
        for nota in acorde:
            midi.addNote(1, 1, nota, float(i*4), 3.75, max(35, vel-25))
    for nota, ini, dur in comp['baixo']:
        midi.addNote(2, 2, nota, ini, dur * 0.90, min(127, vel+8))
    try:
        with open(caminho, 'wb') as f:
            midi.writeFile(f)
        return True
    except Exception:
        return False

# ── Flask App ─────────────────────────────────────────────────────────────────

BASE = os.path.dirname(os.path.abspath(__file__))
MIDI_DIR = os.path.join(BASE, 'static', 'midi')
os.makedirs(MIDI_DIR, exist_ok=True)

app = Flask(__name__, template_folder=os.path.join(BASE, 'templates'),
            static_folder=os.path.join(BASE, 'static'))

@app.route('/')
def index():
    cats_data = {
        cid: {
            'nome': cat['nome'], 'emoji': cat['emoji'], 'cor': cat['cor'],
            'subs': [{'nome': s[0], 'desc': s[1], 'bpm': s[2]} for s in cat['subs']],
        }
        for cid, cat in CATEGORIAS.items()
    }
    return render_template('index.html', categorias=cats_data, midi_ok=MIDI_OK)

@app.route('/api/compor', methods=['POST'])
def api_compor():
    data = request.get_json() or {}
    cat_id  = data.get('categoria', 'alegria')
    sub_idx = int(data.get('sub_idx', 0))
    nc      = max(4, min(64, int(data.get('compassos', 16))))

    if cat_id not in CATEGORIAS:
        return jsonify({'erro': 'Categoria invalida'}), 400
    sub_idx = max(0, min(39, sub_idx))

    em   = make_emocao(cat_id, sub_idx)
    comp = Compositor(em, nc).compor()

    # Limpa MIDIs velhos
    now = _time.time()
    for f in os.listdir(MIDI_DIR):
        fp = os.path.join(MIDI_DIR, f)
        if os.path.isfile(fp) and now - os.path.getmtime(fp) > 3600:
            try: os.remove(fp)
            except: pass

    midi_url = None
    if MIDI_OK:
        fn = f"moodforge_{cat_id}_{sub_idx}_{uuid.uuid4().hex[:6]}.mid"
        if exportar_midi(comp, os.path.join(MIDI_DIR, fn)):
            midi_url = f'/static/midi/{fn}'

    return jsonify({
        'melodia':   comp['melodia'],
        'baixo':     comp['baixo'],
        'progressao':[[grau,[NOTAS[n%12] for n in acorde]]
                      for grau,acorde in comp['progressao']],
        'midi_url':  midi_url,
        'params': {
            'nome': em.nome, 'emoji': em.emoji,
            'tonica': em.tonica, 'escala': em.escala,
            'bpm': em.bpm, 'progressao': em.progressao,
            'descricao': em.descricao, 'cor': em.cor,
            'densidade': em.densidade,
            'variacao_ritmo': em.variacao_ritmo,
            'dissonancia': em.dissonancia,
            'volume': round(em.volume / 127, 2),
        }
    })

if __name__ == '__main__':
    print('MoodForge Web rodando em http://localhost:5000')
    app.run(debug=True, port=5000)
