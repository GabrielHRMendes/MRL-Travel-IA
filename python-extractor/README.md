# MRL Travel Extractor

Serviço local FastAPI para OCR e parsing estruturado do MRL Travel IA.

## Instalação

```bash
cd python-extractor
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Para OCR com `pytesseract`, o Tesseract precisa estar instalado na máquina.
Se ele não estiver disponível, o serviço continua de pé, mas imagens podem retornar texto vazio para preenchimento manual.

## Rodar

```bash
uvicorn main:app --reload --port 8000
```

No Next.js, a rota `app/api/extract` usa:

```bash
EXTRACTOR_URL=http://localhost:8000
```

Se a variável não existir, o fallback local também é `http://localhost:8000`.

## Endpoints

- `GET /health`
- `POST /extract/budget`
- `POST /extract/checkin`

## Teste do parser

```bash
python -m unittest discover tests
```
