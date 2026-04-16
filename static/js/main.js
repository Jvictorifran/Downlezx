let currentFormat = 'mp4';

        // Toggle Logic para MP4/MP3
        function setFormat(format) {
            currentFormat = format;
            const selector = document.getElementById('format-selector');
            const btns = document.querySelectorAll('.format-btn');
            
            if (format === 'mp3') {
                selector.classList.add('mp3-active');
                btns[0].classList.remove('active');
                btns[1].classList.add('active');
            } else {
                selector.classList.remove('mp3-active');
                btns[1].classList.remove('active');
                btns[0].classList.add('active');
            }
        }

        // Focus State Logic para o Input
        const inputElement = document.getElementById('link-input');
        const inputGroup = document.getElementById('input-group');

        inputElement.addEventListener('focus', () => {
            inputGroup.classList.add('focused');
        });

        inputElement.addEventListener('blur', () => {
            inputGroup.classList.remove('focused');
        });

        // AJAX Polling Logic para Downloads em Backgroud via Celery
        const ctaBtn = document.getElementById('cta-btn');
        const progressContainer = document.getElementById('progress-container');
        const progressText = document.getElementById('progress-text');
        const progressBar = document.getElementById('progress-bar');
        let pollingInterval = null;

        ctaBtn.addEventListener('click', async () => {
            const url = inputElement.value.trim();
            if(!url) {
                alert("Por favor, cole um link válido do YouTube.");
                return;
            }

            // Mudar UI para estado "Carregando"
            ctaBtn.style.display = 'none';
            progressContainer.style.display = 'block';
            progressText.innerText = "Enviando tarefa para a fila...";
            progressBar.style.width = '5%';

            try {
                // Iniciar a Task
                const response = await fetch('/api/download/', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({ url: url, format: currentFormat })
                });
                
                const data = await response.json();

                if(response.ok && data.task_id) {
                    // Task iniciada com sucesso. Iniciar o polling!
                    startPolling(data.task_id);
                } else {
                    throw new Error(data.error || "Erro desconhecido ao iniciar o download.");
                }

            } catch(e) {
                handleError(e.message);
            }
        });

        function startPolling(taskId) {
            pollingInterval = setInterval(async () => {
                try {
                    const response = await fetch(`/api/download/${taskId}/status/`);
                    const data = await response.json();
                    
                    // Atualizar mensagens e barra
                    let pct = 5;
                    if(data.total > 0) {
                        pct = Math.max(5, Math.round((data.current / data.total) * 100));
                    }
                    if(data.state === 'SUCCESS') pct = 100;

                    progressBar.style.width = `${pct}%`;
                    progressText.innerText = data.message;

                    // Lidar com Conclusão ou Falha
                    if (data.state === 'SUCCESS' || data.state === 'FAILURE') {
                        clearInterval(pollingInterval);
                        setTimeout(() => {
                            // Voltar botao
                            ctaBtn.style.display = 'flex';
                            progressContainer.style.display = 'none';
                            progressBar.style.width = '0%';
                            inputElement.value = '';
                        }, 5000); // mostrar o resultado final por 5 segundos antes de resetar a UI
                    }

                } catch(e) {
                    console.error("Erro no polling", e);
                }
            }, 1000); // a cada 1 segundo
        }

        function handleError(msg) {
            alert("Falha: " + msg);
            ctaBtn.style.display = 'flex';
            progressContainer.style.display = 'none';
            progressBar.style.width = '0%';
        }
