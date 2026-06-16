# YouTube Trend Scripter

**Skill para Claude Code / Manus** que automatiza a pesquisa de vídeos em alta no YouTube dentro do nicho de tributação/impostos e reembala o conteúdo em roteiros originais prontos para teleprompter.

## O que faz

1. **Busca vídeos em alta** no nicho tributário (últimos 7-14 dias)
2. **Extrai a transcrição** do vídeo escolhido (3 métodos de fallback)
3. **Gera um roteiro original** baseado nos tópicos do vídeo, formatado para teleprompter

## Instalação no Claude Code

```bash
git clone https://github.com/SEU_USUARIO/youtube-trend-scripter.git
cp -r youtube-trend-scripter /home/ubuntu/skills/youtube-trend-scripter
```

### Dependências

```bash
pip3 install youtube-transcript-api
```

### Opcional: YouTube Data API (resultados mais precisos)

```bash
export YOUTUBE_API_KEY="sua-chave-aqui"
```

## Uso

### Buscar tendências da semana
```
"Busque vídeos em alta no nicho de reforma tributária desta semana"
```

### Gerar roteiro a partir de um vídeo
```
"Gere um roteiro baseado no vídeo https://www.youtube.com/watch?v=XXXXX"
```

### Fluxo completo
```
"Faça o fluxo completo para vídeos sobre Simples Nacional"
```

## Estrutura

```
youtube-trend-scripter/
├── SKILL.md                          # Instruções do skill
├── scripts/
│   ├── search_trending.py            # Busca vídeos em alta
│   └── get_transcript.py             # Extrai transcrições
├── references/
│   └── teleprompter_framework.md     # Regras de formatação para teleprompter
└── templates/
    └── script_template.md            # Estrutura padrão do roteiro
```

## Nicho Configurado

- Tributação, impostos, reforma tributária
- IRPF, IRPJ, Simples Nacional, MEI
- Planejamento tributário, gestão fiscal
- Público: empreendedores, contadores, contribuintes

## Licença

MIT
