from flask import Flask, render_template, request, jsonify
from ddgs import DDGS
import requests
import os
from datetime import datetime

app = Flask(__name__)

# ============================================================
# CONFIGURAÇÕES
# ============================================================

# IA: Ollama (local) ou Groq (API gratuita)
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL = "llama-3.2-3b-preview"

OLLAMA_URL = "http://localhost:11434/api/generate"
OLLAMA_MODEL = "llama3.2"

# Sites por categoria
SITES_EMPREGO = [
    "linkedin.com/jobs",
    "gupy.io",
    "geekhunter.com.br",
    "programathor.com.br",
    "trampos.co",
    "revelo.com.br",
    "apinfo.com",
    "vagasprajr.com.br",
]

SITES_FREELANCE = [
    "workana.com",
    "99freelas.com.br",
    "upwork.com",
    "freelancer.com",
    "fiverr.com",
]

# ============================================================
# FUNÇÕES DE BUSCA
# ============================================================

def buscar_vagas(cargo, local, categoria="emprego", max_resultados=10):
    """Busca vagas no DuckDuckGo conforme a categoria."""

    sites = SITES_EMPREGO if categoria == "emprego" else SITES_FREELANCE
    sites_query = " OR ".join([f"site:{s}" for s in sites])

    query = f'"{cargo}" {local} {sites_query}'

    with DDGS() as ddgs:
        resultados = list(ddgs.text(query, max_results=max_resultados))

    return resultados


# ============================================================
# FUNÇÕES DE IA
# ============================================================

def detectar_ia_disponivel():
    """Detecta qual IA está disponível: ollama, groq ou nenhuma."""

    # Tenta Ollama
    try:
        r = requests.get("http://localhost:11434/api/tags", timeout=3)
        if r.status_code == 200:
            data = r.json()
            if any("llama3.2" in m.get("name", "") for m in data.get("models", [])):
                return "ollama"
    except:
        pass

    # Tenta Groq
    if GROQ_API_KEY:
        return "groq"

    return "nenhuma"


def analisar_com_ollama(vagas, criterios, categoria):
    """Análise via Ollama local."""

    if not vagas:
        return "❌ Nenhuma vaga foi encontrada para análise."

    texto_vagas = "\n\n---\n\n".join([
        f"#{i+1}\nTítulo: {v['title']}\nLink: {v['href']}\nResumo: {v['body'][:300]}..."
        for i, v in enumerate(vagas)
    ])

    tipo = "vagas de emprego" if categoria == "emprego" else "projetos freelance"

    prompt = f"""Você é um assistente especialista em busca de {tipo}. Analise as oportunidades abaixo e retorne APENAS as compatíveis.

CRITÉRIOS DO USUÁRIO:
{criterios}

INSTRUÇÕES:
- Avalie cada oportunidade contra os critérios
- Para as RELEVANTES, devolva:
  * Título
  * Link
  * Por que é compatível (seja específico)
  * Pontos de atenção
- Ignore as NÃO compatíveis (não mencione)
- Se nenhuma for compatível, diga "Nenhuma oportunidade encontrada com esses critérios"
- Formate de forma limpa e fácil de ler

OPORTUNIDADES ENCONTRADAS:
{texto_vagas}

SUA ANÁLISE:"""

    try:
        resposta = requests.post(
            OLLAMA_URL,
            json={"model": OLLAMA_MODEL, "prompt": prompt, "stream": False},
            timeout=120
        )
        resposta.raise_for_status()
        return resposta.json()["response"]
    except requests.exceptions.ConnectionError:
        return "❌ Ollama não está rodando."
    except requests.exceptions.Timeout:
        return "⏱️ Ollama demorou muito para responder."
    except Exception as e:
        return f"❌ Erro: {str(e)}"


