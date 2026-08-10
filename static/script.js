let abaAtiva = 'emprego';
let filtroHistorico = 'todos';

document.addEventListener('DOMContentLoaded', () => {
    // Elementos
    const searchForm = document.getElementById('searchForm');
    const btnBuscar = document.getElementById('btnBuscar');
    const spinner = document.getElementById('spinner');
    const btnText = btnBuscar.querySelector('.btn-text');
    const btnIcon = btnBuscar.querySelector('.btn-icon');
    const resultCard = document.getElementById('resultCard');
    const resultContent = document.getElementById('resultContent');
    const resultBadge = document.getElementById('resultBadge');
    const iaBadge = document.getElementById('iaBadge');
    const rawCard = document.getElementById('rawCard');
    const rawList = document.getElementById('rawList');
    const historyList = document.getElementById('historyList');
    const btnAtualizarHistorico = document.getElementById('btnAtualizarHistorico');
    const modal = document.getElementById('modal');
    const btnCloseModal = document.getElementById('btnCloseModal');
    const modalBody = document.getElementById('modalBody');
    const labelCargo = document.getElementById('labelCargo');
    const cargoInput = document.getElementById('cargo');
    const iaAtivaText = document.getElementById('iaAtivaText');

    // Verifica status das IAs
    verificarStatus();

    // Event listeners
    searchForm.addEventListener('submit', handleSubmit);
    btnAtualizarHistorico.addEventListener('click', () => carregarHistorico());
    btnCloseModal.addEventListener('click', fecharModal);
    modal.addEventListener('click', (e) => { if (e.target === modal) fecharModal(); });

    // Carrega histórico inicial
    carregarHistorico();

    // ============================================
    // TABS
    // ============================================

    window.switchTab = function(tab) {
        abaAtiva = tab;

        // Atualiza botões
        document.querySelectorAll('.tab-btn').forEach(btn => {
            btn.classList.toggle('active', btn.dataset.tab === tab);
        });

        // Atualiza formulário
        document.getElementById('categoria').value = tab;

        if (tab === 'emprego') {
            labelCargo.textContent = '📌 Qual cargo você procura?';
            cargoInput.placeholder = 'ex: backend python, frontend react, product manager';
        } else {
            labelCargo.textContent = '📌 Qual tipo de projeto freelance?';
            cargoInput.placeholder = 'ex: website wordpress, logo design, tradução inglês';
        }

        // Limpa resultados anteriores
        resultCard.classList.add('hidden');
        rawCard.classList.add('hidden');
    };

    window.filterHistory = function(filtro) {
        filtroHistorico = filtro;

        document.querySelectorAll('.filter-btn').forEach(btn => {
            btn.classList.toggle('active', btn.dataset.filter === filtro);
        });

        carregarHistorico(filtro);
    };

    // ============================================
    // STATUS
    // ============================================

    async function verificarStatus() {
        try {
            const response = await fetch('/api/status');
            const data = await response.json();

            const ollamaEl = document.getElementById('statusOllama');
            const groqEl = document.getElementById('statusGroq');

            ollamaEl.classList.toggle('online', data.ollama);
            ollamaEl.classList.toggle('offline', !data.ollama);

            groqEl.classList.toggle('online', data.groq_configurada);
            groqEl.classList.toggle('offline', !data.groq_configurada);

            if (data.ia_ativa === 'ollama') {
                iaAtivaText.textContent = 'Ollama (local)';
            } else if (data.ia_ativa === 'groq') {
                iaAtivaText.textContent = 'Groq API';
            } else {
                iaAtivaText.textContent = 'Nenhuma — configure uma IA';
            }

        } catch (e) {
            iaAtivaText.textContent = 'Erro ao verificar';
        }
    }

    // ============================================
    // BUSCA
    // ============================================

    async function handleSubmit(e) {
        e.preventDefault();

        const cargo = document.getElementById('cargo').value.trim();
        const local = document.getElementById('local').value.trim() || 'remoto';
        const criterios = document.getElementById('criterios').value.trim();
        const categoria = document.getElementById('categoria').value;
        const ia = document.getElementById('selectIA').value;

        if (!cargo) {
            alert('📌 Informe o cargo ou projeto!');
            return;
        }

        setLoading(true);
        resultCard.classList.add('hidden');
        rawCard.classList.add('hidden');

        try {
            const response = await fetch('/api/buscar', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ cargo, local, criterios, categoria, ia })
            });

            const data = await response.json();

            if (data.sucesso) {
                resultCard.classList.remove('hidden');
                resultBadge.className = 'badge success';
                resultBadge.textContent = data.mensagem;
                iaBadge.textContent = '🧠 ' + data.ia_usada;
                resultContent.textContent = data.analise;

                if (data.vagas_raw && data.vagas_raw.length > 0) {
                    rawCard.classList.remove('hidden');
                    rawList.innerHTML = data.vagas_raw.map(v => `
                        <div class="raw-item">
                            <div class="raw-item-number">${v.numero}</div>
                            <div class="raw-item-title">${escapeHtml(v.titulo)}</div>
                            <a href="${v.link}" target="_blank" class="raw-item-link">${v.link}</a>
                            <div class="raw-item-summary">${escapeHtml(v.resumo)}</div>
                        </div>
                    `).join('');
                }

                carregarHistorico(filtroHistorico);

            } else {
                resultCard.classList.remove('hidden');
                resultBadge.className = 'badge error';
                resultBadge.textContent = 'Sem resultados';
                iaBadge.textContent = '';
                resultContent.textContent = data.mensagem || 'Nenhuma oportunidade encontrada.';
            }

        } catch (error) {
            resultCard.classList.remove('hidden');
            resultBadge.className = 'badge error';
            resultBadge.textContent = 'Erro';
            iaBadge.textContent = '';
            resultContent.textContent = '❌ Erro ao conectar com o servidor. Verifique se o Flask está rodando.';
        } finally {
            setLoading(false);
        }
    }

    function setLoading(loading) {
        btnBuscar.disabled = loading;
        if (loading) {
            spinner.classList.remove('hidden');
            btnText.textContent = 'Buscando...';
            btnIcon.classList.add('hidden');
        } else {
            spinner.classList.add('hidden');
            btnText.textContent = 'Buscar';
            btnIcon.classList.remove('hidden');
        }
    }

    // ============================================
    // HISTÓRICO
    // ============================================

    async function carregarHistorico(filtro = 'todos') {
        historyList.innerHTML = '<p class="empty-state">🔄 Carregando...</p>';

        try {
            const url = filtro === 'todos' ? '/api/historico' : `/api/historico?categoria=${filtro}`;
            const response = await fetch(url);
            const data = await response.json();

            if (!data.historico || data.historico.length === 0) {
                historyList.innerHTML = '<p class="empty-state">📭 Nenhuma busca encontrada.</p>';
                return;
            }

            historyList.innerHTML = data.historico.map(h => `
                <div class="history-item" data-arquivo="${h.arquivo}">
                    <div class="history-item-info">
                        <span class="history-item-cat ${h.categoria}">${h.categoria === 'emprego' ? '💼 Emprego' : '💻 Freelance'}</span>
                        <span class="history-item-date">📅 ${h.data}</span>
                        <span class="history-item-title">${escapeHtml(h.cargo || 'Busca')}</span>
                        <span class="history-item-meta">📍 ${escapeHtml(h.local || 'N/A')}</span>
                    </div>
                    <span class="history-item-arrow">›</span>
                </div>
            `).join('');

            document.querySelectorAll('.history-item').forEach(item => {
                item.addEventListener('click', () => verHistorico(item.dataset.arquivo));
            });

        } catch (error) {
            historyList.innerHTML = '<p class="empty-state">❌ Erro ao carregar histórico.</p>';
        }
    }

    async function verHistorico(arquivo) {
        try {
            const response = await fetch(`/api/historico/${encodeURIComponent(arquivo)}`);
            const data = await response.json();

            if (data.erro) {
                alert(data.erro);
                return;
            }

            modalBody.textContent = data.conteudo;
            modal.classList.remove('hidden');
            document.body.style.overflow = 'hidden';

        } catch (error) {
            alert('❌ Erro ao abrir o histórico.');
        }
    }

    function fecharModal() {
        modal.classList.add('hidden');
        document.body.style.overflow = '';
    }

    function escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }
});
