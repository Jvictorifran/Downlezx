import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from celery.result import AsyncResult
from .tasks import download_playlist

@csrf_exempt
def api_start_download(request):
    """
    Recebe a requisição (AJAX) com URL e formato,
    e devolve o ID da tarefa enviada pro Celery.
    """
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            url = data.get('url')
            format_type = data.get('format', 'mp4')
            
            if not url:
                return JsonResponse({'error': 'A URL é obrigatória'}, status=400)
            
            # Executa a tarefa em backgroud
            task = download_playlist.delay(url, format_type)
            return JsonResponse({'task_id': task.id, 'status': 'Tarefa processando na fila!'})
            
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
            
    return JsonResponse({'error': 'Use o método POST'}, status=405)


def api_task_status(request, task_id):
    """
    Verifica no Redis (via Celery) o status da tarefa em tempo real.
    """
    task = AsyncResult(task_id)
    response_data = {
        'state': task.state,
    }
    
    if task.state == 'PENDING':
        response_data['message'] = 'Aguardando inicialização do worker...'
        response_data['current'] = 0
        response_data['total'] = 0
    elif task.state == 'PROGRESS':
        response_data['message'] = task.info.get('message', 'Processando...')
        response_data['current'] = task.info.get('current', 0)
        response_data['total'] = task.info.get('total', 0)
    elif task.state == 'SUCCESS':
        response_data['message'] = task.info.get('message', 'Concluído!')
        response_data['sucessos'] = task.info.get('sucessos', 0)
        response_data['total'] = task.info.get('total', 0)
    elif task.state == 'FAILURE':
        response_data['message'] = task.info.get('message', str(task.info))
        response_data['current'] = 0
        response_data['total'] = 0
    else:
        response_data['message'] = 'Processando...'

    return JsonResponse(response_data)
