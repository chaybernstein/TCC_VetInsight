# VetInsight (Backend Didático para TCC)

O **VetInsight** é uma plataforma para registro, organização e análise inteligente de dados de saúde de pets, com foco em acompanhamento evolutivo e suporte à decisão clínica (sem substituir o veterinário).

---

## 1) Requisitos

### Requisitos funcionais
- Ingestão de dados por:
  - Upload de PDF.
  - Upload de imagens.
  - Inserção manual de dados clínicos.
- Processamento textual:
  - Limpeza e normalização.
  - Extração de entidades clínicas com spaCy.
  - Estruturação em JSON padrão.
- Classificação de documento:
  - PDF (estratégia native-layout-first com PyMuPDF; OCR por página somente como fallback).
  - Imagem (OCR por página completa com PaddleOCR; fallback pytesseract).
- Uso obrigatório de:
  - Python.
  - pandas.
  - spaCy.
  - OpenCV / PaddleOCR (com fallback quando indisponíveis).
- Armazenamento em:
  - DataFrame.
  - CSV.
  - SQLite.
- Análises:
  - Séries temporais por indicador.
  - Média móvel.
  - Regressão linear simples.
  - Detecção de anomalias (z-score / IQR).
  - Alertas por regras configuráveis.
- Geração de insights interpretáveis.

### Requisitos não funcionais
- Código modular e didático.
- Facilidade de manutenção e expansão futura para API/web.
- Configuração centralizada (modelo spaCy e faixas de referência).
- Persistência local simples para experimentação acadêmica.

---

## 2) Arquitetura proposta

```text
VetInsight/
├── data/                          # Dados de persistência e CSVs de treino
├── output/
│   ├── ckd_training/              # Artefatos do modelo current_ckd
│   └── ckd_training_future/       # Artefatos do modelo future_ckd_12m
├── src/
│   └── vetinsight/
│       ├── __init__.py
│       ├── config.py              # Configurações editáveis
│       ├── ingest.py              # Ingestão (PDF, imagem, manual)
│       ├── document_pipeline.py   # Classificação documental + extração native-layout-first para PDF
│       ├── nlp_processor.py       # Limpeza + extração spaCy
│       ├── data_store.py          # DataFrame/CSV/SQLite + seeds sintéticos
│       ├── analytics.py           # Tendência, anomalias e alertas
│       ├── visualization.py       # Gráficos de evolução
│       ├── ckd_training.py        # Pipeline de treino longitudinal DRC felina
│       ├── api.py                 # API FastAPI + endpoints de predição
│       ├── ui.py                  # Interface web HTML
│       ├── main.py                # Orquestração do pipeline
│       └── services/
│           └── ckd_prediction.py  # CkdFeatureService + CkdModelClient (current e future)
├── train_ckd_model.py             # CLI para treino do modelo CKD
└── generate_future_ckd_data.py    # Gerador de CSV sintético para future_ckd_12m
```

---

## 3) Fluxo de processamento

**Entrada → Extração → Normalização → Estruturação → Armazenamento → Análise → Visualização → Alertas**

1. **Entrada**: texto de laudo (PDF/imagem) + dados manuais.
2. **Extração**: PDF com extração nativa por coordenadas (blocos/words) e fallback OCR por página quando necessário; imagens seguem OCR por página completa.
3. **Normalização**: limpeza de espaços, padronização de nomes.
4. **Estruturação**: extração de medições e campos clínicos via regex+spaCy.
5. **Armazenamento**: flatten para DataFrame; exporta CSV e SQLite.
6. **Análise**: média móvel, tendência linear, anomalias.
7. **Visualização**: gráfico temporal por indicador.
8. **Alertas**: regras configuráveis por analito/limiar.

---

## 4) Schema JSON padrão

```json
{
  "pet_id": "...",
  "species": "dog|cat",
  "exam_type": "blood|imaging|clinical",
  "exam_date": "YYYY-MM-DD",
  "measurements": [
    {
      "name": "ALT",
      "value": 120,
      "unit": "U/L",
      "ref_min": null,
      "ref_max": null
    }
  ],
  "notes": "..."
}
```

