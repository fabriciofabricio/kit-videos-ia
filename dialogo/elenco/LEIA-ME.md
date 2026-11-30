# Elenco (packs de vozes por projeto)

Cada projeto de diálogo (formatos `ps2`, `realista` e o lote) tem um pack em `dialogo/elenco/<projeto>/pack.json`,
criado pelo `novo_projeto.py` (ou pelo `lote/lib.py`). O pack diz **qual voz do ElevenLabs** fala cada papel do roteiro.

```json
{
  "nome": "ia1",
  "papeis": {
    "tom":  {"nome": "Gabriel", "voice_id": "...", "ajustes": {"stability": 0.28, "similarity_boost": 0.8, "style": 0.6,
             "use_speaker_boost": true, "speed": 1.1}},
    "amigo": {"nome": "Léo", "voice_id": "...", "ajustes": {...}}
  }
}
```

Como escolher a voz (lição do projeto de origem): **gere 2-3 amostras curtas de cada candidata com uma fala real do roteiro**
e deixe a pessoa escolher de ouvido. Voz fina/sotaque forte = reprovada; voz "catatônica" = stability alta demais
(0.45 soou robótica; 0.28 com style 0.6 e speed 1.1 foi aprovada). Modelo `eleven_multilingual_v2`.

Personagem recorrente da marca (aparece em vários vídeos): guarde o voice_id em `marcas/<marca>/marca.json > vozes_fixas`.

Vozes pt-BR boas da biblioteca do ElevenLabs (shared voices): veja a tabela `VOZ` em `lote/lib.py`.
As pastas de pack ficam fora do git (cada pessoa tem as suas); só este LEIA-ME vai junto.
