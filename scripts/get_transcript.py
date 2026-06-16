#!/usr/bin/env python3
"""
get_transcript.py - Extrai a transcrição de um vídeo do YouTube.

Uso:
    python3 get_transcript.py VIDEO_ID
    python3 get_transcript.py "https://www.youtube.com/watch?v=XXXXX"

Métodos (em ordem de prioridade):
    1. youtube-transcript-api (gratuito, pode ser bloqueado por IP de cloud)
    2. yt-dlp para extrair legendas (requer yt-dlp instalado)
    3. manus-analyze-video (fallback usando análise de vídeo por IA)

Saída: JSON com a transcrição completa em texto.
"""

import sys
import os
import json
import subprocess
import tempfile


def extract_video_id(input_str):
    """Extrai o ID do vídeo de uma URL ou retorna o ID diretamente."""
    if "v=" in input_str:
        return input_str.split("v=")[1].split("&")[0]
    elif "youtu.be/" in input_str:
        return input_str.split("youtu.be/")[1].split("?")[0]
    elif "shorts/" in input_str:
        return input_str.split("shorts/")[1].split("?")[0]
    return input_str


def method_youtube_transcript_api(video_id):
    """Método 1: youtube-transcript-api."""
    try:
        from youtube_transcript_api import YouTubeTranscriptApi
        
        api = YouTubeTranscriptApi()
        
        # Tenta português primeiro, depois inglês, depois qualquer idioma
        transcript = None
        for langs in [['pt', 'pt-BR'], ['en'], None]:
            try:
                if langs:
                    transcript = api.fetch(video_id, languages=langs)
                else:
                    transcript = api.fetch(video_id)
                break
            except Exception:
                continue
        
        if not transcript:
            return None
        
        # Formatar como texto corrido
        text_parts = [entry.text for entry in transcript]
        full_text = " ".join(text_parts)
        
        # Versão com timestamps
        timestamped = []
        for entry in transcript:
            minutes = int(entry.start // 60)
            seconds = int(entry.start % 60)
            timestamped.append(f"[{minutes:02d}:{seconds:02d}] {entry.text}")
        
        return {
            "success": True,
            "video_id": video_id,
            "method": "youtube-transcript-api",
            "transcript_text": full_text,
            "transcript_timestamped": "\n".join(timestamped),
            "word_count": len(full_text.split()),
            "duration_minutes": round(transcript[-1].start / 60, 1) if transcript else 0
        }
        
    except Exception as e:
        return None


def method_ytdlp(video_id):
    """Método 2: yt-dlp para extrair legendas."""
    try:
        url = f"https://www.youtube.com/watch?v={video_id}"
        
        with tempfile.TemporaryDirectory() as tmpdir:
            # Tentar baixar legendas em pt ou en
            cmd = [
                "yt-dlp", "--skip-download",
                "--write-subs", "--write-auto-subs",
                "--sub-langs", "pt,pt-BR,en",
                "--sub-format", "vtt",
                "-o", f"{tmpdir}/%(id)s.%(ext)s",
                url
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            
            # Procurar arquivo de legenda gerado
            import glob
            vtt_files = glob.glob(f"{tmpdir}/*.vtt")
            
            if not vtt_files:
                return None
            
            # Ler e parsear o VTT
            with open(vtt_files[0], 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Extrair texto do VTT (remover timestamps e metadados)
            import re
            lines = content.split('\n')
            text_lines = []
            for line in lines:
                line = line.strip()
                # Pular linhas de timestamp, WEBVTT header, e linhas vazias
                if not line or line.startswith('WEBVTT') or '-->' in line or line.startswith('NOTE'):
                    continue
                if re.match(r'^\d+$', line):  # Números de sequência
                    continue
                # Remover tags HTML
                line = re.sub(r'<[^>]+>', '', line)
                if line and line not in text_lines[-1:]:  # Evitar duplicatas consecutivas
                    text_lines.append(line)
            
            full_text = " ".join(text_lines)
            
            return {
                "success": True,
                "video_id": video_id,
                "method": "yt-dlp",
                "transcript_text": full_text,
                "transcript_timestamped": "(timestamps não disponíveis via yt-dlp)",
                "word_count": len(full_text.split()),
                "duration_minutes": 0  # Não disponível sem parse completo
            }
            
    except Exception as e:
        return None


def method_manus_analyze(video_id):
    """Método 3: manus-analyze-video (fallback IA)."""
    try:
        url = f"https://www.youtube.com/watch?v={video_id}"
        prompt = "Transcreva o conteúdo falado neste vídeo da forma mais completa possível, em português. Inclua todos os pontos principais discutidos, na ordem em que aparecem."
        
        result = subprocess.run(
            ["manus-analyze-video", url, prompt],
            capture_output=True, text=True, timeout=180
        )
        
        if result.returncode != 0:
            return None
        
        output = result.stdout.strip()
        
        # O manus-analyze-video salva resultado em arquivo - tentar ler
        import re
        file_match = re.search(r'saved to: (.+\.txt)', output)
        if file_match:
            filepath = file_match.group(1).strip()
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    text = f.read().strip()
            except Exception:
                text = output
        else:
            # Extrair o conteúdo útil (pular linhas de status)
            lines = output.split('\n')
            content_lines = [l for l in lines if not l.startswith('Starting') 
                           and not l.startswith('Submitting') 
                           and not l.startswith('Task submitted')
                           and not l.startswith('[') 
                           and not l.startswith('Full analysis')]
            text = '\n'.join(content_lines).strip()
        
        if not text or len(text) < 50:
            return None
        
        return {
            "success": True,
            "video_id": video_id,
            "method": "manus-analyze-video (resumo por IA)",
            "transcript_text": text,
            "transcript_timestamped": "(não disponível - gerado por IA)",
            "word_count": len(text.split()),
            "duration_minutes": 0,
            "note": "Esta transcrição foi gerada por IA e pode não ser literal. Use como base para entender os tópicos abordados."
        }
        
    except Exception as e:
        return None


def get_transcript(video_id):
    """Tenta extrair a transcrição usando múltiplos métodos."""
    
    # Método 1: youtube-transcript-api
    result = method_youtube_transcript_api(video_id)
    if result:
        return result
    
    # Método 2: yt-dlp
    result = method_ytdlp(video_id)
    if result:
        return result
    
    # Método 3: manus-analyze-video
    result = method_manus_analyze(video_id)
    if result:
        return result
    
    # Nenhum método funcionou
    return {
        "success": False,
        "video_id": video_id,
        "error": "Não foi possível extrair a transcrição por nenhum método. Possíveis causas: IP bloqueado pelo YouTube, vídeo sem legendas, ou vídeo privado.",
        "suggestion": "Tente usar o manus-analyze-video diretamente ou acesse o vídeo manualmente para copiar a transcrição."
    }


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(json.dumps({"success": False, "error": "Video ID or URL required"}, ensure_ascii=False))
        sys.exit(1)

    video_id = extract_video_id(sys.argv[1])
    result = get_transcript(video_id)
    print(json.dumps(result, ensure_ascii=False))