---

## 5) Instalação

> Recomendado Python 3.10+

```bash
python -m venv .venv
source .venv/bin/activate
pip install -U pip
pip install -e .
python -m spacy download pt_core_news_sm
```

---

## 6) Execução do exemplo fictício

```bash
python -m vetinsight.main
```

Saídas esperadas:
- `data/vetinsight_records.csv`
- `data/vetinsight.db`
- `output/structured_records.json`
- `output/alt_timeseries.png`

---

## 7) Pontos de configuração editáveis

No arquivo `src/vetinsight/config.py`:
- `spacy_model`: modelo spaCy a carregar.
- `reference_ranges`: faixas de referência (não preenchidas com valores clínicos reais por padrão).
- `alert_rules`: limites para geração automática de alertas.

---

## Observação ética

Os insights do sistema são **apoio informacional** e **não substituem diagnóstico clínico veterinário**.


## 10) API + interface gráfica acessível

O projeto agora possui uma API HTTP com interface web acessível para consumir o backend sem acoplamento direto ao código Python.

### Subir o servidor

```bash
uvicorn vetinsight.api:app --reload --host 0.0.0.0 --port 8000
```

### Endpoints principais

- `GET /health` → status da API.
- `GET /api/tutors` → lista tutores com pets e registros laboratoriais.
- `GET /api/search?q=...` → busca tutor/pet por nome, documento, telefone, e-mail, microchip e campos relacionados.
- `GET /api/pets/{pet_id}/history` → abre o histórico laboratorial completo de um pet específico.
- `POST /api/parse-text` → recebe texto bruto e retorna JSON clínico estruturado.
- `POST /api/parse-document` → recebe PDF/imagem (multipart) e retorna JSON clínico estruturado.
- `GET /ui` → interface gráfica acessível (HTML com foco em teclado, contraste e aria-live) consumindo a API para leitura.

#### Predição de DRC felina

- `POST /api/patients/{patient_id}/predictions/ckd` → classifica risco atual de DRC com base nos exames armazenados (modelo `current_ckd`).
- `POST /api/patients/{patient_id}/predictions/ckd-future` → estima risco de desenvolver DRC nos próximos 12 meses (modelo `future_ckd_12m`). Aplicável apenas a pacientes felinos sem DRC diagnosticada.

#### Seeds de pacientes sintéticos para teste

- `POST /api/seed/future-ckd-patients` → popula o banco com 10 pacientes felinos (`RISKPET01`–`RISKPET10`) para teste do modo prospectivo.

> Os pacientes `CKDPET01`–`CKDPET10` (seed do modo `current_ckd`) são populados via `python -m vetinsight.seed_ckd_test_patients`.

### Fluxo da interface

1. Abra `http://localhost:8000/ui`.
2. A Home carrega automaticamente tutores, pets e registros via API.
3. Use a consulta para buscar tutor/pet com `GET /api/search` e abrir o histórico do pet com `GET /api/pets/{pet_id}/history`.
4. As seções de parse continuam disponíveis para estruturar novos laudos com `POST /api/parse-text` e `POST /api/parse-document`.
5. No upload de PDF, o backend processa o conteúdo e salva o arquivo em `data/patient_documents/<pet_id>/`.


## 11) Solução para `RequestsDependencyWarning`

Se aparecer aviso como:

`RequestsDependencyWarning: urllib3 (...) or chardet (...)/charset_normalizer (...) doesn't match a supported version`

atualize as dependências do ambiente virtual:

```bash
pip install -U pip
pip install -r requirements.txt
```

As versões do projeto já incluem faixas compatíveis para `requests`, `urllib3`, `chardet` e `charset_normalizer`.

## 12) Vocabulário veterinário, abreviações e agrupamento semântico

Para agrupar exames equivalentes com nomes diferentes (ex.: `ALT`/`TGP`) ou abreviações clínicas (ex.: `IV`/`EV`), o projeto agora inclui um léxico de terminologia em `src/vetinsight/terminology.py`.

