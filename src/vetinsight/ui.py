"""Interface web do VetInsight centrada em tutor + pet."""

from __future__ import annotations

import json

PANEL_ORDER = [
    {"key": "hemograma", "label": "Hemograma", "subgroups": ["Eritrograma", "Leucograma", "Plaquetas"]},
    {"key": "coagulacao", "label": "Coagulação", "subgroups": []},
    {"key": "bioquimica", "label": "Bioquímica/Metabólico básico", "subgroups": []},
    {"key": "renal", "label": "Função renal e eletrólitos", "subgroups": []},
    {"key": "hepatica", "label": "Função hepática", "subgroups": []},
    {"key": "lipidico", "label": "Perfil lipídico", "subgroups": []},
    {"key": "glicemia", "label": "Glicemia e controle glicêmico", "subgroups": []},
    {"key": "inflamatorios", "label": "Marcadores inflamatórios", "subgroups": []},
    {"key": "nutricional", "label": "Ferro/vitaminas/metabolismo nutricional", "subgroups": []},
    {"key": "hormonal", "label": "Hormonal/Endócrino", "subgroups": []},
    {"key": "imunologia", "label": "Sorologias/Imunologia", "subgroups": []},
    {"key": "urinalise", "label": "Urinálise", "subgroups": []},
    {"key": "outros", "label": "Outros exames", "subgroups": []},
]

MOCK_TUTORS = [
    {
        "id": "TUT001",
        "name": "Mariana Costa Alves",
        "documentId": "123.456.789-00",
        "phone": "(11) 98888-1111",
        "email": "mariana.alves@email.com",
        "address": "Rua das Palmeiras, 245 - Vila Mariana - São Paulo/SP",
        "notes": "Prefere contato por WhatsApp. Tutor responsável por pets geriátricos com seguimento laboratorial frequente.",
        "pets": [
            {
                "id": "PET001",
                "name": "Thor",
                "species": "Canino",
                "breed": "Labrador Retriever",
                "sex": "Macho",
                "birthDate": "2017-06-15",
                "ageLabel": "8 anos",
                "weight": 31.4,
                "coat": "Dourado curto",
                "microchip": "900164000120001",
                "notes": "Monitoramento por doença renal crônica inicial e dislipidemia leve.",
                "records": [
                    {
                        "id": "REC001",
                        "examDate": "2026-01-08",
                        "panel": "hemograma",
                        "subgroup": "Eritrograma",
                        "examType": "Hemograma completo",
                        "observations": "Discreta palidez de mucosas na avaliação clínica.",
                        "analytes": [
                            {"name": "Hemácias", "value": 5.1, "unit": "milhões/µL", "refMin": 5.5, "refMax": 8.5, "note": "baixo"},
                            {"name": "Hemoglobina", "value": 11.2, "unit": "g/dL", "refMin": 12.0, "refMax": 18.0, "note": "baixo"},
                            {"name": "Hematócrito", "value": 34.0, "unit": "%", "refMin": 37.0, "refMax": 55.0, "note": "abaixo da referência"},
                        ],
                    },
                    {
                        "id": "REC002",
                        "examDate": "2026-01-08",
                        "panel": "hemograma",
                        "subgroup": "Leucograma",
                        "examType": "Hemograma completo",
                        "observations": "Sem desvio à esquerda.",
                        "analytes": [
                            {"name": "Leucócitos", "value": 11.8, "unit": "mil/µL", "refMin": 6.0, "refMax": 17.0, "note": "normal"},
                            {"name": "Neutrófilos segmentados", "value": 7.1, "unit": "mil/µL", "refMin": 3.0, "refMax": 11.5, "note": "normal"},
                        ],
                    },
                    {
                        "id": "REC003",
                        "examDate": "2026-01-08",
                        "panel": "hemograma",
                        "subgroup": "Plaquetas",
                        "examType": "Hemograma completo",
                        "observations": "Plaquetas adequadas em esfregaço.",
                        "analytes": [
                            {"name": "Plaquetas", "value": 245.0, "unit": "mil/µL", "refMin": 200.0, "refMax": 500.0, "note": "normal"},
                        ],
                    },
                    {
                        "id": "REC004",
                        "examDate": "2026-01-08",
                        "panel": "renal",
                        "subgroup": "",
                        "examType": "Função renal e eletrólitos",
                        "observations": "Paciente em dieta renal há 2 meses.",
                        "analytes": [
                            {"name": "Creatinina", "value": 1.9, "unit": "mg/dL", "refMin": 0.5, "refMax": 1.5, "note": "alto"},
                            {"name": "Ureia", "value": 74.0, "unit": "mg/dL", "refMin": 21.0, "refMax": 60.0, "note": "alto"},
                            {"name": "Sódio", "value": 149.0, "unit": "mmol/L", "refMin": 140.0, "refMax": 155.0, "note": "normal"},
                        ],
                    },
                    {
                        "id": "REC005",
                        "examDate": "2026-01-08",
                        "panel": "hepatica",
                        "subgroup": "",
                        "examType": "Perfil hepático",
                        "observations": "Sem sinais clínicos hepáticos ativos.",
                        "analytes": [
                            {"name": "ALT", "value": 96.0, "unit": "U/L", "refMin": 10.0, "refMax": 88.0, "note": "levemente alto"},
                            {"name": "FA", "value": 112.0, "unit": "U/L", "refMin": 20.0, "refMax": 156.0, "note": "normal"},
                        ],
                    },
                    {
                        "id": "REC006",
                        "examDate": "2026-01-08",
                        "panel": "lipidico",
                        "subgroup": "",
                        "examType": "Perfil lipídico",
                        "observations": "Amostra em jejum de 12 horas.",
                        "analytes": [
                            {"name": "Colesterol total", "value": 328.0, "unit": "mg/dL", "refMin": 110.0, "refMax": 320.0, "note": "limítrofe alto"},
                            {"name": "Triglicerídeos", "value": 142.0, "unit": "mg/dL", "refMin": 20.0, "refMax": 150.0, "note": "normal"},
                        ],
                    },
                    {
                        "id": "REC007",
                        "examDate": "2026-02-12",
                        "panel": "renal",
                        "subgroup": "",
                        "examType": "Função renal e eletrólitos",
                        "observations": "Boa aceitação da hidratação oral domiciliar.",
                        "analytes": [
                            {"name": "Creatinina", "value": 1.7, "unit": "mg/dL", "refMin": 0.5, "refMax": 1.5, "note": "redução, porém ainda alta"},
                            {"name": "Ureia", "value": 66.0, "unit": "mg/dL", "refMin": 21.0, "refMax": 60.0, "note": "ainda alta"},
                            {"name": "Potássio", "value": 4.6, "unit": "mmol/L", "refMin": 3.8, "refMax": 5.5, "note": "normal"},
                        ],
                    },
                    {
                        "id": "REC008",
                        "examDate": "2026-02-12",
                        "panel": "hepatica",
                        "subgroup": "",
                        "examType": "Perfil hepático",
                        "observations": "Melhora após ajuste dietético.",
                        "analytes": [
                            {"name": "ALT", "value": 84.0, "unit": "U/L", "refMin": 10.0, "refMax": 88.0, "note": "normalizou"},
                        ],
                    },
                    {
                        "id": "REC009",
                        "examDate": "2026-03-10",
                        "panel": "hemograma",
                        "subgroup": "Eritrograma",
                        "examType": "Hemograma completo",
                        "observations": "Resposta satisfatória ao suporte clínico.",
                        "analytes": [
                            {"name": "Hemoglobina", "value": 12.8, "unit": "g/dL", "refMin": 12.0, "refMax": 18.0, "note": "dentro da faixa"},
                            {"name": "Hematócrito", "value": 38.2, "unit": "%", "refMin": 37.0, "refMax": 55.0, "note": "normalizado"},
                        ],
                    },
                    {
                        "id": "REC010",
                        "examDate": "2026-03-10",
                        "panel": "renal",
                        "subgroup": "",
                        "examType": "Função renal e eletrólitos",
                        "observations": "Tendência de melhora gradual.",
                        "analytes": [
                            {"name": "Creatinina", "value": 1.5, "unit": "mg/dL", "refMin": 0.5, "refMax": 1.5, "note": "limite superior"},
                            {"name": "Ureia", "value": 58.0, "unit": "mg/dL", "refMin": 21.0, "refMax": 60.0, "note": "normalizou"},
                        ],
                    },
                    {
                        "id": "REC011",
                        "examDate": "2026-03-10",
                        "panel": "urinalise",
                        "subgroup": "",
                        "examType": "Urinálise",
                        "observations": "USG adequada; sem bacteriúria observada.",
                        "analytes": [
                            {"name": "Densidade urinária", "value": 1.028, "unit": "USG", "refMin": 1.015, "refMax": 1.045, "note": "normal"},
                            {"name": "Proteína urinária", "value": 1.0, "unit": "+", "refMin": 0.0, "refMax": 0.0, "note": "fora da referência"},
                        ],
                    },
                ],
            },
            {
                "id": "PET002",
                "name": "Mia",
                "species": "Felino",
                "breed": "SRD",
                "sex": "Fêmea",
                "birthDate": "2022-02-03",
                "ageLabel": "4 anos",
                "weight": 4.2,
                "coat": "Tricolor curta",
                "microchip": "900164000120002",
                "notes": "Histórico de sobrepeso e hiperglicemia de estresse em uma coleta anterior.",
                "records": [
                    {
                        "id": "REC012",
                        "examDate": "2026-01-20",
                        "panel": "glicemia",
                        "subgroup": "",
                        "examType": "Glicemia e controle glicêmico",
                        "observations": "Coleta realizada sob estresse moderado.",
                        "analytes": [
                            {"name": "Glicose", "value": 188.0, "unit": "mg/dL", "refMin": 70.0, "refMax": 150.0, "note": "alto"},
                            {"name": "Frutosamina", "value": 300.0, "unit": "µmol/L", "refMin": 190.0, "refMax": 365.0, "note": "normal"},
                        ],
                    },
                    {
                        "id": "REC013",
                        "examDate": "2026-02-25",
                        "panel": "glicemia",
                        "subgroup": "",
                        "examType": "Glicemia e controle glicêmico",
                        "observations": "Melhor adaptação à coleta e ajuste nutricional.",
                        "analytes": [
                            {"name": "Glicose", "value": 146.0, "unit": "mg/dL", "refMin": 70.0, "refMax": 150.0, "note": "normalizou"},
                            {"name": "Frutosamina", "value": 289.0, "unit": "µmol/L", "refMin": 190.0, "refMax": 365.0, "note": "normal"},
                        ],
                    },
                    {
                        "id": "REC014",
                        "examDate": "2026-02-25",
                        "panel": "inflamatorios",
                        "subgroup": "",
                        "examType": "Marcadores inflamatórios",
                        "observations": "Em controle após gengivite tratada.",
                        "analytes": [
                            {"name": "PCR", "value": 0.7, "unit": "mg/dL", "refMin": 0.0, "refMax": 1.0, "note": "normal"},
                        ],
                    },
                ],
            },
        ],
    },
    {
        "id": "TUT002",
        "name": "Carlos Henrique Souza",
        "documentId": "ID-98231",
        "phone": "(21) 97777-2222",
        "email": "carlos.souza@email.com",
        "address": "Av. Atlântica, 500 - Rio de Janeiro/RJ",
        "notes": "Autoriza envio de resumo laboratorial por e-mail.",
        "pets": [
            {
                "id": "PET003",
                "name": "Belinha",
                "species": "Canino",
                "breed": "Shih-tzu",
                "sex": "Fêmea",
                "birthDate": "2019-09-11",
                "ageLabel": "6 anos",
                "weight": 6.1,
                "coat": "Branca e caramelo",
                "microchip": "900164000120003",
                "notes": "Acompanhamento anual; sem comorbidades relevantes.",
                "records": [
                    {
                        "id": "REC015",
                        "examDate": "2026-03-05",
                        "panel": "bioquimica",
                        "subgroup": "",
                        "examType": "Bioquímica básica",
                        "observations": "Exame anual de rotina.",
                        "analytes": [
                            {"name": "Proteínas totais", "value": 6.8, "unit": "g/dL", "refMin": 5.4, "refMax": 7.5, "note": "normal"},
                            {"name": "Albumina", "value": 3.2, "unit": "g/dL", "refMin": 2.6, "refMax": 4.0, "note": "normal"},
                        ],
                    },
                ],
            }
        ],
    },
]