def analisar_com_groq(vagas, criterios, categoria):
    """Análise via Groq API (gratuita)."""

    if not vagas:
        return "❌ Nenhuma vaga foi encontrada para análise."

    if not GROQ_API_KEY:
        return "❌ Chave da Groq API não configurada."

    texto_vagas = "\n\n---\n\n".join([
        f"#{i+1}\nTítulo: {v['title']}\nLink: {v['href']}\nResumo: {v['body'][:300]}..."
        for i, v in enumerate(vagas)
    ])

    tipo = "vagas de emprego" if categoria == "emprego" else "projetos freelance"

    prompt = f"""Você é um assistente especialista em busca de {tipo}. Analise as oportunidades e retorne APENAS as compatíveis.

CRITÉRIOS: {criterios}

INSTRUÇÕES:
- Avalie cada uma contra os critérios
- Para as RELEVANTES: título, link, por que é compatível, pontos de atenção
- Ignore as NÃO compatíveis
- Se nenhuma for compatível, avise claramente
- Formate de forma limpa

OPORTUNIDADES:
{texto_vagas}"""

    try:
        resposta = requests.post(
            GROQ_URL,
            headers={
                "Authorization": f"Bearer {GROQ_API_KEY}",
                "Content-Type": "application/json"
            },
            json={
                "model": GROQ_MODEL,
                "messages": [
                    {"role": "system", "content": "Você é um assistente de busca de oportunidades de trabalho."},
                    {"role": "user", "content": prompt}
                ],
                "temperature": 0.3,
                "max_tokens": 2048
            },
            timeout=60
        )
        resposta.raise_for_status()
        return resposta.json()["choices"][0]["message"]["content"]
    except requests.exceptions.HTTPError as e:
        if resposta.status_code == 401:
            return "❌ Chave da Groq API inválida."
        elif resposta.status_code == 429:
            return "⏱️ Limite de requisições da Groq atingido. Aguarde 1 minuto."
        return f"❌ Erro Groq: {resposta.status_code}"
    except Exception as e:
        return f"❌ Erro: {str(e)}"


def analisar_vagas(vagas, criterios, categoria, preferencia_ia="auto"):
    """Escolhe a melhor IA disponível e analisa."""

    ia = detectar_ia_disponivel()

    if preferencia_ia == "ollama" and ia == "ollama":
        return {"ia_usada": "Ollama (local)", "analise": analisar_com_ollama(vagas, criterios, categoria)}
    elif preferencia_ia == "groq" and ia in ["groq", "ollama"]:
        return {"ia_usada": "Groq API", "analise": analisar_com_groq(vagas, criterios, categoria)}
    elif ia == "ollama":
        return {"ia_usada": "Ollama (local)", "analise": analisar_com_ollama(vagas, criterios, categoria)}
    elif ia == "groq":
        return {"ia_usada": "Groq API", "analise": analisar_com_groq(vagas, criterios, categoria)}
    else:
        return {"ia_usada": "Nenhuma", "analise": "❌ Nenhuma IA disponível. Configure o Ollama local ou a chave da Groq API."}


# ============================================================
# HISTÓRICO
# ============================================================

def salvar_resultados(cargo, local, criterios, categoria, ia_usada, analise):
    """Salva a busca em arquivo de texto."""

    prefixo = "emprego" if categoria == "emprego" else "freela"
    nome_arquivo = f"{prefixo}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"

    conteudo = f"""BUSCA DE {categoria.upper()}
{'='*50}
Data: {datetime.now().strftime('%d/%m/%Y %H:%M')}

Cargo/Projeto: {cargo}
Local/Regime: {local}
Critérios: {criterios}
IA Utilizada: {ia_usada}

RESULTADO:
{analise}
"""

    with open(nome_arquivo, "w", encoding="utf-8") as f:
        f.write(conteudo)

    return nome_arquivo


def listar_historico(categoria=None):
    """Lista arquivos de histórico."""

    prefixos = ["emprego_", "freela_"] if not categoria else [f"{categoria}_"]
    arquivos = []

    for p in prefixos:
        arquivos += [f for f in os.listdir() if f.startswith(p) and f.endswith(".txt")]

    arquivos.sort(reverse=True)

    historico = []
    for arq in arquivos[:30]:
        data_str = arq.replace("emprego_", "").replace("freela_", "").replace(".txt", "")
        data_fmt = datetime.strptime(data_str, "%Y%m%d_%H%M%S").strftime("%d/%m/%Y %H:%M")
        cat = "emprego" if arq.startswith("emprego_") else "freela"

        with open(arq, "r", encoding="utf-8") as f:
            conteudo = f.read()

        cargo = ""
        local = ""
        for linha in conteudo.split("\n"):
            if "Cargo/Projeto:" in linha:
                cargo = linha.split(":", 1)[1].strip()
            if "Local/Regime:" in linha:
                local = linha.split(":", 1)[1].strip()

        historico.append({
            "arquivo": arq,
            "data": data_fmt,
            "categoria": cat,
            "cargo": cargo,
            "local": local,
            "conteudo": conteudo
        })

    return historico