### Estratégia recomendada (híbrida)

1. **Normalização determinística por léxico (primeira camada)**
   - Mapeie sinônimos e abreviações para um termo canônico.
   - Exemplo: `ALT` e `TGP` → `ALANINA AMINOTRANSFERASE`; `IV` e `EV` → `INTRAVENOSO`.
2. **Modelo semântico (segunda camada)**
   - Use embeddings para sugerir novos candidatos de sinônimo quando não houver regra explícita.
3. **Curadoria humana (terceira camada)**
   - Profissional valida os candidatos e atualiza o léxico, reduzindo erro clínico.

### Exemplo de uso

```python
from vetinsight.terminology import VetTerminology

terms = VetTerminology()

assert terms.canonicalize("ALT") == "ALANINA AMINOTRANSFERASE"
assert terms.are_equivalent("IV", "EV")

groups = terms.group_terms(["ALT", "TGP", "Creat", "Creatinina"])
# {
#   "ALANINA AMINOTRANSFERASE": ["ALT", "TGP"],
#   "CREATININA": ["Creat", "Creatinina"]
# }
```

### Fine-tuning: quando vale a pena

Faça fine-tuning apenas após consolidar o léxico com volume de exemplos reais. Na maioria dos cenários de laboratório veterinário, combinar regras + embeddings + validação humana costuma entregar melhor custo-benefício e mais segurança clínica.

## 13) Modelo longitudinal de risco de DRC felina

O projeto inclui um pipeline completo de treino, inferência e interface para predição de doença renal crônica (DRC) em gatos usando exames laboratoriais longitudinais.

### Modos de predição

| Modo | Pergunta respondida | Endpoint | Status |
|---|---|---|---|
| `current_ckd` | "Este gato **tem** DRC agora?" | `POST /predictions/ckd` | Validado (ROC-AUC 0.9945) |
| `future_ckd_12m` | "Este gato vai **desenvolver** DRC nos próximos 12 meses?" | `POST /predictions/ckd-future` | Implementado com dados sintéticos — requer validação clínica real |

### Features longitudinais (31 no total)

O modelo usa não apenas os valores absolutos do exame atual, mas também a trajetória histórica do paciente: valores anteriores (`prev_*`), variações (`delta_*`), médias móveis de 3 períodos (`*_mean_3`), máximos/mínimos acumulados, mudança desde a primeira consulta e slopes lineares. Isso permite capturar padrões como creatinina subindo gradualmente mesmo antes de cruzar o limiar diagnóstico.

### Treinar o modelo current_ckd

```bash
python train_ckd_model.py \
  --data data/feline_ckd_longitudinal_synthetic.csv \
  --target current_ckd \
  --output-dir output/ckd_training
```

### Treinar o modelo future_ckd_12m

Primeiro gere o CSV sintético com pacientes em progressão e pacientes estáveis:

```bash
python generate_future_ckd_data.py --out data/synthetic_future_ckd.csv
```

Depois treine:

```bash
python train_ckd_model.py \
  --data data/synthetic_future_ckd.csv \
  --target future_ckd_12m \
  --output-dir output/ckd_training_future
```

> **Limitação conhecida:** o modo `future_ckd_12m` requer uma base clínica real com registros sequenciais e desfechos confirmados para ter validade diagnóstica. Com dados sintéticos, as métricas refletem a consistência interna do gerador, não a realidade clínica. O pipeline está implementado e pronto para receber dados reais.

### Flags opcionais

- `--model random_forest|logistic_regression`
- `--test-size 0.25`
- `--random-state 42`

### Artefatos gerados em cada output-dir

- `model.pkl` — modelo serializado
- `features.json` — lista de 31 features na ordem exata de treino
- `metrics.json` — ROC-AUC, precisão, recall, F1, `target_mode`
- `test_predictions.csv` — predições no conjunto de teste
- `feature_importance.csv` — importância relativa de cada feature

O split treino/teste é agrupado por `patient_id` para evitar vazamento entre pacientes.
