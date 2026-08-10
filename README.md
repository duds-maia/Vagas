# 🤖 Chatbot de Vagas v2.0 — Emprego & Freelance

Busca inteligente com duas abas: **Vagas de Emprego** e **Projetos Freelance**.
Usa IA local (Ollama) ou API gratuita (Groq) para analisar e filtrar oportunidades.

---

## ✨ Funcionalidades

- 💼 **Aba Emprego** — LinkedIn, Gupy, GeekHunter, Programathor, Trampos, Revelo, APInfo, VagasPraJr
- 💻 **Aba Freelance** — Workana, 99Freelas, Upwork, Freelancer, Fiverr
- 🧠 **Duas IAs** — Ollama (local, rápido) ou Groq API (online, sempre disponível)
- 📁 **Histórico** — buscas salvas automaticamente, com filtros por categoria
- 📱 **Acesso na rede** — funciona no celular se estiver na mesma Wi-Fi

---

## 🚀 Como usar localmente

### 1. Instalar dependências

```bash
pip install -r requirements.txt
```

### 2. Configurar IA (escolha uma)

**Opção A — Ollama (recomendado para você):**
```bash
ollama pull llama3.2
```

**Opção B — Groq API (para outras pessoas usarem):**
1. Acesse [console.groq.com](https://console.groq.com)
2. Crie uma conta gratuita
3. Gere uma API Key
4. No terminal, antes de rodar o app:
```bash
# Windows
set GROQ_API_KEY=sua_chave_aqui

# Mac/Linux
export GROQ_API_KEY=sua_chave_aqui
```

### 3. Rodar o servidor

```bash
python app.py
```

Acesse: **http://localhost:5000**

Para acessar do celular na mesma Wi-Fi: **http://SEU_IP:5000**

---

## 🌐 Como hospedar online (para outras pessoas usarem)

### Render.com (gratuito)

1. Crie conta em [render.com](https://render.com)
2. New → Web Service → Connect your repo (GitHub)
3. Configure:
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn app:app`
   - **Environment Variable:** `GROQ_API_KEY` = sua chave
4. Deploy!

> ⚠️ Plano gratuito "dorme" após inatividade. Primeiro acesso pode demorar 30s.

---

## 🛠️ Tecnologias

- Python + Flask
- HTML5 + CSS3 + JavaScript vanilla
- Ollama (Llama 3.2 local) ou Groq API
- DuckDuckGo (ddgs)

---

## 📝 Notas

- Ollama só funciona no PC onde está instalado
- Groq API tem limite de 20 requisições/minuto no plano gratuito
- DuckDuckGo pode bloquear requests em massa — use com moderação
