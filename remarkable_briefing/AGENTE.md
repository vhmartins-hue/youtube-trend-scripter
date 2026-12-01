# Briefing diário para o reMarkable — instruções do agente

Roda todo dia de manhã (tarefa agendada). Gera um PDF no formato da tela do
reMarkable 2 com: **o que está bombando no nicho tributário/MEI**, **notícias**,
**ideias de vídeo** e **previsão do tempo de Mogi das Cruzes e Campos do Jordão**.
Entrega na pasta do Google Drive que o reMarkable lê pela integração nativa.

- Pasta no Drive: **reMarkable - Briefing Diário** (id `1jbjq7a_Dr46pSbdXHOTy5Nx1GnSOxq6O`)
- Nome do arquivo: `Briefing AAAA-MM-DD (dia-da-semana).pdf`
- Fuso: America/Sao_Paulo. Público e tom: ver `../SKILL.md` e a skill `radar-concorrentes`.

## Passo a passo

1. **Tempo**: `python3 weather.py > out/clima.json`. Não edite os números. Se as
   duas fontes falharem, siga sem o bloco (o PDF mostra "previsão indisponível").

2. **Tendências (vidIQ, orçamento de até 6 chamadas, ~30 créditos/dia)**, sempre
   `language/videoTitleLanguage = "pt"` e janela dos **últimos 7 dias**:
   - `vidiq_trending_videos` long, `titleQuery="MEI imposto empresa nota fiscal"`, `sortBy="recentVph"`, limit 10
   - `vidiq_trending_videos` short, `titleQuery="MEI imposto Pix Receita"`, `sortBy="recentVph"`, limit 8
   - `vidiq_outliers` long, `keyword="imposto MEI empresa reforma tributária"`, `publishedWithin="thisWeek"`, limit 10
   - Opcional: mais 1–2 buscas se o dia vier fraco (ex.: "Simples Nacional", "Pix CPF").
   - **Filtrar fora:** concursos públicos (Auditor/Analista da Receita), política
     partidária, vídeos sem ponte com CNPJ/dinheiro do empreendedor.
   - Concorrentes do Cluster A (O Primo Rico, Jovens de Negócios, Dinheiro Com Você,
     Claudio Dantas): se algum aparecer nos resultados, destaque no campo `sinal`.
     (Os handles não resolvem direto no `vidiq_outliers`; não gaste crédito
     resolvendo IDs no briefing diário, porque isso é trabalho do radar semanal.)

3. **Notícias (WebSearch)**: 1–2 buscas sobre Receita Federal / reforma tributária /
   MEI / Simples / Pix **da semana**. Só entra notícia com data verificável dos
   últimos 7 dias, ou marcada com a data real. Nunca invente nem "atualize" fatos.

4. **Montar `out/briefing.json`** no esquema descrito em `render_pdf.py`:
   - `recomendacao`: 2–3 frases: o tema do dia e por quê (sinal cruzado vale mais).
   - `longos` (3–5) e `shorts` (2–3): título, canal, inscritos, views, `sinal`
     (views/hora, breakout x), link `youtu.be/ID`, e **`angulo`**: o ângulo Caqui
     Roxo em 1 linha (sintoma de dinheiro desorganizado no CNPJ).
   - `noticias` (2–4) e `ideias` (3, com `formato`: longo principal / longo-resposta / Short).
   - `rodape`: fontes usadas, créditos vidIQ gastos, o que falhou.
   - Métrica que não veio de uma fonte não entra.

5. **PDF**: `python3 render_pdf.py out/briefing.json "out/Briefing AAAA-MM-DD.pdf"`.
   Confira se gerou e tem ≥2 páginas.

6. **Entrega no Drive**: `create_file` com `parentId` da pasta acima,
   `contentMimeType="application/pdf"`, `disableConversionToGoogleType=true` e
   `base64Content="sha256:<hash>:<caminho absoluto>"` (hash via `sha256sum`).
   Antes, `search_files` na pasta: se já existir o arquivo de hoje, não duplique.

7. **Limpeza**: mantenha só os 14 briefings mais recentes na pasta (mande os mais
   antigos para a lixeira com `trash_file`, só os que este agente criou).

8. Termine com um resumo de 3 linhas: tema do dia, tempo resumido, link do arquivo.

## No reMarkable
Menu ☰ → **Integrações → Google Drive → reMarkable - Briefing Diário** → tocar no
PDF do dia para importar. A última página é pautada para anotar à mão.
