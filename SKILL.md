---
name: youtube-trend-scripter
description: "Sistema automatizado para o nicho de tributação/impostos que busca vídeos em alta no YouTube na última semana, transcreve os melhores e reembala o conteúdo em roteiros originais prontos para teleprompter. Use quando o usuário pedir para buscar tendências, vídeos em alta ou reescrever roteiros de vídeos de concorrentes. NICHO OBRIGATÓRIO: Tributação, impostos, reforma tributária, IRPF, IRPJ, Simples Nacional."
---

# YouTube Trend Scripter (Nicho Tributário)

## ⚠️ NICHO E PÚBLICO OBRIGATÓRIO

Todo conteúdo gerado por este skill deve estar estritamente alinhado ao nicho do usuário Vitor (Grupo Girassol / Caquiroxo):

- **Nicho principal:** Tributação, impostos, taxas, política tributária e reforma tributária no Brasil
- **Público-alvo:** Empreendedores, donos de empresa (MEI, ME, EPP), contadores, gestores financeiros e pessoas físicas preocupadas com carga tributária
- **Tom:** Consultivo, educativo, com dados e referências legais reais. Neutro em gênero. Posicionamento como 'consultor de bolso' / 'guru'.

---

Este skill é um pipeline completo que busca o que está funcionando AGORA no YouTube dentro do seu nicho, analisa os vídeos vencedores e cria um roteiro totalmente novo e original com base nos mesmos tópicos de interesse, pronto para ser lido no teleprompter.

## Como Usar (Comandos)

### 1. Buscar Tendências da Semana
```
"Busque vídeos em alta no nicho de [tópico, ex: Reforma Tributária] desta semana"
```
**O que o agente fará:**
1. Executará o script `search_trending.py` para buscar vídeos com muitas visualizações nos últimos 7-14 dias.
2. Apresentará uma lista dos 5 melhores vídeos encontrados com título, visualizações e link.
3. Perguntará qual deles você quer usar como base para o seu roteiro.

### 2. Gerar Roteiro a partir de um Vídeo
```
"Gere um roteiro baseado no vídeo [URL ou ID do vídeo]"
```
**O que o agente fará:**
1. Executará o script `get_transcript.py` para baixar a transcrição do vídeo escolhido.
2. Analisará a estrutura do vídeo original (Hook, Conteúdo, Retenção).
3. Reescreverá o conteúdo criando um **roteiro original** adaptado para a voz do Caquiroxo.
4. Entregará o roteiro formatado para teleprompter com notas de produção.

### 3. Fluxo Completo (Pesquisa + Roteiro)
```
"Faça o fluxo completo para vídeos sobre [Simples Nacional]"
```
O agente fará a pesquisa, escolherá o vídeo com melhor performance (maior taxa de visualizações/inscritos) e gerará o roteiro automaticamente.

## Arquitetura do Skill

- `scripts/search_trending.py`: Busca vídeos recentes via YouTube Data API (requer YOUTUBE_API_KEY) ou scraping (fallback).
- `scripts/get_transcript.py`: Extrai a transcrição usando `youtube-transcript-api`.
- `references/teleprompter_framework.md`: Regras de formatação e pacing para leitura fluida no teleprompter.
- `templates/script_template.md`: Estrutura padrão do roteiro (Hook, Intro, Desenvolvimento, CTA).

## Instruções para o Agente (Como Executar)

Quando o usuário invocar este skill:

1. **Se o usuário pediu para buscar tendências:**
   - Use a ferramenta `shell` para executar: `python3 /home/ubuntu/skills/youtube-trend-scripter/scripts/search_trending.py "termo de busca"`
   - Analise o JSON de saída e apresente os resultados ao usuário de forma clara.

2. **Se o usuário pediu o roteiro (já tendo um URL):**
   - Extraia o ID do vídeo da URL.
   - Use a ferramenta `shell` para executar: `python3 /home/ubuntu/skills/youtube-trend-scripter/scripts/get_transcript.py VIDEO_ID`
   - Leia o arquivo `references/teleprompter_framework.md` para entender como formatar.
   - Leia o arquivo `templates/script_template.md` para a estrutura.
   - Gere o roteiro e salve em um arquivo `.md` para entregar ao usuário.

## Requisitos de Instalação

Para funcionar corretamente, o ambiente precisa ter:
```bash
pip3 install youtube-transcript-api google-api-python-client isodate
```
*(O agente deve instalar essas dependências silenciosamente na primeira execução se não estiverem presentes).*