# ============================================================
# ROTAS
# ============================================================

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/status")
def api_status():
    """Retorna o status das IAs disponíveis."""
    ia = detectar_ia_disponivel()
    return jsonify({
        "ollama": ia == "ollama",
        "groq": ia in ["groq", "ollama"],
        "groq_configurada": bool(GROQ_API_KEY),
        "ia_ativa": ia
    })


@app.route("/api/buscar", methods=["POST"])
def api_buscar():
    """Endpoint principal de busca."""

    dados = request.get_json()
    cargo = dados.get("cargo", "").strip()
    local = dados.get("local", "remoto").strip() or "remoto"
    criterios = dados.get("criterios", "").strip()
    categoria = dados.get("categoria", "emprego")
    preferencia_ia = dados.get("ia", "auto")

    if not cargo:
        return jsonify({"erro": "Cargo/Projeto é obrigatório"}), 400

    if categoria not in ["emprego", "freela"]:
        return jsonify({"erro": "Categoria inválida"}), 400

    # Busca
    vagas = buscar_vagas(cargo, local, categoria)

    if not vagas:
        return jsonify({
            "sucesso": False,
            "mensagem": "Nenhuma oportunidade encontrada. Tente termos mais genéricos.",
            "vagas_raw": [],
            "analise": "",
            "ia_usada": ""
        })

    # Análise com IA
    resultado_ia = analisar_vagas(vagas, criterios, categoria, preferencia_ia)

    # Salva
    nome_arquivo = salvar_resultados(cargo, local, criterios, categoria, resultado_ia["ia_usada"], resultado_ia["analise"])

    # Formata vagas
    vagas_formatadas = []
    for i, v in enumerate(vagas, 1):
        vagas_formatadas.append({
            "numero": i,
            "titulo": v["title"],
            "link": v["href"],
            "resumo": v["body"][:250] + "..."
        })

    return jsonify({
        "sucesso": True,
        "mensagem": f"{len(vagas)} oportunidades encontradas",
        "vagas_raw": vagas_formatadas,
        "analise": resultado_ia["analise"],
        "ia_usada": resultado_ia["ia_usada"],
        "arquivo_salvo": nome_arquivo,
        "categoria": categoria
    })


@app.route("/api/historico", methods=["GET"])
def api_historico():
    categoria = request.args.get("categoria")
    historico = listar_historico(categoria)
    return jsonify({"historico": historico})


@app.route("/api/historico/<nome_arquivo>", methods=["GET"])
def api_ver_historico(nome_arquivo):
    try:
        with open(nome_arquivo, "r", encoding="utf-8") as f:
            conteudo = f.read()
        return jsonify({"conteudo": conteudo})
    except FileNotFoundError:
        return jsonify({"erro": "Arquivo não encontrado"}), 404


# ============================================================
# SERVIDOR
# ============================================================

if __name__ == "__main__":
    print("=" * 60)
    print("🤖 CHATBOT DE VAGAS v2.0 — Duas Abas + Multi-IA")
    print("=" * 60)
    ia = detectar_ia_disponivel()
    print(f"IA detectada: {ia.upper()}")
    if ia == "nenhuma":
        print("⚠️  Nenhuma IA disponível!")
        print("   → Instale Ollama + llama3.2 para uso local")
        print("   → Ou configure GROQ_API_KEY para uso público")
    print("-" * 60)
    print("Acesse: http://localhost:5000")
    print("Para acesso na rede local: http://SEU_IP:5000")
    print("Para parar: Ctrl + C")
    print("=" * 60)

    # host='0.0.0.0' permite acesso de outros dispositivos na mesma rede
    app.run(host='0.0.0.0', port=5000, debug=True)
