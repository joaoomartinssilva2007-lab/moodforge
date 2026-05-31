# MoodForge 🎵

Compositor musical por emoção — gera composições MIDI completas baseadas em estados emocionais usando teoria musical real.

## Funcionalidades

- **20 emoções humanas principais** (alegria, tristeza, raiva, medo, amor, etc.)
- **40 variações por emoção** = 800 composições únicas
- **3 trilhas MIDI** por composição: melodia, harmonia e baixo
- **Piano Roll visual** em Canvas no navegador
- **Download MIDI** compatível com FL Studio, GarageBand, MuseScore, VLC

## Como rodar

```bash
pip install flask midiutil colorama
python moodforge_web.py
```

Acesse: http://localhost:5000

## Versão CLI (terminal)

```bash
python moodforge.py
```

## Tecnologias

- Python 3 + Flask
- midiutil (geração MIDI)
- HTML/CSS/JS puro (Canvas API para piano roll)
- Teoria musical: escalas modais, progressões de acordes, voice leading