def build_ui_html() -> str:
    """Retorna a SPA HTML acessível do VetInsight."""
    html = """
<!doctype html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>VetInsight | Tutor + Pet</title>
  <style>
    :root {
      --bg: #f4f7fb;
      --surface: #ffffff;
      --surface-soft: #f8fbff;
      --text: #132238;
      --muted: #5f6f85;
      --primary: #165d8d;
      --primary-dark: #0f4568;
      --primary-soft: #e8f4ff;
      --border: #d9e3ef;
      --danger: #b42318;
      --danger-soft: #fef3f2;
      --warning: #b54708;
      --warning-soft: #fff7ed;
      --success: #027a48;
      --success-soft: #ecfdf3;
      --shadow: 0 12px 32px rgba(15, 23, 42, 0.08);
      --radius: 18px;
    }
    * { box-sizing: border-box; }
    html { scroll-behavior: smooth; }
    body {
      margin: 0;
      font-family: Inter, "Segoe UI", Arial, sans-serif;
      color: var(--text);
      background: linear-gradient(180deg, #eff5fb 0%, #f8fbff 100%);
    }
    header {
      position: sticky;
      top: 0;
      z-index: 20;
      background: linear-gradient(120deg, #0f4568 0%, #165d8d 42%, #2085b3 100%);
      color: #fff;
      box-shadow: var(--shadow);
    }
    .topbar {
      max-width: 1280px;
      margin: 0 auto;
      padding: 1rem 1.2rem;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 1rem;
      flex-wrap: wrap;
    }
    .brand h1 { margin: 0; font-size: 1.32rem; }
    .brand p { margin: .25rem 0 0; opacity: .88; }
    nav { display: flex; gap: .6rem; flex-wrap: wrap; }
    nav button {
      width: auto;
      border: 1px solid rgba(255,255,255,.38);
      background: rgba(255,255,255,.09);
      color: #fff;
      border-radius: 999px;
      padding: .6rem 1rem;
      font-weight: 700;
      cursor: pointer;
    }
    nav button.active, nav button:hover { background: rgba(255,255,255,.22); }
    main {
      max-width: 1280px;
      margin: 0 auto;
      padding: 1.2rem 1rem 2.4rem;
    }
    .grid { display: grid; gap: 1rem; }
    .grid-2 { grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); }
    .grid-3 { grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); }
    .card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      box-shadow: var(--shadow);
      padding: 1rem;
    }
    .hero {
      padding: 1.4rem;
      background: linear-gradient(135deg, rgba(22,93,141,.97), rgba(32,133,179,.92));
      color: #fff;
      border: 0;
    }
    .hero .badge, .hero .status-badge { background: rgba(255,255,255,.12); color: #fff; border-color: rgba(255,255,255,.18); }
    h1, h2, h3, h4 { margin-top: 0; }
    .muted { color: var(--muted); }
    .pill-row, .actions { display: flex; flex-wrap: wrap; gap: .55rem; }
    .actions button, .actions a {
      width: auto;
    }
    .quick-link, .action-tile {
      display: block;
      text-decoration: none;
      border-radius: 16px;
      border: 1px solid var(--border);
      background: var(--surface-soft);
      padding: 1rem;
      color: inherit;
      cursor: pointer;
    }
    .hero .quick-link {
      background: rgba(255,255,255,.92);
      border-color: rgba(255,255,255,.55);
      color: var(--text);
    }
    .hero .quick-link:hover {
      background: #fff;
      border-color: #fff;
    }
    .action-tile strong, .quick-link strong { display: block; margin-bottom: .35rem; }
    .section-title {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: .8rem;
      flex-wrap: wrap;
      margin-bottom: .6rem;
    }
    label { display: block; font-size: .95rem; font-weight: 700; margin-bottom: .35rem; }
    input, select, textarea, button {
      width: 100%;
      padding: .72rem .78rem;
      border-radius: 12px;
      border: 1px solid var(--border);
      font: inherit;
      background: #fff;
    }
    textarea { min-height: 96px; resize: vertical; }
    input:focus, select:focus, textarea:focus, button:focus {
      outline: 3px solid rgba(22,93,141,.16);
      outline-offset: 1px;
      border-color: var(--primary);
    }
    button { cursor: pointer; }
    .btn-primary { background: var(--primary); color: #fff; border-color: var(--primary); }
    .btn-primary:hover { background: var(--primary-dark); }
    .btn-secondary { background: #fff; color: var(--text); }
    .btn-soft { background: var(--primary-soft); color: var(--primary-dark); border-color: #bfd8ef; }
    .btn-danger { background: #fff5f5; color: var(--danger); border-color: #fecdca; }
    .btn-success { background: #16a34a; color: #fff; border-color: #15803d; }
    .btn-success:hover { background: #15803d; }
    .btn-inline { width: auto; }
    .status-line { font-weight: 700; margin-top: .75rem; }
    .form-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
      gap: .85rem;
    }
    .split-layout {
      display: grid;
      grid-template-columns: minmax(320px, 420px) minmax(0, 1fr);
      gap: 1rem;
      align-items: start;
    }
    .stack { display: grid; gap: 1rem; }
    .summary-strip {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
      gap: .8rem;
      margin-top: 1rem;
    }
    .summary-box {
      border: 1px solid rgba(255,255,255,.18);
      border-radius: 16px;
      padding: .85rem 1rem;
      background: rgba(255,255,255,.08);
    }
    .summary-box strong { display: block; font-size: 1.25rem; }
    .status-badge, .badge {
      display: inline-flex;
      align-items: center;
      gap: .3rem;
      border-radius: 999px;
      border: 1px solid var(--border);
      padding: .25rem .65rem;
      font-size: .79rem;
      font-weight: 800;
      background: #f8fafc;
      color: var(--text);
    }
    .status-badge.ok { background: var(--success-soft); color: var(--success); border-color: #abefc6; }
    .status-badge.low, .status-badge.high, .status-badge.out { background: var(--danger-soft); color: var(--danger); border-color: #fecdca; }
    .status-badge.attention { background: var(--warning-soft); color: var(--warning); border-color: #fed7aa; }
    .outline-box {
      border: 1px solid var(--border);
      border-radius: 16px;
      padding: .9rem;
      background: #fff;
    }
    .tutor-card {
      border-left: 4px solid var(--primary);
      background: linear-gradient(180deg, #fff 0%, #fbfdff 100%);
    }
    .pet-card {
      border: 1px solid #cfe0f1;
      border-radius: 16px;
      padding: .9rem;
      background: var(--surface-soft);
    }
    .pet-card.selected { border-color: var(--primary); box-shadow: 0 0 0 3px rgba(22,93,141,.08); }
    .pet-grid { display: grid; gap: .75rem; }
    .data-list {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
      gap: .5rem .9rem;
      margin-top: .8rem;
    }
    .data-list div {
      background: #fff;
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: .7rem .75rem;
    }
    .data-list span { display: block; color: var(--muted); font-size: .82rem; margin-bottom: .2rem; }
    details {
      border: 1px solid var(--border);
      border-radius: 16px;
      background: #fff;
      overflow: hidden;
    }
    summary {
      list-style: none;
      cursor: pointer;
      padding: .95rem 1rem;
      font-weight: 800;
      background: #f9fbfe;
      border-bottom: 1px solid #edf2f7;
    }
    summary::-webkit-details-marker { display: none; }
    .panel-content { padding: .95rem 1rem 1rem; }
    .subgroup-title {
      margin: 1rem 0 .55rem;
      font-size: .98rem;
      color: var(--primary-dark);
    }
    table {
      width: 100%;
      border-collapse: collapse;
      font-size: .93rem;
      background: #fff;
    }
    th, td {
      padding: .7rem;
      border-bottom: 1px solid #ebf0f5;
      text-align: left;
      vertical-align: top;
    }
    th { background: #f8fbff; }
    .table-wrap {
      overflow-x: auto;
      border: 1px solid var(--border);
      border-radius: 16px;
      margin-top: .65rem;
    }
    .result-critical {
      color: var(--danger);
      font-weight: 800;
    }
    .search-result-list { display: grid; gap: .8rem; margin-top: 1rem; }
    .helper-row {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: .8rem;
    }
    .empty-state {
      border: 1px dashed #bfd0e2;
      border-radius: 16px;
      padding: 1rem;
      background: #fbfdff;
      color: var(--muted);
    }
    .analyte-row {
      border: 1px solid var(--border);
      border-radius: 16px;
      padding: .85rem;
      background: #fbfdff;
    }
    .record-toolbar {
      display: flex;
      gap: .6rem;
      flex-wrap: wrap;
      margin-bottom: .8rem;
    }
    .record-toolbar button { width: auto; }
    canvas {
      width: 100%;
      border: 1px solid var(--border);
      border-radius: 16px;
      background: #fff;
      margin-top: .4rem;
    }
    .legend {
      display: flex;
      gap: .75rem;
      flex-wrap: wrap;
      color: var(--muted);
      font-size: .86rem;
      margin-top: .5rem;
    }
    .legend span::before {
      content: "";
      display: inline-block;
      width: 12px;
      height: 12px;
      border-radius: 999px;
      margin-right: .3rem;
      vertical-align: -1px;
    }
    .legend .trend::before { background: #165d8d; }
    .legend .reference::before { background: rgba(2,122,72,.18); border: 1px solid rgba(2,122,72,.45); }
    .legend .alert::before { background: #b42318; }
    .sr-only {
      position: absolute;
      width: 1px;
      height: 1px;
      padding: 0;
      margin: -1px;
      overflow: hidden;
      clip: rect(0, 0, 0, 0);
      white-space: nowrap;
      border: 0;
    }
    [hidden] { display: none !important; }
    @media (max-width: 980px) {
      .split-layout { grid-template-columns: 1fr; }
    }
    @media (max-width: 720px) {
      nav { width: 100%; }
      nav button { flex: 1; }
      .topbar { padding: .9rem 1rem; }
      main { padding-inline: .75rem; }
    }
  </style>
</head>
<body>
  <header>
    <div class="topbar">
      <div class="brand">
        <h1>VetInsight • Prontuário/Laboratório centrado no pet</h1>
        <p>Estrutura Tutor + Pet com histórico laboratorial longitudinal, alertas e tendências.</p>
      </div>
      <nav aria-label="Navegação principal do sistema">
        <button type="button" data-route="home" class="active">Home</button>
        <button type="button" data-route="cadastro">Cadastro tutor + pet</button>
        <button type="button" data-route="consulta">Consulta tutor/pet</button>
      </nav>
    </div>
  </header>

  <main>
    <section id="view-home"></section>
    <section id="view-cadastro" hidden></section>
    <section id="view-consulta" hidden></section>
  </main>

  <script>
    const PANEL_ORDER = __PANEL_ORDER__;
    const UNIT_OPTIONS = [
      'mil/µL',
      'milhões/µL',
      '/µL',
      'g/dL',
      'mg/dL',
      'mmol/L',
      'µmol/L',
      'U/L',
      '%',
      'fL',
      'pg',
      'ng/mL',
      'UI/L',
      'UI/mL',
      'mEq/L',
      'g/L',
      'kg',
      '°C',
      'USG',
      '+',
    ];
    const UNIT_OTHER_VALUE = '__other__';

    const state = {
      tutors: [],
      searchResults: [],
      selectedTutorId: null,
      selectedPetId: null,
      editingRecordId: null,
      currentView: 'home',
      consultaMode: 'overview',
      searchTerm: '',
      cadastroStatus: '',
      addRecordStatus: '',
      apiBusy: false,
      apiMessage: 'Carregando dados do backend...',
      apiError: '',
      ckdPredictionBusy: false,
      ckdPredictionResult: null,
      ckdPredictionError: '',
      ckdFuturePredictionBusy: false,
      ckdFuturePredictionResult: null,
      ckdFuturePredictionError: '',
    };

    const routes = {
      home: document.getElementById('view-home'),
      cadastro: document.getElementById('view-cadastro'),
      consulta: document.getElementById('view-consulta'),
    };

    document.querySelectorAll('nav button').forEach((button) => {
      button.addEventListener('click', () => navigate(button.dataset.route));
    });

    function uid(prefix) {
      if (window.crypto && typeof window.crypto.randomUUID === 'function') {
        return `${prefix}-${window.crypto.randomUUID()}`;
      }
      return `${prefix}-${Date.now()}-${Math.floor(Math.random() * 10000)}`;
    }


    async function apiGet(url) {
      const response = await fetch(url, { headers: { 'Accept': 'application/json' } });
      if (!response.ok) {
        const payload = await response.json().catch(() => ({}));
        throw new Error(payload.detail || `Falha na requisição: ${response.status}`);
      }
      return response.json();
    }

    async function apiJson(url, options = {}) {
      const response = await fetch(url, {
        ...options,
        headers: {
          'Accept': 'application/json',
          'Content-Type': 'application/json',
          ...(options.headers || {}),
        },
      });
      if (!response.ok) {
        const payload = await response.json().catch(() => ({}));
        throw new Error(payload.detail || `Falha na requisição: ${response.status}`);
      }
      return response.json();
    }

    async function apiForm(url, formData, options = {}) {
      const response = await fetch(url, {
        method: 'POST',
        body: formData,
        ...options,
        headers: {
          'Accept': 'application/json',
          ...(options.headers || {}),
        },
      });
      if (!response.ok) {
        const payload = await response.json().catch(() => ({}));
        throw new Error(payload.detail || `Falha na requisição: ${response.status}`);
      }
      return response.json();
    }

    function syncTutorInState(tutor) {
      const index = state.tutors.findIndex((item) => item.id === tutor.id);
      if (index >= 0) {
        state.tutors.splice(index, 1, tutor);
      } else {
        state.tutors.push(tutor);
      }
    }

    function removeTutorFromState(tutorId) {
      state.tutors = state.tutors.filter((item) => item.id !== tutorId);
      if (state.selectedTutorId === tutorId) {
        state.selectedTutorId = null;
        state.selectedPetId = null;
      }
    }

    function resetWorkspaceMessage() {
      state.addRecordStatus = '';
      state.apiError = '';
    }

    async function loadTutors() {
      state.apiBusy = true;
      state.apiError = '';
      state.apiMessage = 'Carregando tutores e pets da API...';
      renderCurrentView();
      try {
        const payload = await apiGet('/api/tutors');
        state.tutors = payload.items || [];
        state.searchResults = (payload.items || []).map((tutor) => ({ tutor, petMatches: tutor.pets || [], tutorMatched: false }));
      } catch (error) {
        state.apiError = error.message || 'Não foi possível carregar os tutores.';
      } finally {
        state.apiBusy = false;
        state.apiMessage = '';
        renderCurrentView();
      }
    }

    async function runSearch(term = state.searchTerm) {
      state.searchTerm = term.trim();
      state.apiBusy = true;
      state.apiError = '';
      state.apiMessage = state.searchTerm ? `Buscando "${state.searchTerm}"...` : 'Atualizando listagem completa...';
      renderCurrentView();
      try {
        const payload = await apiGet(`/api/search?q=${encodeURIComponent(state.searchTerm)}`);
        state.searchResults = payload.items || [];
      } catch (error) {
        state.apiError = error.message || 'Não foi possível executar a busca.';
      } finally {
        state.apiBusy = false;
        state.apiMessage = '';
        renderCurrentView();
      }
    }

    async function loadPetHistory(petId, nextMode = 'history') {
      state.apiBusy = true;
      state.apiError = '';
      state.apiMessage = 'Carregando histórico do pet...';
      renderCurrentView();
      try {
        const payload = await apiGet(`/api/pets/${encodeURIComponent(petId)}/history`);
        syncTutorInState(payload.tutor);
        state.selectedTutorId = payload.tutor.id;
        state.selectedPetId = payload.pet.id;
        state.consultaMode = nextMode;
      } catch (error) {
        state.apiError = error.message || 'Não foi possível carregar o histórico do pet.';
      } finally {
        state.apiBusy = false;
        state.apiMessage = '';
        renderCurrentView();
      }
    }

    async function runCkdPrediction(petId) {
      state.ckdPredictionBusy = true;
      state.ckdPredictionError = '';
      renderCurrentView();
      try {
        const payload = await apiJson(`/api/patients/${encodeURIComponent(petId)}/predictions/ckd`, { method: 'POST' });
        state.ckdPredictionResult = payload;
      } catch (error) {
        state.ckdPredictionResult = null;
        state.ckdPredictionError = error.message || 'Falha ao executar predição de DRC.';
      } finally {
        state.ckdPredictionBusy = false;
        renderCurrentView();
      }
    }

    async function runCkdFuturePrediction(petId) {
      state.ckdFuturePredictionBusy = true;
      state.ckdFuturePredictionError = '';
      renderCurrentView();
      try {
        const payload = await apiJson(`/api/patients/${encodeURIComponent(petId)}/predictions/ckd-future`, { method: 'POST' });
        state.ckdFuturePredictionResult = payload;
      } catch (error) {
        state.ckdFuturePredictionResult = null;
        state.ckdFuturePredictionError = error.message || 'Falha ao executar predição prospectiva de DRC.';
      } finally {
        state.ckdFuturePredictionBusy = false;
        renderCurrentView();
      }
    }

    function renderApiBanner() {
      if (state.apiBusy) {
        return `<div class="status-line">${escapeHtml(state.apiMessage || 'Sincronizando com a API...')}</div>`;
      }
      if (state.apiError) {
        return `<div class="status-line" style="color:var(--danger);">${escapeHtml(state.apiError)}</div>`;
      }
      return '';
    }

    function navigate(route) {
      state.currentView = route;
      Object.entries(routes).forEach(([key, element]) => { element.hidden = key !== route; });
      document.querySelectorAll('nav button').forEach((button) => button.classList.toggle('active', button.dataset.route === route));
      renderCurrentView();
    }

    function renderCurrentView() {
      if (state.currentView === 'home') renderHome();
      if (state.currentView === 'cadastro') renderCadastro();
      if (state.currentView === 'consulta') renderConsulta();
    }

    function getSelectedTutor() {
      return state.tutors.find((tutor) => tutor.id === state.selectedTutorId) || null;
    }

    function getSelectedPet() {
      const tutor = getSelectedTutor();
      return tutor?.pets.find((pet) => pet.id === state.selectedPetId) || null;
    }

    function countPets() {
      return state.tutors.reduce((total, tutor) => total + tutor.pets.length, 0);
    }

    function countRecords() {
      return state.tutors.reduce((total, tutor) => total + tutor.pets.reduce((petTotal, pet) => petTotal + pet.records.length, 0), 0);
    }

    function parseBirthDate(value) {
      const raw = String(value || '').trim();
      if (!raw) return { valid: false, reason: 'Data de nascimento obrigatória.' };

      const fullDateMatch = raw.match(/^(\d{2})\/(\d{2})\/(\d{4})$/);
      if (fullDateMatch) {
        const day = Number(fullDateMatch[1]);
        const month = Number(fullDateMatch[2]);
        const year = Number(fullDateMatch[3]);
        const candidate = new Date(Date.UTC(year, month - 1, day));
        const isValid = candidate.getUTCFullYear() === year
          && candidate.getUTCMonth() + 1 === month
          && candidate.getUTCDate() === day;
        if (!isValid) return { valid: false, reason: 'Data inválida. Use uma data real no formato dd/mm/yyyy.' };
        return { valid: true, precision: 'day', day, month, year, normalized: raw };
      }

      const monthYearMatch = raw.match(/^(\d{2})\/(\d{4})$/);
      if (monthYearMatch) {
        const month = Number(monthYearMatch[1]);
        const year = Number(monthYearMatch[2]);
        if (month < 1 || month > 12) return { valid: false, reason: 'Mês inválido. Use mm/yyyy com mês entre 01 e 12.' };
        return { valid: true, precision: 'month', day: 1, month, year, normalized: raw };
      }

      const yearMatch = raw.match(/^(\d{4})$/);
      if (yearMatch) {
        const year = Number(yearMatch[1]);
        return { valid: true, precision: 'year', day: 1, month: 1, year, normalized: raw };
      }

      return { valid: false, reason: 'Formato inválido. Use dd/mm/yyyy, mm/yyyy ou yyyy.' };
    }

    function calculateAgeLabelFromBirthDate(value) {
      const parsed = parseBirthDate(value);
      if (!parsed.valid) return { valid: false, reason: parsed.reason };

      const today = new Date();
      let monthDiff = (today.getUTCFullYear() - parsed.year) * 12 + (today.getUTCMonth() + 1 - parsed.month);
      if (today.getUTCDate() < parsed.day) monthDiff -= 1;
      if (monthDiff < 0) return { valid: false, reason: 'A data de nascimento não pode estar no futuro.' };

      let label = '';
      if (monthDiff < 12) {
        label = `${monthDiff} mes(es)`;
      } else {
        const years = Math.floor(monthDiff / 12);
        const months = monthDiff % 12;
        label = months ? `${years} ano(s) e ${months} mes(es)` : `${years} ano(s)`;
      }

      if (parsed.precision !== 'day') label += ' (aprox.)';
      return { valid: true, ageLabel: label, normalizedBirthDate: parsed.normalized };
    }

    function findAllAnalytesOutOfRange() {
      return state.tutors.flatMap((tutor) => tutor.pets.flatMap((pet) => pet.records.flatMap((record) => record.analytes.filter((analyte) => analyzeMeasurement(analyte.value, analyte.refMin, analyte.refMax).out).map((analyte) => ({ tutor, pet, record, analyte })))));
    }

    function renderHome() {
      const alerts = findAllAnalytesOutOfRange();
      const tutorWithManyPets = state.tutors.find((tutor) => tutor.pets.length > 1);
      routes.home.innerHTML = `
        <div class="grid">
          ${renderApiBanner()}
          <article class="card hero">
            <div class="section-title">
              <div>
                <h2>Home do prontuário veterinário Tutor + Pet</h2>
                <p>Fluxo principal: cadastrar tutor e pet, localizar por qualquer dado relevante e abrir um histórico laboratorial centrado no pet.</p>
              </div>
              <span class="badge">Modelo 1:N Tutor → Pets</span>
            </div>
            <div class="pill-row">
              <button type="button" class="quick-link btn-inline" id="homeGoCadastro"><strong>Cadastro de tutor e pet</strong>Crie um novo tutor ou vincule outro pet a um tutor já existente.</button>
              <button type="button" class="quick-link btn-inline" id="homeGoConsulta"><strong>Consulta de tutor/pet</strong>Pesquise por nome, CPF/ID, telefone, microchip ou nome do pet.</button>
            </div>
            <div class="summary-strip">
              <div class="summary-box"><span>Tutores cadastrados</span><strong>${state.tutors.length}</strong></div>
              <div class="summary-box"><span>Pets vinculados</span><strong>${countPets()}</strong></div>
              <div class="summary-box"><span>Registros laboratoriais</span><strong>${countRecords()}</strong></div>
              <div class="summary-box"><span>Resultados fora da referência</span><strong>${alerts.length}</strong></div>
            </div>
          </article>

          <div class="grid grid-2">
            <article class="card">
              <h3>Navegação rápida</h3>
              <div class="grid">
                <button type="button" class="action-tile" id="navCadastroBtn"><strong>Cadastro tutor + pet</strong>Dados completos do tutor e dados zootécnicos/identificação do pet.</button>
                <button type="button" class="action-tile" id="navConsultaBtn"><strong>Consulta tutor/pet</strong>Busca única com cards reutilizáveis de tutor e pet.</button>
              </div>
            </article>
            <article class="card">
              <h3>Dados reais carregados da API</h3>
              <p class="muted">Tutor retornado pelo backend com mais de um pet para demonstrar a relação 1:N.</p>
              ${tutorWithManyPets ? renderTutorCard(tutorWithManyPets, { showPetsPreview: true, actionLabel: 'Abrir tutor na consulta', actionId: 'previewTutorAction' }) : '<p class="muted">Sem tutor com múltiplos pets.</p>'}
            </article>
          </div>

          <article class="card">
            <div class="section-title">
              <div>
                <h3>Alertas laboratoriais em destaque</h3>
                <p class="muted">Resultados fora da faixa aparecem em vermelho, com badge e indicação textual de alto/baixo/fora da referência.</p>
              </div>
            </div>
            <div class="grid grid-2">
              ${alerts.slice(0, 4).map(({ pet, record, analyte }) => {
                const status = analyzeMeasurement(analyte.value, analyte.refMin, analyte.refMax);
                return `
                  <div class="outline-box">
                    <div class="helper-row">
                      <strong>${pet.name} • ${analyte.name}</strong>
                      ${renderStatusBadge(status)}
                    </div>
                    <p class="muted">${formatDate(record.examDate)} • ${labelForPanel(record.panel)} • ${record.examType}</p>
                    <p class="result-critical">${formatValue(analyte.value)} ${analyte.unit} | Referência: ${formatRange(analyte.refMin, analyte.refMax)} (${status.text})</p>
                  </div>
                `;
              }).join('') || '<div class="empty-state">Nenhum alerta fora da faixa no momento.</div>'}
            </div>
          </article>
        </div>
      `;

      document.getElementById('homeGoCadastro').onclick = () => navigate('cadastro');
      document.getElementById('homeGoConsulta').onclick = () => navigate('consulta');
      document.getElementById('navCadastroBtn').onclick = () => navigate('cadastro');
      document.getElementById('navConsultaBtn').onclick = () => navigate('consulta');
      const previewAction = document.getElementById('previewTutorAction');
      if (previewAction && tutorWithManyPets) {
        previewAction.onclick = async () => {
          navigate('consulta');
          await loadPetHistory(tutorWithManyPets.pets[0]?.id || '', 'history');
        };
      }
    }

    function renderCadastro() {
      const tutorOptions = state.tutors.map((tutor) => `<option value="${tutor.id}">${tutor.name} • ${tutor.documentId}</option>`).join('');
      routes.cadastro.innerHTML = `
        <div class="grid grid-2">
          ${renderApiBanner()}
          <article class="card">
            <div class="section-title">
              <div>
                <h2>Cadastro de tutor e pet</h2>
                <p class="muted">Este formulário grava tutor e pet diretamente no backend para que os dados reapareçam nas próximas consultas.</p>
              </div>
              <span class="badge">Relacionamento 1:N</span>
            </div>
            <form id="registrationForm" class="grid">
              <div class="outline-box">
                <div class="helper-row">
                  <h3>Vínculo do cadastro</h3>
                  <div class="pill-row" role="radiogroup" aria-label="Modo de vínculo do tutor">
                    <label><input type="radio" name="linkMode" value="new" checked /> Novo tutor</label>
                    <label><input type="radio" name="linkMode" value="existing" /> Tutor existente</label>
                  </div>
                </div>
                <div id="existingTutorBlock" hidden style="margin-top:.8rem;">
                  <label for="existingTutorId">Selecionar tutor existente *</label>
                  <select id="existingTutorId" name="existingTutorId">
                    <option value="">Selecione</option>
                    ${tutorOptions}
                  </select>
                </div>
              </div>

              <div id="tutorFormBlock" class="outline-box">
                <h3>Dados do tutor</h3>
                <div class="form-grid">
                  ${field('Nome do tutor', 'tutorName', 'text', true)}
                  ${field('CPF/ID do tutor', 'tutorDocumentId', 'text', true)}
                  ${field('Telefone', 'tutorPhone', 'tel', true)}
                  ${field('E-mail', 'tutorEmail', 'email', true)}
                  <div style="grid-column: 1 / -1;">${field('Endereço', 'tutorAddress', 'text', true)}</div>
                </div>
                <div style="margin-top:.8rem;">
                  <label for="tutorNotes">Observações do tutor</label>
                  <textarea id="tutorNotes" name="tutorNotes" placeholder="Ex.: preferências de contato, contexto familiar, observações relevantes."></textarea>
                </div>
              </div>

              <div class="outline-box">
                <h3>Dados do pet</h3>
                <div class="form-grid">
                  ${field('Nome do pet', 'petName', 'text', true)}
                  <div>
                    <label for="petSpecies">Espécie *</label>
                    <select id="petSpecies" name="petSpecies" required>
                      <option value="">Selecione</option>
                      <option>Canino</option>
                      <option>Felino</option>
                      <option>Ave</option>
                      <option>Exótico</option>
                    </select>
                  </div>
                  ${field('Raça', 'petBreed', 'text', true)}
                  <div>
                    <label for="petSex">Sexo *</label>
                    <select id="petSex" name="petSex" required>
                      <option value="">Selecione</option>
                      <option>Macho</option>
                      <option>Fêmea</option>
                      <option>Indeterminado</option>
                    </select>
                  </div>
                  ${field('Data de nascimento', 'petBirthDate', 'text', true, 'dd/mm/yyyy, mm/yyyy ou yyyy', 'inputmode="numeric"')}
                  ${field('Peso (kg)', 'petWeight', 'number', true, '', 'step="0.1" min="0"')}
                  ${field('Cor/Pelagem', 'petCoat', 'text', true)}
                  ${field('Microchip/ID', 'petMicrochip', 'text')}
                </div>
                <div style="margin-top:.8rem;">
                  <label for="petNotes">Observações do pet</label>
                  <textarea id="petNotes" name="petNotes" placeholder="Ex.: comorbidades, comportamento, alergias, plano nutricional."></textarea>
                </div>
              </div>

              <div class="actions">
                <button type="submit" class="btn-primary btn-inline">Salvar tutor + pet</button>
                <button type="button" class="btn-secondary btn-inline" id="cadastroBackHome">Voltar para Home</button>
              </div>
              <p id="registrationStatus" class="status-line" role="status" aria-live="polite">${escapeHtml(state.cadastroStatus)}</p>
            </form>
          </article>

          <article class="card">
            <h3>Resumo atual da base da API</h3>
            <p class="muted">Os cards abaixo foram carregados do backend e reutilizam os mesmos componentes da consulta.</p>
            <div class="stack">
              ${state.tutors.slice(0, 2).map((tutor) => renderTutorCard(tutor, { showPetsPreview: true })).join('')}
            </div>
          </article>
        </div>
      `;

      const form = document.getElementById('registrationForm');
      const tutorBlock = document.getElementById('tutorFormBlock');
      const existingTutorBlock = document.getElementById('existingTutorBlock');
      const linkModeInputs = Array.from(form.querySelectorAll('input[name="linkMode"]'));
      const existingTutorId = document.getElementById('existingTutorId');
      const tutorInputs = ['tutorName', 'tutorDocumentId', 'tutorPhone', 'tutorEmail', 'tutorAddress'].map((id) => document.getElementById(id));

      const syncMode = () => {
        const mode = linkModeInputs.find((input) => input.checked)?.value || 'new';
        const isNew = mode === 'new';
        tutorBlock.hidden = !isNew;
        existingTutorBlock.hidden = isNew;
        existingTutorId.required = !isNew;
        tutorInputs.forEach((input) => input.required = isNew);
      };
      linkModeInputs.forEach((input) => input.addEventListener('change', syncMode));
      syncMode();

      document.getElementById('cadastroBackHome').onclick = () => navigate('home');

      form.onsubmit = async (event) => {
        event.preventDefault();
        syncMode();
        if (!form.checkValidity()) {
          form.reportValidity();
          return;
        }

        const data = Object.fromEntries(new FormData(form).entries());
        const ageInfo = calculateAgeLabelFromBirthDate(data.petBirthDate);
        if (!ageInfo.valid) {
          const birthDateInput = document.getElementById('petBirthDate');
          birthDateInput?.setCustomValidity(ageInfo.reason);
          birthDateInput?.reportValidity();
          if (birthDateInput) {
            birthDateInput.oninput = () => birthDateInput.setCustomValidity('');
          }
          return;
        }
        const pet = {
          name: data.petName,
          species: data.petSpecies,
          breed: data.petBreed,
          sex: data.petSex,
          birthDate: ageInfo.normalizedBirthDate,
          ageLabel: ageInfo.ageLabel,
          weight: Number(data.petWeight),
          coat: data.petCoat,
          microchip: data.petMicrochip,
          notes: data.petNotes || '',
        };

        state.apiBusy = true;
        state.apiError = '';
        state.apiMessage = 'Salvando tutor/pet no backend...';
        renderCadastro();

        try {
          let payload;
          if (data.linkMode === 'existing') {
            payload = await apiJson(`/api/tutors/${encodeURIComponent(data.existingTutorId)}/pets`, {
              method: 'POST',
              body: JSON.stringify(pet),
            });
            state.cadastroStatus = `Pet ${payload.pet.name} vinculado ao tutor ${payload.tutor.name} e persistido no banco de dados.`;
          } else {
            payload = await apiJson('/api/tutors', {
              method: 'POST',
              body: JSON.stringify({
                tutor: {
                  name: data.tutorName,
                  documentId: data.tutorDocumentId,
                  phone: data.tutorPhone,
                  email: data.tutorEmail,
                  address: data.tutorAddress,
                  notes: data.tutorNotes || '',
                },
                pet,
              }),
            });
            state.cadastroStatus = `Tutor ${payload.tutor.name} cadastrado com o pet ${payload.pet.name} e persistido no banco de dados.`;
          }

          syncTutorInState(payload.tutor);
          state.selectedTutorId = payload.tutor.id;
          state.selectedPetId = payload.pet.id;
          state.consultaMode = 'overview';
          form.reset();
        } catch (error) {
          state.apiError = error.message || 'Não foi possível salvar tutor/pet.';
        } finally {
          state.apiBusy = false;
          state.apiMessage = '';
          renderCadastro();
        }
      };
    }

    function renderConsulta() {
      const matches = state.searchResults;
      const selectedTutor = getSelectedTutor();
      const selectedPet = getSelectedPet();
      routes.consulta.innerHTML = `
        <div class="grid split-layout">
          ${renderApiBanner()}
          <div class="stack">
            <article class="card">
              <div class="section-title">
                <div>
                  <h2>Consulta de tutor/pet</h2>
                  <p class="muted">Busca unificada via API por dados do tutor ou do pet. Selecione um pet para abrir o histórico centrado nele.</p>
                </div>
              </div>
              <form id="searchForm" class="grid">
                <div>
                  <label for="searchInput">Buscar por tutor ou pet</label>
                  <input id="searchInput" name="searchInput" placeholder="Nome do tutor, CPF/ID, telefone, e-mail, nome do pet, microchip, espécie..." value="${escapeAttr(state.searchTerm)}" />
                </div>
                <div class="record-toolbar">
                  <button type="submit" class="btn-primary btn-inline">Buscar</button>
                  <button type="button" class="btn-secondary btn-inline" id="clearSearchBtn">Limpar</button>
                </div>
              </form>
              <div id="searchResults" class="search-result-list">
                ${matches.length ? matches.map((match) => renderSearchResult(match)).join('') : '<div class="empty-state">Nenhum tutor/pet encontrado com o termo informado.</div>'}
              </div>
            </article>
          </div>

          <div class="stack">
            ${selectedTutor && selectedPet ? renderSelectedPetWorkspace(selectedTutor, selectedPet) : `
              <article class="card">
                <h3>Nenhum pet selecionado</h3>
                <p class="muted">Selecione um pet nos resultados para carregar o histórico real do backend.</p>
              </article>
            `}
          </div>
        </div>
      `;

      const searchForm = document.getElementById('searchForm');
      searchForm.onsubmit = async (event) => {
        event.preventDefault();
        await runSearch(document.getElementById('searchInput').value.trim());
      };
      document.getElementById('clearSearchBtn').onclick = async () => {
        await runSearch('');
      };

      document.querySelectorAll('[data-select-pet]').forEach((button) => {
        button.onclick = async () => {
          state.addRecordStatus = '';
          state.ckdPredictionResult = null;
          state.ckdPredictionError = '';
          state.ckdPredictionBusy = false;
          state.ckdFuturePredictionResult = null;
          state.ckdFuturePredictionError = '';
          state.ckdFuturePredictionBusy = false;
          await loadPetHistory(button.dataset.petId, 'overview');
          window.scrollTo({ top: 0, behavior: 'smooth' });
        };
      });

      if (selectedTutor && selectedPet) {
        wireWorkspace(selectedTutor, selectedPet);
        if (state.consultaMode === 'history') {
          setTimeout(() => drawTrendCharts(selectedPet), 0);
        }
      }
    }

    function renderSearchResult({ tutor, petMatches, tutorMatched }) {
      return `
        <article class="card tutor-card">
          <div class="helper-row">
            <div>
              <h3>${escapeHtml(tutor.name)}</h3>
              <p class="muted">${escapeHtml(tutor.documentId)} • ${escapeHtml(tutor.phone)} • ${escapeHtml(tutor.email)}</p>
            </div>
            <div class="pill-row">
              ${tutorMatched ? '<span class="badge">Tutor corresponde à busca</span>' : ''}
              <span class="badge">${tutor.pets.length} pet(s)</span>
            </div>
          </div>
          <div class="pet-grid">
            ${petMatches.map((pet) => renderPetCard(tutor, pet, { selectable: true, compact: true })).join('')}
          </div>
        </article>
      `;
    }

    function renderSelectedPetWorkspace(tutor, pet) {
      const editingRecord = pet.records.find((record) => record.id === state.editingRecordId) || null;
      return `
        <article class="card tutor-card">
          <div class="section-title">
            <div>
              <h3>Tutor</h3>
              <p class="muted">Informações do tutor.</p>
            </div>
            <span class="badge">Tutor ${escapeHtml(tutor.documentId)}</span>
          </div>
          ${renderTutorCard(tutor, { showPetsPreview: false })}
          <div class="actions" style="margin-top:1rem;">
            <button type="button" id="actionEditTutor" class="btn-secondary btn-inline">Editar tutor</button>
            <button type="button" id="actionDeleteTutor" class="btn-danger btn-inline">Excluir tutor</button>
          </div>
        </article>

        <article class="card">
          <div class="section-title">
            <div>
              <h3>Pet</h3>
              <p class="muted">Selecione a ação desejada para este pet.</p>
            </div>
            <span class="badge">${pet.records.length} registro(s)</span>
          </div>
          ${renderPetCard(tutor, pet, { selected: true })}
          <div class="actions" style="margin-top:1rem;">
            <button type="button" id="actionEditPet" class="btn-secondary btn-inline">Editar pet</button>
            <button type="button" id="actionDeletePet" class="btn-danger btn-inline">Excluir pet</button>
            <button type="button" id="actionAddRecord" class="btn-primary btn-inline">Adicionar registro manual</button>
            <button type="button" id="actionImportPdf" class="btn-secondary btn-inline">Importar PDF de exames</button>
            <button type="button" id="actionHistory" class="btn-secondary btn-inline">Ver histórico atualizado</button>
          </div>
        </article>

        ${state.consultaMode === 'editTutor' ? renderEditTutorSection(tutor) : ''}
        ${state.consultaMode === 'editPet' ? renderEditPetSection(pet) : ''}
        ${state.consultaMode === 'newRecord' ? renderAddRecordSection(pet) : ''}
        ${state.consultaMode === 'editRecord' && editingRecord ? renderEditRecordSection(pet, editingRecord) : ''}
        ${state.consultaMode === 'importPdf' ? renderImportPdfSection(pet) : ''}
        ${state.consultaMode === 'history' ? renderHistorySection(tutor, pet) : ''}
      `;
    }

    function wireWorkspace(tutor, pet) {
      const editTutorBtn = document.getElementById('actionEditTutor');
      const deleteTutorBtn = document.getElementById('actionDeleteTutor');
      const editPetBtn = document.getElementById('actionEditPet');
      const deletePetBtn = document.getElementById('actionDeletePet');
      const addBtn = document.getElementById('actionAddRecord');
      const importBtn = document.getElementById('actionImportPdf');
      const historyBtn = document.getElementById('actionHistory');
      if (editTutorBtn) {
        editTutorBtn.onclick = () => {
          state.consultaMode = 'editTutor';
          resetWorkspaceMessage();
          renderConsulta();
        };
      }
      if (deleteTutorBtn) {
        deleteTutorBtn.onclick = async () => {
          if (!window.confirm(`Excluir o tutor ${tutor.name} e todos os pets/registros vinculados?`)) return;
          state.apiBusy = true;
          state.apiError = '';
          state.apiMessage = `Excluindo tutor ${tutor.name} e seus vínculos...`;
          renderConsulta();
          try {
            await apiJson(`/api/tutors/${encodeURIComponent(tutor.id)}`, { method: 'DELETE' });
            removeTutorFromState(tutor.id);
            state.searchResults = state.searchResults.filter((item) => item.tutor.id !== tutor.id);
            state.consultaMode = 'overview';
            state.addRecordStatus = `Tutor ${tutor.name} removido com todos os pets e exames vinculados.`;
          } catch (error) {
            state.apiError = error.message || 'Não foi possível excluir o tutor.';
          } finally {
            state.apiBusy = false;
            state.apiMessage = '';
            if (!state.selectedTutorId) {
              renderConsulta();
            } else {
              await runSearch(state.searchTerm);
              renderConsulta();
            }
          }
        };
      }
      if (editPetBtn) {
        editPetBtn.onclick = () => {
          state.consultaMode = 'editPet';
          resetWorkspaceMessage();
          renderConsulta();
        };
      }
      if (deletePetBtn) {
        deletePetBtn.onclick = async () => {
          if (!window.confirm(`Excluir o pet ${pet.name} e todos os registros laboratoriais vinculados?`)) return;
          state.apiBusy = true;
          state.apiError = '';
          state.apiMessage = `Excluindo pet ${pet.name} e seus exames...`;
          renderConsulta();
          try {
            const payload = await apiJson(`/api/pets/${encodeURIComponent(pet.id)}`, { method: 'DELETE' });
            syncTutorInState(payload.tutor);
            state.selectedTutorId = payload.tutor.id;
            state.selectedPetId = payload.tutor.pets[0]?.id || null;
            state.consultaMode = 'overview';
            state.addRecordStatus = `Pet ${pet.name} removido com seus exames vinculados.`;
          } catch (error) {
            state.apiError = error.message || 'Não foi possível excluir o pet.';
          } finally {
            state.apiBusy = false;
            state.apiMessage = '';
            await runSearch(state.searchTerm);
            renderConsulta();
          }
        };
      }
      if (addBtn) {
        addBtn.onclick = () => {
          state.consultaMode = 'newRecord';
          state.editingRecordId = null;
          resetWorkspaceMessage();
          renderConsulta();
        };
      }
      if (importBtn) {
        importBtn.onclick = () => {
          state.consultaMode = 'importPdf';
          state.editingRecordId = null;
          resetWorkspaceMessage();
          renderConsulta();
        };
      }
      if (historyBtn) {
        historyBtn.onclick = async () => {
          state.editingRecordId = null;
          await loadPetHistory(pet.id, 'history');
        };
      }

      const runCkdPredictionBtn = document.getElementById('runCkdPredictionBtn');
      if (runCkdPredictionBtn) {
        runCkdPredictionBtn.onclick = async () => {
          await runCkdPrediction(pet.id);
        };
      }

      const runCkdFuturePredictionBtn = document.getElementById('runCkdFuturePredictionBtn');
      if (runCkdFuturePredictionBtn) {
        runCkdFuturePredictionBtn.onclick = async () => {
          await runCkdFuturePrediction(pet.id);
        };
      }

      document.querySelectorAll('[data-edit-record]').forEach((button) => {
        button.onclick = () => {
          state.editingRecordId = button.dataset.editRecord;
          state.consultaMode = 'editRecord';
          resetWorkspaceMessage();
          renderConsulta();
        };
      });
      document.querySelectorAll('[data-delete-record]').forEach((button) => {
        button.onclick = async () => {
          const recordId = button.dataset.deleteRecord;
          if (!window.confirm('Excluir este registro e todos os analitos vinculados?')) return;
          state.apiBusy = true;
          state.apiError = '';
          state.apiMessage = `Excluindo registro de ${pet.name}...`;
          renderConsulta();
          try {
            const payload = await apiJson(`/api/pets/${encodeURIComponent(pet.id)}/records/${encodeURIComponent(recordId)}`, {
              method: 'DELETE',
            });
            syncTutorInState(payload.tutor);
            state.selectedTutorId = payload.tutor.id;
            state.selectedPetId = payload.pet.id;
            state.editingRecordId = null;
            state.consultaMode = 'history';
            state.addRecordStatus = 'Registro excluído com sucesso.';
          } catch (error) {
            state.apiError = error.message || 'Não foi possível excluir o registro.';
          } finally {
            state.apiBusy = false;
            state.apiMessage = '';
            await runSearch(state.searchTerm);
            renderConsulta();
          }
        };
      });

      const tutorForm = document.getElementById('editTutorForm');
      if (tutorForm) {
        document.getElementById('cancelTutorEditBtn').onclick = () => {
          state.consultaMode = 'overview';
          renderConsulta();
        };
        tutorForm.onsubmit = async (event) => {
          event.preventDefault();
          if (!tutorForm.checkValidity()) {
            tutorForm.reportValidity();
            return;
          }
          const data = Object.fromEntries(new FormData(tutorForm).entries());
          state.apiBusy = true;
          state.apiError = '';
          state.apiMessage = `Atualizando tutor ${tutor.name}...`;
          renderConsulta();
          try {
            const payload = await apiJson(`/api/tutors/${encodeURIComponent(tutor.id)}`, {
              method: 'PUT',
              body: JSON.stringify({
                name: data.tutorName,
                documentId: data.tutorDocumentId,
                phone: data.tutorPhone,
                email: data.tutorEmail,
                address: data.tutorAddress,
                notes: data.tutorNotes || '',
              }),
            });
            syncTutorInState(payload.tutor);
            state.addRecordStatus = `Tutor ${payload.tutor.name} atualizado com sucesso.`;
            state.consultaMode = 'overview';
          } catch (error) {
            state.apiError = error.message || 'Não foi possível atualizar o tutor.';
          } finally {
            state.apiBusy = false;
            state.apiMessage = '';
            await runSearch(state.searchTerm);
            renderConsulta();
          }
        };
      }

      const petForm = document.getElementById('editPetForm');
      if (petForm) {
        document.getElementById('cancelPetEditBtn').onclick = () => {
          state.consultaMode = 'overview';
          renderConsulta();
        };
        petForm.onsubmit = async (event) => {
          event.preventDefault();
          if (!petForm.checkValidity()) {
            petForm.reportValidity();
            return;
          }
          const data = Object.fromEntries(new FormData(petForm).entries());
          const ageInfo = calculateAgeLabelFromBirthDate(data.petBirthDate);
          if (!ageInfo.valid) {
            const birthDateInput = document.getElementById('petBirthDate');
            birthDateInput?.setCustomValidity(ageInfo.reason);
            birthDateInput?.reportValidity();
            if (birthDateInput) {
              birthDateInput.oninput = () => birthDateInput.setCustomValidity('');
            }
            return;
          }
          state.apiBusy = true;
          state.apiError = '';
          state.apiMessage = `Atualizando pet ${pet.name}...`;
          renderConsulta();
          try {
            const payload = await apiJson(`/api/pets/${encodeURIComponent(pet.id)}`, {
              method: 'PUT',
              body: JSON.stringify({
                name: data.petName,
                species: data.petSpecies,
                breed: data.petBreed,
                sex: data.petSex,
                birthDate: ageInfo.normalizedBirthDate,
                ageLabel: ageInfo.ageLabel,
                weight: Number(data.petWeight),
                coat: data.petCoat,
                microchip: data.petMicrochip,
                notes: data.petNotes || '',
              }),
            });
            syncTutorInState(payload.tutor);
            state.selectedTutorId = payload.tutor.id;
            state.selectedPetId = payload.pet.id;
            state.addRecordStatus = `Dados do pet ${payload.pet.name} atualizados com sucesso.`;
            state.consultaMode = 'overview';
          } catch (error) {
            state.apiError = error.message || 'Não foi possível atualizar o pet.';
          } finally {
            state.apiBusy = false;
            state.apiMessage = '';
            await runSearch(state.searchTerm);
            renderConsulta();
          }
        };
      }

      const form = document.getElementById('recordForm');
      const editRecordForm = document.getElementById('editRecordForm');
      const importForm = document.getElementById('pdfImportForm');
      if (importForm) {
        const cancelImportButton = document.getElementById('cancelImportBtn');
        if (cancelImportButton) {
          cancelImportButton.onclick = () => {
            state.consultaMode = 'overview';
            resetWorkspaceMessage();
            renderConsulta();
          };
        }

        importForm.onsubmit = async (event) => {
          event.preventDefault();
          if (!importForm.checkValidity()) {
            importForm.reportValidity();
            return;
          }

          const formData = new FormData(importForm);
          state.apiBusy = true;
          state.apiError = '';
          state.apiMessage = `Importando PDF laboratorial de ${pet.name} com OCR e reconstrução por layout...`;
          renderConsulta();

          try {
            const payload = await apiForm(`/api/pets/${encodeURIComponent(pet.id)}/records/import-pdf`, formData);
            syncTutorInState(payload.tutor);
            state.selectedTutorId = payload.tutor.id;
            state.selectedPetId = payload.pet.id;
            state.addRecordStatus = `PDF importado para ${payload.pet.name}: ${payload.importedRecords} registro(s) e ${payload.importedAnalytes} analito(s) persistidos no banco de dados.`;
            state.editingRecordId = null;
            state.consultaMode = 'history';
          } catch (error) {
            state.apiError = error.message || 'Não foi possível importar o PDF do pet.';
          } finally {
            state.apiBusy = false;
            state.apiMessage = '';
            renderConsulta();
          }
        };
      }

      if (form) {
        wireRecordForm(form, {
          pet,
          mode: 'create',
          endpoint: `/api/pets/${encodeURIComponent(pet.id)}/records`,
          panelId: 'panel',
          subgroupId: 'subgroup',
          analyteRowsId: 'analyteRows',
          addAnalyteBtnId: 'addAnalyteBtn',
          cancelBtnId: 'cancelRecordBtn',
        });
      }

      if (editRecordForm) {
        wireRecordForm(editRecordForm, {
          pet,
          mode: 'edit',
          endpoint: `/api/pets/${encodeURIComponent(pet.id)}/records/${encodeURIComponent(state.editingRecordId || '')}`,
          panelId: 'editPanel',
          subgroupId: 'editSubgroup',
          analyteRowsId: 'editAnalyteRows',
          addAnalyteBtnId: 'addEditAnalyteBtn',
          cancelBtnId: 'cancelEditRecordBtn',
        });
      }
    }

    function wireAnalyteRemoveButtons() {
      document.querySelectorAll('[data-remove-analyte]').forEach((button) => {
        button.onclick = () => {
          const rows = document.querySelectorAll('.analyte-row');
          if (rows.length === 1) return;
          button.closest('.analyte-row').remove();
        };
      });
    }

    function renderUnitOptions() {
      return UNIT_OPTIONS.map((unit) => `<option value="${escapeAttr(unit)}">${escapeHtml(unit)}</option>`).join('');
    }

    function syncUnitInput(row) {
      const select = row.querySelector('[data-unit-select]');
      const manualInput = row.querySelector('[data-unit-manual]');
      if (!select || !manualInput) return;
      const usingManualValue = select.value === UNIT_OTHER_VALUE;
      manualInput.hidden = !usingManualValue;
      manualInput.disabled = !usingManualValue;
      manualInput.required = usingManualValue;
      if (!usingManualValue) {
        manualInput.value = '';
      }
    }

    function wireUnitSelectors(container = document) {
      container.querySelectorAll('.analyte-row').forEach((row) => {
        const select = row.querySelector('[data-unit-select]');
        if (!select || select.dataset.bound === 'true') return;
        select.dataset.bound = 'true';
        select.addEventListener('change', () => syncUnitInput(row));
        syncUnitInput(row);
      });
    }

    function getAnalyteUnitValue(row) {
      const select = row.querySelector('[data-unit-select]');
      const manualInput = row.querySelector('[data-unit-manual]');
      if (!select) return row.querySelector('[name="analyteUnit"]')?.value || '';
      return select.value === UNIT_OTHER_VALUE ? manualInput.value.trim() : select.value;
    }

    function renderEditTutorSection(tutor) {
      return `
        <article class="card">
          <div class="section-title">
            <div>
              <h3>Editar tutor</h3>
              <p class="muted">Atualize os dados cadastrais de ${escapeHtml(tutor.name)}.</p>
            </div>
          </div>
          <form id="editTutorForm" class="grid">
            <div class="form-grid">
              ${field('Nome do tutor', 'tutorName', 'text', true, '', `value="${escapeAttr(tutor.name)}"`)}
              ${field('CPF/ID do tutor', 'tutorDocumentId', 'text', true, '', `value="${escapeAttr(tutor.documentId)}"`)}
              ${field('Telefone', 'tutorPhone', 'tel', true, '', `value="${escapeAttr(tutor.phone)}"`)}
              ${field('E-mail', 'tutorEmail', 'email', true, '', `value="${escapeAttr(tutor.email)}"`)}
              <div style="grid-column: 1 / -1;">${field('Endereço', 'tutorAddress', 'text', true, '', `value="${escapeAttr(tutor.address)}"`)}</div>
            </div>
            <div>
              <label for="tutorNotes">Observações do tutor</label>
              <textarea id="tutorNotes" name="tutorNotes" placeholder="Ex.: preferências de contato, contexto familiar, observações relevantes.">${escapeHtml(tutor.notes || '')}</textarea>
            </div>
            <div class="actions">
              <button type="submit" class="btn-primary btn-inline">Salvar alterações</button>
              <button type="button" class="btn-secondary btn-inline" id="cancelTutorEditBtn">Cancelar</button>
            </div>
            <p class="status-line" role="status" aria-live="polite">${escapeHtml(state.addRecordStatus)}</p>
          </form>
        </article>
      `;
    }

    function renderEditPetSection(pet) {
      return `
        <article class="card">
          <div class="section-title">
            <div>
              <h3>Editar pet</h3>
              <p class="muted">Atualize os dados de identificação do pet ${escapeHtml(pet.name)}.</p>
            </div>
          </div>
          <form id="editPetForm" class="grid">
            <div class="form-grid">
              ${field('Nome do pet', 'petName', 'text', true, '', `value="${escapeAttr(pet.name)}"`)}
              <div>
                <label for="petSpecies">Espécie *</label>
                <select id="petSpecies" name="petSpecies" required>${renderSimpleOptions(['Canino', 'Felino', 'Ave', 'Exótico'], pet.species)}</select>
              </div>
              ${field('Raça', 'petBreed', 'text', true, '', `value="${escapeAttr(pet.breed)}"`)}
              <div>
                <label for="petSex">Sexo *</label>
                <select id="petSex" name="petSex" required>${renderSimpleOptions(['Macho', 'Fêmea', 'Indeterminado'], pet.sex)}</select>
              </div>
              ${field('Data de nascimento', 'petBirthDate', 'text', true, 'dd/mm/yyyy, mm/yyyy ou yyyy', `inputmode="numeric" value="${escapeAttr(pet.birthDate)}"`)}
              ${field('Peso (kg)', 'petWeight', 'number', true, '', `step="0.1" min="0" value="${escapeAttr(pet.weight ?? '')}"`)}
              ${field('Cor/Pelagem', 'petCoat', 'text', true, '', `value="${escapeAttr(pet.coat)}"`)}
              ${field('Microchip/ID', 'petMicrochip', 'text', false, '', `value="${escapeAttr(pet.microchip)}"`)}
            </div>
            <div>
              <label for="petNotes">Observações do pet</label>
              <textarea id="petNotes" name="petNotes" placeholder="Ex.: comorbidades, comportamento, alergias, plano nutricional.">${escapeHtml(pet.notes || '')}</textarea>
            </div>
            <div class="actions">
              <button type="submit" class="btn-primary btn-inline">Salvar alterações</button>
              <button type="button" class="btn-secondary btn-inline" id="cancelPetEditBtn">Cancelar</button>
            </div>
            <p class="status-line" role="status" aria-live="polite">${escapeHtml(state.addRecordStatus)}</p>
          </form>
        </article>
      `;
    }

    function renderAddRecordSection(pet) {
      return `
        <article class="card">
          <div class="section-title">
            <div>
              <h3>Adicionar novo registro laboratorial</h3>
              <p class="muted">Novo evento vinculado ao pet ${escapeHtml(pet.name)}.</p>
            </div>
            <span class="badge">Painéis padronizados</span>
          </div>
          <form id="recordForm" class="grid">
            <div class="form-grid">
              ${field('Data do exame', 'examDate', 'date', true)}
              ${field('Nome do exame', 'examType', 'text', true, 'Ex.: Perfil hepático, Hemograma completo')}
              <div>
                <label for="panel">Painel laboratorial *</label>
                <select id="panel" name="panel" required>
                  ${renderPanelOptions()}
                </select>
              </div>
              <div>
                <label for="subgroup">Subgrupo</label>
                <select id="subgroup" name="subgroup"></select>
              </div>
            </div>
            <div>
              <div class="helper-row">
                <h4>Resultados/analitos</h4>
                <button type="button" id="addAnalyteBtn" class="btn-secondary btn-inline">Adicionar analito</button>
              </div>
              <div id="analyteRows" class="stack">${analyteRowTemplate()}</div>
            </div>
            <div>
              <label for="observations">Observações do registro</label>
              <textarea id="observations" name="observations" placeholder="Ex.: preparo, jejum, intercorrências, interpretação clínica complementar."></textarea>
            </div>
            <div class="actions">
              <button type="submit" class="btn-primary btn-inline">Salvar registro</button>
              <button type="button" class="btn-secondary btn-inline" id="cancelRecordBtn">Cancelar</button>
            </div>
            <p class="status-line" role="status" aria-live="polite">${escapeHtml(state.addRecordStatus)}</p>
          </form>
        </article>
      `;
    }

    function renderEditRecordSection(pet, record) {
      return `
        <article class="card">
          <div class="section-title">
            <div>
              <h3>Editar registro laboratorial</h3>
              <p class="muted">Atualize o exame ${escapeHtml(record.examType)} do pet ${escapeHtml(pet.name)}.</p>
            </div>
            <span class="badge">${formatDate(record.examDate)}</span>
          </div>
          <form id="editRecordForm" class="grid">
            <div class="form-grid">
              ${field('Data do exame', 'examDate', 'date', true, '', `value="${escapeAttr(record.examDate)}"`)}
              ${field('Nome do exame', 'examType', 'text', true, 'Ex.: Perfil hepático, Hemograma completo', `value="${escapeAttr(record.examType)}"`)}
              <div>
                <label for="editPanel">Painel laboratorial *</label>
                <select id="editPanel" name="panel" required>${renderPanelOptions(record.panel)}</select>
              </div>
              <div>
                <label for="editSubgroup">Subgrupo</label>
                <select id="editSubgroup" name="subgroup" data-selected-value="${escapeAttr(record.subgroup || '')}"></select>
              </div>
            </div>
            <div>
              <div class="helper-row">
                <h4>Resultados/analitos</h4>
                <button type="button" id="addEditAnalyteBtn" class="btn-secondary btn-inline">Adicionar analito</button>
              </div>
              <div id="editAnalyteRows" class="stack">${record.analytes.map((analyte) => analyteRowTemplate(analyte)).join('')}</div>
            </div>
            <div>
              <label for="observations">Observações do registro</label>
              <textarea id="observations" name="observations" placeholder="Ex.: preparo, jejum, intercorrências, interpretação clínica complementar.">${escapeHtml(record.observations || '')}</textarea>
            </div>
            <div class="actions">
              <button type="submit" class="btn-primary btn-inline">Salvar alterações</button>
              <button type="button" class="btn-secondary btn-inline" id="cancelEditRecordBtn">Cancelar</button>
            </div>
            <p class="status-line" role="status" aria-live="polite">${escapeHtml(state.addRecordStatus)}</p>
          </form>
        </article>
      `;
    }

    function renderImportPdfSection(pet) {
      return `
        <article class="card">
          <div class="section-title">
            <div>
              <h3>Importar analitos por PDF</h3>
              <p class="muted">Envie um PDF do pet ${escapeHtml(pet.name)}. A extração usa OCR nativo de PDF e ignora dados do paciente/laboratório para focar apenas em exames.</p>
            </div>
            <span class="badge">Persistência automática</span>
          </div>
          <form id="pdfImportForm" class="grid" enctype="multipart/form-data">
            <input type="hidden" name="pet_id" value="${escapeAttr(pet.id)}" />
            <div class="form-grid">
              <div>
                <label for="pdf_file">Arquivo PDF *</label>
                <input id="pdf_file" name="file" type="file" accept="application/pdf,.pdf" required />
              </div>
            </div>
            <div class="outline-box">
              <strong>O que será importado</strong>
              <p class="muted" style="margin:.45rem 0 0;">Somente analitos, resultados, valores de referência e observações. Informações do paciente, tutor e laboratório serão desconsideradas.</p>
            </div>
            <div class="actions">
              <button type="submit" class="btn-primary btn-inline">Processar PDF</button>
              <button type="button" class="btn-secondary btn-inline" id="cancelImportBtn">Cancelar</button>
            </div>
            <p class="status-line" role="status" aria-live="polite">${escapeHtml(state.addRecordStatus)}</p>
          </form>
        </article>
      `;
    }

    function renderHistorySection(tutor, pet) {
      const grouped = PANEL_ORDER.map((panel) => ({
        ...panel,
        records: pet.records
          .filter((record) => record.panel === panel.key)
          .sort((a, b) => String(b.examDate).localeCompare(String(a.examDate))),
      })).filter((panel) => panel.records.length);

      return `
        <article class="card">
          <div class="section-title">
            <div>
              <h3>Histórico laboratorial centrado no pet</h3>
              <p class="muted">Tutor: ${escapeHtml(tutor.name)} • Pet: ${escapeHtml(pet.name)}. Painéis exibidos na ordem laboratorial solicitada.</p>
            </div>
            <span class="badge">${pet.records.length} registro(s)</span>
          </div>
          <p class="status-line">${escapeHtml(state.addRecordStatus)}</p>
          <div class="actions">
            ${String(pet.species || "").toLowerCase().includes("fel") || String(pet.species || "").toLowerCase().includes("cat") ? `<button type="button" id="runCkdPredictionBtn" class="btn-primary btn-inline">Avaliar risco de DRC</button><button type="button" id="runCkdFuturePredictionBtn" class="btn-success btn-inline">Risco DRC em 12 meses</button>` : ''}
          </div>
          ${renderCkdPredictionBox()}
          ${renderCkdFuturePredictionBox()}
          <div class="grid">
            ${grouped.length ? grouped.map((panel) => renderPanelHistory(panel)).join('') : '<div class="empty-state">Nenhum registro laboratorial para este pet.</div>'}
          </div>
        </article>
        <article class="card">
          <div class="section-title">
            <div>
              <h3>Gráficos evolutivos</h3>
              <p class="muted">O gráfico aparece quando um analito possui múltiplas medições para o mesmo pet.</p>
            </div>
          </div>
          <div id="trendChartGrid" class="grid grid-2"></div>
        </article>
      `;
    }

    function renderCkdPredictionBox() {
      if (state.ckdPredictionBusy) return '<div class="status-line">Executando predição de DRC...</div>';
      if (state.ckdPredictionError) return `<div class="status-line" style="color:var(--danger);">${escapeHtml(state.ckdPredictionError)}</div>`;
      if (!state.ckdPredictionResult) return '';
      const r = state.ckdPredictionResult;
      return `<div class="outline-box"><strong>Risco DRC:</strong> ${escapeHtml(String(r.riskLevel || 'indisponível'))} • Score: ${escapeHtml(String(r.riskScore ?? '-'))}<br/>Modelo: ${escapeHtml(String(r.modelVersion || '-'))} • Data: ${escapeHtml(String(r.predictionDate || '-'))}<br/>Faltantes: ${(r.missingFeatures || []).length ? escapeHtml(r.missingFeatures.join(', ')) : 'nenhum'}<br/><small>${escapeHtml(String(r.message || ''))}</small></div>`;
    }

    function renderCkdFuturePredictionBox() {
      if (state.ckdFuturePredictionBusy) return '<div class="status-line">Executando predição prospectiva...</div>';
      if (state.ckdFuturePredictionError) return `<div class="status-line" style="color:var(--danger);">${escapeHtml(state.ckdFuturePredictionError)}</div>`;
      if (!state.ckdFuturePredictionResult) return '';
      const r = state.ckdFuturePredictionResult;
      const warn = r.clinicalWarning ? `<br/><small style="color:var(--warning-text, #b45309);">⚠ ${escapeHtml(r.clinicalWarning)}</small>` : '';
      return `<div class="outline-box"><strong>Risco prospectivo (12 m):</strong> ${escapeHtml(String(r.riskLevel || 'indisponível'))} • Score: ${escapeHtml(String(r.riskScore ?? '-'))}<br/>Modelo: ${escapeHtml(String(r.modelVersion || '-'))} • Data: ${escapeHtml(String(r.predictionDate || '-'))}<br/>Faltantes: ${(r.missingFeatures || []).length ? escapeHtml(r.missingFeatures.join(', ')) : 'nenhum'}<br/><small>${escapeHtml(String(r.message || ''))}</small>${warn}</div>`;
    }

    function renderPanelHistory(panelMeta) {
      const subgroups = panelMeta.key === 'hemograma' ? panelMeta.subgroups : [''];
      const subgroupBlocks = [];

      subgroups.forEach((subgroup) => {
        const filtered = panelMeta.records.filter((record) => subgroup ? record.subgroup === subgroup : true);
        if (!filtered.length) return;
        subgroupBlocks.push(`
          ${subgroup ? `<h4 class="subgroup-title">${subgroup}</h4>` : ''}
          ${filtered.map((record) => renderResultsTable(record)).join('')}
        `);
      });

      const nonMapped = panelMeta.records.filter((record) => panelMeta.key === 'hemograma' ? !panelMeta.subgroups.includes(record.subgroup) : false);
      if (nonMapped.length) {
        subgroupBlocks.push(nonMapped.map((record) => renderResultsTable(record)).join(''));
      }

      return `
        <details open>
          <summary>${panelMeta.label}</summary>
          <div class="panel-content">
            ${subgroupBlocks.join('')}
          </div>
        </details>
      `;
    }

    function renderResultsTable(record) {
      return `
        <article class="outline-box" style="margin-bottom:.8rem;">
          <div class="helper-row">
            <div>
              <strong>${escapeHtml(record.examType)}</strong>
              <p class="muted">${formatDate(record.examDate)}${record.subgroup ? ` • ${record.subgroup}` : ''}</p>
            </div>
            <div class="pill-row">
              <span class="badge">${labelForPanel(record.panel)}</span>
              <button type="button" class="btn-soft btn-inline" data-edit-record="${record.id}">Editar</button>
              <button type="button" class="btn-danger btn-inline" data-delete-record="${record.id}">Excluir</button>
            </div>
          </div>
          <div class="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Analito</th>
                  <th>Resultado</th>
                  <th>Faixa de referência</th>
                  <th>Status</th>
                  <th>Observação</th>
                </tr>
              </thead>
              <tbody>
                ${record.analytes.map((analyte) => {
                  const status = analyzeMeasurement(analyte.value, analyte.refMin, analyte.refMax);
                  return `
                    <tr>
                      <td><strong>${escapeHtml(analyte.name)}</strong><br/><span class="muted">${escapeHtml(analyte.unit)}</span></td>
                      <td class="${status.out ? 'result-critical' : ''}">${formatValue(analyte.value)} ${escapeHtml(analyte.unit)}</td>
                      <td>${formatRange(analyte.refMin, analyte.refMax)}</td>
                      <td>${renderStatusBadge(status)}</td>
                      <td>${escapeHtml(analyte.note || status.text)}</td>
                    </tr>
                  `;
                }).join('')}
              </tbody>
            </table>
          </div>
          ${record.observations ? `<p style="margin:.7rem 0 0;"><strong>Observações:</strong> ${escapeHtml(record.observations)}</p>` : ''}
        </article>
      `;
    }

    function renderTutorCard(tutor, options = {}) {
      const { showPetsPreview = false, actionLabel = '', actionId = '' } = options;
      return `
        <article class="outline-box tutor-card">
          <div class="helper-row">
            <div>
              <h4>${escapeHtml(tutor.name)}</h4>
              <p class="muted">${escapeHtml(tutor.documentId)} • ${escapeHtml(tutor.phone)} • ${escapeHtml(tutor.email)}</p>
            </div>
            <div class="pill-row">
              <span class="badge">${tutor.pets.length} pet(s)</span>
              ${actionLabel && actionId ? `<button type="button" class="btn-soft btn-inline" id="${actionId}">${actionLabel}</button>` : ''}
            </div>
          </div>
          <div class="data-list">
            <div><span>Endereço</span>${escapeHtml(tutor.address)}</div>
            <div><span>Observações</span>${escapeHtml(tutor.notes || 'Sem observações.')}</div>
          </div>
          ${showPetsPreview ? `
            <div class="pet-grid" style="margin-top:.9rem;">
              ${tutor.pets.map((pet) => renderPetCard(tutor, pet, { compact: true })).join('')}
            </div>
          ` : ''}
        </article>
      `;
    }

    function renderPetCard(tutor, pet, options = {}) {
      const { selectable = false, compact = false, selected = false } = options;
      const selectButton = selectable
        ? `<button type="button" class="btn-primary btn-inline" data-select-pet data-tutor-id="${tutor.id}" data-pet-id="${pet.id}">Selecionar pet</button>`
        : '';
      return `
        <article class="pet-card ${selected ? 'selected' : ''}">
          <div class="helper-row">
            <div>
              <h4>${escapeHtml(pet.name)}</h4>
              <p class="muted">${escapeHtml(pet.species)} • ${escapeHtml(pet.breed)} • ${escapeHtml(pet.sex)}</p>
            </div>
            <div class="pill-row">
              <span class="badge">${pet.records.length} exame(s)</span>
              <span class="badge">${escapeHtml(pet.ageLabel)}</span>
            </div>
          </div>
          <div class="data-list">
            <div><span>Peso</span>${formatValue(pet.weight)} kg</div>
            <div><span>Nascimento</span>${escapeHtml(pet.birthDate)}</div>
            <div><span>Cor/Pelagem</span>${escapeHtml(pet.coat)}</div>
            <div><span>Microchip/ID</span>${escapeHtml(pet.microchip)}</div>
          </div>
          ${compact ? '' : `<p style="margin-top:.8rem;"><strong>Observações:</strong> ${escapeHtml(pet.notes || 'Sem observações.')}</p>`}
          <div class="actions" style="margin-top:.8rem;">${selectButton}</div>
        </article>
      `;
    }

    function analyzeMeasurement(value, min, max) {
      const numericValue = Number(value);
      const numericMin = Number(min);
      const numericMax = Number(max);
      if (Number.isFinite(numericMin) && numericValue < numericMin) {
        return { out: true, tone: 'low', label: 'Baixo', icon: '↓', text: 'baixo / fora da referência' };
      }
      if (Number.isFinite(numericMax) && numericValue > numericMax) {
        return { out: true, tone: 'high', label: 'Alto', icon: '↑', text: 'alto / fora da referência' };
      }
      if ((Number.isFinite(numericMin) || Number.isFinite(numericMax)) && (numericValue < numericMin || numericValue > numericMax)) {
        return { out: true, tone: 'out', label: 'Fora da referência', icon: '!', text: 'fora da referência' };
      }
      return { out: false, tone: 'ok', label: 'Normal', icon: '✓', text: 'dentro da referência' };
    }

    function renderStatusBadge(status) {
      return `<span class="status-badge ${status.tone}" aria-label="${status.label} - ${status.text}">${status.icon} ${status.label}</span>`;
    }

    function labelForPanel(key) {
      return PANEL_ORDER.find((panel) => panel.key === key)?.label || key;
    }

    function renderPanelOptions(selected = '') {
      return PANEL_ORDER.map((panel) => `<option value="${panel.key}" ${panel.key === selected ? 'selected' : ''}>${panel.label}</option>`).join('');
    }

    function renderSimpleOptions(options, selected = '') {
      return ['<option value="">Selecione</option>']
        .concat(options.map((option) => `<option value="${escapeAttr(option)}" ${option === selected ? 'selected' : ''}>${escapeHtml(option)}</option>`))
        .join('');
    }

    function formatRange(min, max) {
      return `${formatValue(min)} — ${formatValue(max)}`;
    }

    function formatValue(value) {
      const numeric = Number(value);
      if (!Number.isFinite(numeric)) return escapeHtml(String(value ?? ''));
      if (Math.abs(numeric) >= 100 || Number.isInteger(numeric)) return numeric.toString();
      return numeric.toFixed(numeric < 10 ? 2 : 1).replace(/\.0$/, '');
    }

    function field(label, name, type, required = false, placeholder = '', attrs = '') {
      return `<div><label for="${name}">${label}${required ? ' *' : ''}</label><input id="${name}" name="${name}" type="${type}" ${required ? 'required' : ''} placeholder="${placeholder}" ${attrs} /></div>`;
    }

    function analyteRowTemplate(analyte = {}) {
      const selectedUnit = analyte.unit || '';
      const useOtherUnit = selectedUnit && !UNIT_OPTIONS.includes(selectedUnit);
      return `
        <div class="analyte-row">
          <div class="helper-row">
            <strong>Novo analito</strong>
            <button type="button" class="btn-danger btn-inline" data-remove-analyte>Remover</button>
          </div>
          <div class="form-grid" style="margin-top:.75rem;">
            ${field('Analito', 'analyteName', 'text', true, '', `value="${escapeAttr(analyte.name || '')}"`)}
            ${field('Resultado', 'analyteValue', 'number', true, '', `step="any" value="${escapeAttr(analyte.value ?? '')}"`)}
            <div>
              <label>Unidade *</label>
              <select name="analyteUnit" required data-unit-select>
                ${UNIT_OPTIONS.map((unit) => `<option value="${escapeAttr(unit)}" ${unit === selectedUnit ? 'selected' : ''}>${escapeHtml(unit)}</option>`).join('')}
                <option value="${UNIT_OTHER_VALUE}" ${useOtherUnit ? 'selected' : ''}>Outros</option>
              </select>
              <input name="analyteUnitOther" type="text" placeholder="Digite a unidade manualmente" data-unit-manual ${useOtherUnit ? '' : 'hidden disabled'} value="${escapeAttr(useOtherUnit ? selectedUnit : '')}" />
            </div>
            ${field('Ref. mínima', 'refMin', 'number', true, '', `step="any" value="${escapeAttr(analyte.refMin ?? '')}"`)}
            ${field('Ref. máxima', 'refMax', 'number', true, '', `step="any" value="${escapeAttr(analyte.refMax ?? '')}"`)}
            ${field('Observação', 'analyteNote', 'text', false, 'Ex.: alto, baixo, tendência de melhora', `value="${escapeAttr(analyte.note || '')}"`)}
          </div>
        </div>
      `;
    }

    function wireRecordForm(form, options) {
      const { pet, mode, endpoint, panelId, subgroupId, analyteRowsId, addAnalyteBtnId, cancelBtnId } = options;
      const panelSelect = document.getElementById(panelId);
      const subgroupSelect = document.getElementById(subgroupId);
      const analyteRows = document.getElementById(analyteRowsId);
      const selectedSubgroup = subgroupSelect?.dataset.selectedValue || '';

      const syncSubgroupOptions = () => {
        const selectedPanel = PANEL_ORDER.find((panel) => panel.key === panelSelect.value);
        const subgroups = selectedPanel?.subgroups || [];
        if (subgroups.length) {
          subgroupSelect.disabled = false;
          subgroupSelect.innerHTML = `<option value="">Selecione</option>${subgroups.map((name) => `<option value="${name}" ${name === selectedSubgroup ? 'selected' : ''}>${name}</option>`).join('')}`;
          if (!subgroups.includes(subgroupSelect.value)) {
            subgroupSelect.value = selectedSubgroup && subgroups.includes(selectedSubgroup) ? selectedSubgroup : '';
          }
        } else {
          subgroupSelect.disabled = true;
          subgroupSelect.innerHTML = '<option value="">Sem subgrupo</option>';
          subgroupSelect.value = '';
        }
        delete subgroupSelect.dataset.selectedValue;
      };
      panelSelect.addEventListener('change', syncSubgroupOptions);
      syncSubgroupOptions();

      document.getElementById(addAnalyteBtnId).onclick = () => {
        analyteRows.insertAdjacentHTML('beforeend', analyteRowTemplate());
        wireAnalyteRemoveButtons();
        wireUnitSelectors(analyteRows.lastElementChild);
      };
      wireAnalyteRemoveButtons();
      wireUnitSelectors(analyteRows);

      const cancelButton = document.getElementById(cancelBtnId);
      if (cancelButton) {
        cancelButton.onclick = () => {
          state.consultaMode = 'overview';
          state.editingRecordId = null;
          resetWorkspaceMessage();
          renderConsulta();
        };
      }

      form.onsubmit = async (event) => {
        event.preventDefault();
        if (!form.checkValidity()) {
          form.reportValidity();
          return;
        }

        const data = Object.fromEntries(new FormData(form).entries());
        const analytes = Array.from(analyteRows.querySelectorAll('.analyte-row')).map((row) => ({
          name: row.querySelector('[name="analyteName"]').value,
          value: Number(row.querySelector('[name="analyteValue"]').value),
          unit: getAnalyteUnitValue(row),
          refMin: Number(row.querySelector('[name="refMin"]').value),
          refMax: Number(row.querySelector('[name="refMax"]').value),
          note: row.querySelector('[name="analyteNote"]').value || '',
        }));

        const payloadBody = {
          examDate: data.examDate,
          panel: data.panel,
          subgroup: data.subgroup || '',
          examType: data.examType,
          observations: data.observations || '',
          analytes,
        };

        state.apiBusy = true;
        state.apiError = '';
        state.apiMessage = mode === 'edit' ? `Atualizando registro de ${pet.name}...` : `Salvando novo registro de ${pet.name}...`;
        renderConsulta();

        try {
          const payload = await apiJson(endpoint, {
            method: mode === 'edit' ? 'PUT' : 'POST',
            body: JSON.stringify(payloadBody),
          });
          syncTutorInState(payload.tutor);
          state.selectedTutorId = payload.tutor.id;
          state.selectedPetId = payload.pet.id;
          state.editingRecordId = null;
          state.addRecordStatus = mode === 'edit'
            ? `Registro ${payloadBody.examType} atualizado com sucesso em ${data.examDate}.`
            : `Novo registro adicionado ao pet ${payload.pet.name} em ${data.examDate} e persistido no banco de dados.`;
          state.consultaMode = 'history';
        } catch (error) {
          state.apiError = error.message || (mode === 'edit' ? 'Não foi possível atualizar o registro.' : 'Não foi possível salvar o registro manual.');
        } finally {
          state.apiBusy = false;
          state.apiMessage = '';
          await runSearch(state.searchTerm);
          renderConsulta();
        }
      };
    }

    function drawTrendCharts(pet) {
      const chartGrid = document.getElementById('trendChartGrid');
      if (!chartGrid) return;
      const analyteSeries = new Map();
      pet.records.forEach((record) => {
        record.analytes.forEach((analyte) => {
          const key = `${record.panel}::${analyte.name}::${analyte.unit}`;
          if (!analyteSeries.has(key)) analyteSeries.set(key, []);
          analyteSeries.get(key).push({
            date: record.examDate,
            value: Number(analyte.value),
            refMin: Number(analyte.refMin),
            refMax: Number(analyte.refMax),
          });
        });
      });

      const entries = Array.from(analyteSeries.entries())
        .map(([key, points]) => [key, points.sort((a, b) => String(a.date).localeCompare(String(b.date)))])
        .filter(([, points]) => points.length >= 2);

      if (!entries.length) {
        chartGrid.innerHTML = '<div class="empty-state">Ainda não há múltiplas medições do mesmo analito para gerar gráfico evolutivo.</div>';
        return;
      }

      chartGrid.innerHTML = entries.map(([key], index) => {
        const [panelKey, analyte, unit] = key.split('::');
        return `
          <article class="outline-box">
            <div class="helper-row">
              <div>
                <strong>${escapeHtml(analyte)}</strong>
                <p class="muted">${labelForPanel(panelKey)} • ${escapeHtml(unit)}</p>
              </div>
              <span class="badge">${pet.name}</span>
            </div>
            <canvas id="trend-${index}" width="720" height="260" aria-label="Gráfico evolutivo de ${escapeHtml(analyte)}"></canvas>
            <div class="legend">
              <span class="trend">Tendência</span>
              <span class="reference">Faixa de referência</span>
              <span class="alert">Ponto fora da faixa</span>
            </div>
          </article>
        `;
      }).join('');

      entries.forEach(([, points], index) => drawTrendChart(document.getElementById(`trend-${index}`), points));
    }

    function drawTrendChart(canvas, points) {
      if (!canvas || points.length < 2) return;
      const ctx = canvas.getContext('2d');
      const padding = 38;
      const width = canvas.width - padding * 2;
      const height = canvas.height - padding * 2;
      const values = points.map((point) => point.value);
      const mins = points.map((point) => point.refMin).filter(Number.isFinite);
      const maxs = points.map((point) => point.refMax).filter(Number.isFinite);
      const minY = Math.min(...values, ...(mins.length ? mins : values)) - 0.1;
      const maxY = Math.max(...values, ...(maxs.length ? maxs : values)) + 0.1;
      const rangeY = (maxY - minY) || 1;
      const x = (index) => padding + (index * width / Math.max(points.length - 1, 1));
      const y = (value) => padding + height - ((value - minY) / rangeY) * height;

      ctx.clearRect(0, 0, canvas.width, canvas.height);
      ctx.fillStyle = '#ffffff';
      ctx.fillRect(0, 0, canvas.width, canvas.height);

      if (mins.length && maxs.length) {
        const refMin = mins[0];
        const refMax = maxs[0];
        ctx.fillStyle = 'rgba(2, 122, 72, 0.12)';
        ctx.fillRect(padding, y(refMax), width, y(refMin) - y(refMax));
      }

      ctx.strokeStyle = '#d6e1ed';
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.moveTo(padding, padding);
      ctx.lineTo(padding, padding + height);
      ctx.lineTo(padding + width, padding + height);
      ctx.stroke();

      ctx.strokeStyle = '#165d8d';
      ctx.lineWidth = 2.5;
      ctx.beginPath();
      points.forEach((point, index) => {
        const px = x(index);
        const py = y(point.value);
        if (index === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
      });
      ctx.stroke();

      points.forEach((point, index) => {
        const status = analyzeMeasurement(point.value, point.refMin, point.refMax);
        const px = x(index);
        const py = y(point.value);
        ctx.fillStyle = status.out ? '#b42318' : '#165d8d';
        ctx.beginPath();
        ctx.arc(px, py, 4.5, 0, Math.PI * 2);
        ctx.fill();
        ctx.fillStyle = '#5f6f85';
        ctx.font = '11px Inter, sans-serif';
        ctx.fillText(formatDate(point.date).slice(0, 5), px - 18, padding + height + 16);
      });
    }

    function formatDate(iso) {
      if (!iso) return '';
      const parts = String(iso).split('-');
      if (parts.length === 3) return `${parts[2]}/${parts[1]}/${parts[0]}`;
      return iso;
    }

    function escapeHtml(value) {
      return String(value ?? '')
        .replaceAll('&', '&amp;')
        .replaceAll('<', '&lt;')
        .replaceAll('>', '&gt;')
        .replaceAll('"', '&quot;')
        .replaceAll("'", '&#39;');
    }

    function escapeAttr(value) {
      return escapeHtml(value).replaceAll('`', '&#96;');
    }

    navigate('home');
    loadTutors();
  </script>
</body>
</html>
    """
    return html.replace("__PANEL_ORDER__", json.dumps(PANEL_ORDER, ensure_ascii=False))
