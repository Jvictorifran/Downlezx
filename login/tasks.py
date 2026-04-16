import os
import yt_dlp
from celery import shared_task

@shared_task(bind=True)
def download_playlist(self, url_playlist, format_type='mp4'):
    """
    Realiza o download de uma playlist com o yt-dlp.
    Acompanha e propaga estado para visualização no frontend.
    """
    target_dir = 'downloads_mp3' if format_type == 'mp3' else 'downloads'
    if not os.path.exists(target_dir):
        os.makedirs(target_dir)

    self.update_state(state='PROGRESS', meta={'message': 'Analisando a playlist (isso pode levar alguns segundos)...', 'current': 0, 'total': 0})
    
    opts_leitura = {
        'extract_flat': True,
        'quiet': True,
        'cookiefile': 'cookies.txt', # Mantém seus cookies
        'ignoreerrors': True,
    }

    try:
        with yt_dlp.YoutubeDL(opts_leitura) as ydl:
            info_dict = ydl.extract_info(url_playlist, download=False)
            
            if 'entries' in info_dict:
                videos = list(info_dict['entries'])
                titulo_playlist = info_dict.get('title', 'Playlist')
            else:
                videos = [info_dict]
                titulo_playlist = info_dict.get('title', 'Vídeo único')
                
    except Exception as e:
        # Repassa o erro de volta pro frontend
        self.update_state(state='FAILURE', meta={'message': f'Erro ao ler a playlist: {str(e)}'})
        raise Exception(f"Erro ao ler a playlist: {str(e)}")

    total_videos = len(videos)
    sucessos = 0
    erros = 0

    self.update_state(state='PROGRESS', meta={
        'message': f'Playlist "{titulo_playlist}" ({total_videos} item(s)) em processamento.',
        'current': 0,
        'total': total_videos
    })

    for i, video in enumerate(videos):
        if not video:
            erros += 1
            self.update_state(state='PROGRESS', meta={
                'message': f'Item {i+1}: Indisponível ou privado - Pulando.',
                'current': i + 1,
                'total': total_videos
            })
            continue

        url_video = video.get('url') or video.get('webpage_url')
        titulo = video.get('title', 'Sem titulo')
        prefixo = f"{i+1:02d}"

        self.update_state(state='PROGRESS', meta={
            'message': f'Baixando {prefixo}/{total_videos}: {titulo}',
            'current': i + 1,
            'total': total_videos
        })

        if format_type == 'mp3':
            ydl_opts_download = {
                'format': 'bestaudio/best',
                'outtmpl': f'{target_dir}/{prefixo} - %(title)s.%(ext)s',
                'cookiefile': 'cookies.txt',
                'quiet': True,
                'no_warnings': True,
                'postprocessors': [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': '192',
                }],
            }
        else:
            ydl_opts_download = {
                'format': 'bestvideo+bestaudio/best',
                'outtmpl': f'{target_dir}/{prefixo} - %(title)s.%(ext)s',
                'merge_output_format': 'mp4',
                'cookiefile': 'cookies.txt',
                'quiet': True,
                'no_warnings': True,
            }

        try:
            with yt_dlp.YoutubeDL(ydl_opts_download) as ydl:
                ydl.download([url_video])
            sucessos += 1
        except Exception as e:
            erros += 1
            # O sistema silenciosamente ignora a falha pro usuário não travar o loop todo.

    resultado_final = f"Finalizado! Baixados: {sucessos} | Falhas/Removidos: {erros}"
    return {
        'message': resultado_final,
        'sucessos': sucessos,
        'erros': erros,
        'total': total_videos
    }
