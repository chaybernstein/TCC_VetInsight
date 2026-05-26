"""Fixtures estáveis para testes de parsing de PDFs laboratoriais (Vetex)."""

OCR_FALLBACK_REGIONS = [
    {
        "label": "native_block",
        "page": 1,
        "bbox": [10, 10, 210, 40],
        "confidence": 1.0,
        "text": "portoalegre@vetex.vet.br",
        "source": "native",
        "column": 0,
        "region_type": "block",
    },
    {
        "label": "native_block",
        "page": 1,
        "bbox": [10, 50, 210, 80],
        "confidence": 1.0,
        "text": "ALT/TGP 95 UI/L 7 a 92",
        "source": "native",
        "column": 0,
        "region_type": "block",
    },
    {
        "label": "ocr_region",
        "page": 2,
        "bbox": [0, 0, 300, 300],
        "confidence": 0.93,
        "text": "Creatinina 3,80 mg/dL 0,5 a 1,4",
        "source": "ocr",
        "column": 0,
        "region_type": "ocr_region",
    },
]

VETEX_HEMOGRAM_TEXT = """
 Francielle Fraga     CRMV-RS 17914
 Data de entrada:
 03/01/2026
 Nome do Paciente:
 Nina
 Nome do Responsável:  Joao Eder
 Clínica Veterinária:
 Esquina Dos Bichos -  Porto Alegre
 Espécie:  Felina
 O.S.:
 2031836
 HEMOGRAMA
 Valor de Referência
   Material...: SANGUE COM EDTA
   Metodologia: AUTOMAÇÃO + ANÁLISE MICROSCÓPICA
   Equipamento: XN 1000 PORTO ALEGRE
 Vlr Ref. Absoluto
 ERITROGRAMA
 8,89 milhões/µL
 5,0 a 10,0 milhões/µL
 Eritrócitos...................
 42 %
 24 a 45 %
 Hematócrito...................
 14,2 g/dL
 8,0 a 15,0 g/dL
 Hemoglobina...................
 47,24 fl
 39 a 55 fl
 V.C.M.........................
 19,10
 14 a 19 %
 Rdw...........................
 LEUCOGRAMA
 14,10 mil/µL
 5,50 a 19,50 mil/µL
 Leucócitos....................
 0,00 %              0,00 /µL
 0 /µL
 Mielócitos....................
 76,00 %         10716,00 /µL
 2500 a 12500 /µL
 Segmentados...................
 11,00 %          1551,00 /µL
 1500 a 7000 /µL
 Linfócitos....................
 6,00 %            846,00 /µL
 0 a 850 /µL
 Monócitos.....................
 Morfologia celular sem alterações.
 Observações série vermelha....
 * 94 mil/µL
 175 a 500 mil/µL
 PLAQUETAS.....................
 8,40 g/dL
 6,0 a 8,0 g/dL
 PROTEÍNA PLASMÁTICA TOTAL.....
 portoalegre@vetex.vet.br
"""

VETEX_BIOCHEM_TEXT = """
 Data de entrada:
 08/01/2026
 Nome do Paciente:
 Bidu
 Nome do Responsável:  Alba
 Espécie:  Canina
 Esquina Dos Bichos -  Porto Alegre
 ALT/TGP
 Valores de Referência
   Material...: SORO SANGUÍNEO
   Metodologia: BIOQUÍMICA SECA - CINÉTICO DE MÚLTIPLOS PONTOS
   Equipamento: Vitros 4600 - Porto Alegre
 95,00 UI/L
 7 a 92 UI/L
 Resultado.....................
 Lipemia +++
 Observação....................
 CREATININA
 Valores de Referência
   Material...: SORO SANGUÍNEO
   Equipamento: Vitros 4600 - Porto Alegre
 3,80 mg/dL
 0,5 a 1,4 mg/dL
 Resultado.....................
 portoalegre@vetex.vet.br
"""
