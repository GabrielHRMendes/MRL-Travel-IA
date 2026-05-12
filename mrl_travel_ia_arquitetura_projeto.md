# MRL TRAVEL IA — PROJEÇÃO, ARQUITETURA E CONTEXTO TÉCNICO DO PROJETO

Documento criado para orientar Codex, Antigravity, Cursor ou qualquer outra IA/desenvolvedor que precise entender o projeto, continuar a implementação, corrigir bugs, criar novos módulos ou preparar o deploy.

Última versão conceitual: MRL Travel IA com Next.js + TypeScript no frontend, Python/FastAPI no backend de extração, OCR com Tesseract, parsers Python por regras, formulários editáveis, templates fixos e geração de proposta visual.

---

## 1. VISÃO GERAL DO PRODUTO

O MRL Travel IA é uma plataforma interna da agência MRL Travel para transformar prints, PDFs, textos e dados manuais em conteúdos comerciais padronizados para atendimento de viagens.

O sistema não deve funcionar como um chatbot livre. Ele deve ser uma ferramenta operacional com módulos especializados.

Cada módulo deve seguir o conceito:

1. Receber arquivo(s), texto ou dados manuais.
2. Extrair texto via OCR/PDF parser quando necessário.
3. Processar o texto com parser Python por regras/regex.
4. Retornar JSON estruturado.
5. Preencher formulário editável no frontend.
6. Permitir revisão/correção manual.
7. Gerar saída final por template fixo.
8. Permitir copiar mensagem ou baixar proposta visual.

O objetivo principal é aumentar velocidade, padronização e qualidade comercial da equipe da MRL Travel.

---

## 2. PRINCÍPIO CENTRAL DO PROJETO

O sistema deve priorizar previsibilidade.

Não depender de LLM para gerar respostas finais.
Não inventar dados.
Não gerar mensagens com campos críticos ausentes.
Não confiar cegamente no OCR.
Sempre mostrar formulário editável antes da saída final.

A IA, se um dia for adicionada, deve ser apenas fallback opcional, nunca dependência principal.

Arquitetura principal:

Frontend Next.js
↓
Upload/texto/manual
↓
Route Handler /api/extract
↓
Python/FastAPI extractor
↓
OCR/PDF extraction
↓
Parser específico por módulo/fonte
↓
JSON estruturado
↓
Formulário editável
↓
Template textual / Proposta visual
↓
Copiar / Baixar PNG / Futuro PDF

---

## 3. STACK TÉCNICA ATUAL

### Frontend

- Next.js
- React
- TypeScript
- Tailwind CSS
- App Router
- Route Handler em app/api/extract/route.ts
- Componentes reutilizáveis
- Formulários controlados
- Estado local para arquivo(s), texto extraído, dados extraídos e saída final

### Backend de extração

- Python
- FastAPI
- Uvicorn
- Tesseract OCR
- pytesseract
- OpenCV
- Pillow
- PyMuPDF para PDF digital, se disponível
- Parsers Python por regex e heurísticas

### Exportação visual

- React component para proposta visual
- html-to-image para exportar PNG
- jsPDF opcional no futuro para PDF

### Deploy planejado

- Next.js na Vercel
- Python/FastAPI em serviço separado: Render, Railway, Fly.io, VPS, DigitalOcean, Hetzner ou outro host com suporte a Python/Tesseract/OpenCV

Motivo: OCR com Tesseract/OpenCV é pesado e não deve ser colocado como função serverless principal na Vercel.

---

## 4. ESTRUTURA DE PASTAS RECOMENDADA

Raiz do projeto:

mrl-travel-ia/
├── app/
│   ├── api/
│   │   └── extract/
│   │       └── route.ts
│   ├── globals.css
│   ├── layout.tsx
│   └── page.tsx
│
├── components/
│   ├── AgentTabs.tsx
│   ├── AgentForm.tsx
│   ├── FileUpload.tsx
│   ├── ResultBox.tsx
│   ├── CopyButton.tsx
│   ├── BudgetFieldsForm.tsx
│   ├── CheckinFieldsForm.tsx
│   ├── HotelDoFieldsForm.tsx
│   └── proposal/
│       ├── VisualProposal.tsx
│       ├── ProposalHeader.tsx
│       ├── FlightSection.tsx
│       ├── FlightCard.tsx
│       ├── IncludedItems.tsx
│       ├── HotelSummary.tsx
│       ├── PriceSection.tsx
│       └── ExportButtons.tsx
│
├── lib/
│   ├── defaults.ts
│   ├── validators.ts
│   ├── templates/
│   │   ├── budgetTemplate.ts
│   │   ├── checkinTemplate.ts
│   │   └── hotelDoTemplate.ts
│   └── proposal/
│       ├── proposalMapper.ts
│       └── exportProposal.ts
│
├── types/
│   ├── agent.ts
│   ├── budget.ts
│   ├── checkin.ts
│   ├── hotelDo.ts
│   └── proposal.ts
│
├── python-extractor/
│   ├── main.py
│   ├── requirements.txt
│   ├── parsers/
│   │   ├── budget_parser.py
│   │   ├── checkin_parser.py
│   │   ├── hotel_do_parser.py
│   │   ├── source_detection.py
│   │   ├── airline_parsers.py
│   │   └── multisource_budget_parser.py
│   ├── services/
│   │   ├── ocr_service.py
│   │   └── pdf_service.py
│   ├── schemas/
│   │   ├── budget.py
│   │   ├── checkin.py
│   │   └── hotel_do.py
│   ├── utils/
│   │   ├── text.py
│   │   ├── money.py
│   │   ├── airports.py
│   │   └── dates.py
│   └── tests/
│       ├── test_budget_parser.py
│       ├── test_checkin_parser.py
│       ├── test_airline_parsers.py
│       └── test_multisource_budget.py
│
├── .env.local
├── .env.local.example
├── .gitignore
├── package.json
├── README.md
└── tsconfig.json

---

## 5. VARIÁVEIS DE AMBIENTE

### Desenvolvimento local

Arquivo: .env.local

EXTRACTOR_URL=http://127.0.0.1:8010

### Produção na Vercel

No painel da Vercel, adicionar:

EXTRACTOR_URL=https://url-do-backend-python.com

A variável EXTRACTOR_URL deve ser usada somente no servidor Next.js, dentro de app/api/extract/route.ts.
Não usar NEXT_PUBLIC_EXTRACTOR_URL para chamada interna ao backend, pois não precisa expor a URL ao navegador.

---

## 6. COMO RODAR LOCALMENTE

### Terminal 1 — Python extractor

cd "C:\Users\GESTAO\Documents\Agência\agência\mrl-travel-ia\python-extractor"
.venv\Scripts\activate
uvicorn main:app --reload --host 127.0.0.1 --port 8010

Testar:

http://127.0.0.1:8010/health

Resposta esperada:

{"status":"ok"}

### Terminal 2 — Next.js

cd "C:\Users\GESTAO\Documents\Agência\agência\mrl-travel-ia"
npm run dev

Abrir:

http://localhost:3000

---

## 7. SERVIÇO PYTHON / FASTAPI

### Endpoints principais

GET /health
Retorna status do serviço.

GET /debug/tesseract
Retorna caminho do Tesseract, idiomas disponíveis e versão.

POST /extract/budget
Extrai dados da aba Orçamentos.
Deve aceitar upload único e múltiplos arquivos.

POST /extract/checkin
Extrai dados da aba Check-in.

POST /extract/hotel-do
Extrai dados do módulo HOTEL DO, se implementado separado.

POST /debug/ocr
Endpoint de debug para testar OCR direto.

---

## 8. PADRÃO DE RESPOSTA DO PYTHON

Todos os endpoints de extração devem retornar JSON consistente.

Formato:

{
  "success": true,
  "warning": null,
  "raw_text": "texto combinado extraído",
  "raw_texts": [
    {
      "filename": "arquivo1.png",
      "content_type": "image/png",
      "source_type": "azul_viagens_package",
      "raw_text": "texto extraído do arquivo 1"
    }
  ],
  "data": {}
}

Em caso de OCR vazio:

{
  "success": true,
  "warning": "Nenhum texto foi identificado automaticamente. Revise e preencha os campos manualmente.",
  "raw_text": "",
  "raw_texts": [],
  "data": {}
}

Em erro real:

{
  "success": false,
  "error": "Mensagem amigável do erro"
}

---

## 9. ROTA NEXT.JS /api/extract

Arquivo principal:

app/api/extract/route.ts

Função:

1. Receber FormData do frontend.
2. Ler agent_id/module_id.
3. Ler mode.
4. Ler message.
5. Ler file único e files múltiplos.
6. Encaminhar para o endpoint Python correto.
7. Normalizar resposta do Python para o frontend.

O retorno do Next deve incluir rawText e raw_text para compatibilidade:

{
  success: result.success,
  warning: result.warning || null,
  rawText: result.rawText || result.raw_text || "",
  raw_text: result.raw_text || result.rawText || "",
  rawTexts: result.rawTexts || result.raw_texts || [],
  raw_texts: result.raw_texts || result.rawTexts || [],
  data: result.data || {}
}

Deve usar timeout, idealmente 60 segundos para múltiplos arquivos.

---

## 10. UPLOAD MÚLTIPLO

O sistema deve permitir upload de vários arquivos na aba Orçamentos e nos módulos que precisarem.

Frontend:

- input type="file" multiple
- Estado: File[]
- Mostrar lista de arquivos selecionados
- Permitir remover arquivo individual
- Enviar todos como files no FormData

FormData:

formData.append("agent_id", selectedAgentId)
formData.append("mode", selectedMode)
formData.append("message", complementaryText)
files.forEach(file => formData.append("files", file))

Backend Next:

- Ler formData.getAll("files")
- Manter compatibilidade com formData.get("file")

Backend Python:

- Receber files: Optional[List[UploadFile]]
- Receber file: Optional[UploadFile]
- Processar todos
- Retornar raw_texts individuais e raw_text combinado

---

## 11. DETECÇÃO DE FONTE/LAYOUT

Criar função Python:

detect_source_type(text: str) -> str

Possíveis retornos:

- azul_viagens_package
- smiles_gol_flight
- azul_airline_flight
- latam_flight
- unknown

### Azul Viagens Package

Detectar quando texto contém:

- Pacote Voo + Hotel
- Pacote ANIVERSÁRIO AZUL
- Tipo de acomodação
- Preço total da reserva
- Preço de reserva com códigos promocionais aplicada

### Smiles/GOL

Detectar quando texto contém:

- Passagem de ida
- Passagem de volta
- GOL Linhas Aéreas
- Smiles
- milhas

### Azul companhia

Detectar quando texto contém:

- Azul Fidelidade
- pontos + R$
- Alterar tarifa
- Trocar esse voo
- Saldo Azul Fidelidade

### LATAM

Detectar quando texto contém:

- LATAM Airlines Brasil
- Operado pela LATAM
- Consulte as condições

---

## 12. PARSER MULTISOURCE

Criar função:

parse_budget_multisource(raw_texts, message="", mode="ORÇAMENTO")

Essa função deve consolidar dados de vários arquivos.

Fluxo:

1. Criar BudgetData vazio.
2. Para cada raw_text:
   - detectar source_type
   - chamar parser específico
   - gerar partial_data
   - mesclar com merge_budget_data
3. Adicionar dados manuais de message quando explícitos.
4. Retornar JSON final consolidado.

Nunca sobrescrever um campo preenchido por string vazia.
Nunca sobrescrever voo completo por voo vazio.
transferIncluded deve ser true se qualquer arquivo indicar translado.

---

## 13. MÓDULO ORÇAMENTOS

### Objetivo

Extrair dados de orçamentos de viagem e gerar mensagem comercial de WhatsApp e proposta visual.

### Entradas

- Imagem
- PDF
- Vários arquivos
- Texto complementar
- Dados manuais no formulário

### Fontes suportadas

1. Azul Viagens Package
2. Smiles/GOL
3. Azul companhia
4. LATAM
5. Futuro: outras operadoras/OTAs

### Campos principais

- destination
- period
- passengers
- carryOnBags
- personalItems
- outboundFlight
- returnFlight
- hotel
- mealPlan
- room
- transferIncluded
- totalPrice
- postDate

### BudgetData TypeScript esperado

export type FlightInfo = {
  date: string;
  origin: string;
  originTime: string;
  destination: string;
  destinationTime: string;
  stops: string;
};

export type BudgetData = {
  mode: "ORÇAMENTO" | "GRUPO";
  destination: string;
  period: string;
  passengers: string;
  carryOnBags: string;
  personalItems: string;
  outboundFlight: FlightInfo;
  returnFlight: FlightInfo;
  hotel: string;
  mealPlan: string;
  room: string;
  transferIncluded: boolean;
  totalPrice: string;
  postDate?: string;
};

---

## 14. PARSER AZUL VIAGENS PACKAGE

### Padrões de entrada

Pacote Voo + Hotel 24/08/2026 - 28/08/2026
Pacote ANIVERSÁRIO AZUL | NACIONAL 25% OFF - MACEIÓ (5 dias e 4 noites) 18/05/2026 - 22/05/2026

Adulto 1: Nome CPF...
Adulto 2: Nome CPF...
Titular: Nome CPF...

Hotel - data - data
Tipo de acomodação: Café da manhã
Quarto: LUXO Café da Manhã

Ida
CNF 24/08/2026 6:05 - BPS 24/08/2026 7:30 - Sem escalas

Volta
BPS 28/08/2026 8:05 - CNF 28/08/2026 9:25 - Sem escalas

Preço total da reserva
R$ 2.672,37

PREÇO DE RESERVA COM CÓDIGOS PROMOCIONAIS APLICADA
R$ 2.672,37

### Regras estruturais

Período:
- Priorizar título do pacote.
- Aceitar qualquer título que comece com Pacote e tenha duas datas.
- Não usar datas de aniversário.

Passageiros:
- Contar Adulto N.
- Contar Titular se representar passageiro adicional.

Hotel:
- Linha que termina com data - data.
- Remover ícones, datas, endereço e descrição.

Alimentação:
- Linha Tipo de acomodação.

Quarto:
- Linha Quarto.

Voos:
- Primeiro tentar por seções Ida/Volta.
- Se rótulos estiverem corrompidos, detectar todas as linhas de voo.
- Primeira linha = ida.
- Segunda linha = volta.

Rótulos OCR corrompidos:
- >lda deve virar Ida
- >Ida deve virar Ida
- @Ida deve virar Ida
- <Volta deve virar Volta
- ←Volta deve virar Volta

Valores:
Prioridade:
1. PREÇO DE RESERVA COM CÓDIGOS PROMOCIONAIS APLICADA
2. Preço total da reserva
3. Valor Total da Reserva
4. PREÇO TOTAL DA RESERVA
5. Valor no topo direito apenas se não houver melhor

Ignorar:
- descontos negativos
- comissão
- preço final
- taxa
- encargos
- valor isolado de translado
- valor corrompido, como R$-41494,58

---

## 15. PARSER SMILES/GOL

Exemplo:

Passagem de ida
Terça, 1 de Setembro
GOL Linhas Aéreas
Direto 01h20min
CNF 15h00 BPS 16h20
Belo Horizonte
Porto Seguro
27.500 milhas

Passagem de volta
Terça, 8 de Setembro
GOL Linhas Aéreas
1 parada 07h25min
BPS 16h00 CNF 23h25
Porto Seguro
Belo Horizonte
68.800 milhas

Regras:

- CNF 15h00 BPS 16h20 -> CNF 15:00 -> BPS 16:20
- Direto -> DIRETO
- 1 parada -> 1 escala
- 2 paradas -> 2 escalas
- Data sem ano deve ficar dd/mm ou vazia para revisão.

Regex principal:

\b([A-Z]{3})\s+(\d{1,2})h(\d{2})\s+([A-Z]{3})\s+(\d{1,2})h(\d{2})

---

## 16. PARSER AZUL COMPANHIA

Exemplo:

Belo Horizonte - Confins (CNF) → Porto Alegre (POA) - DOM 11/10
22:00 CNF → 00:20 POA
Voo 2923 Direto

Porto Alegre (POA) → Belo Horizonte - Confins (CNF) - QUI 15/10
05:45 POA → 11:15 CNF
1 conexão

Regras:

- Detectar rotas com seta.
- Primeira rota = ida se não houver melhor contexto.
- Segunda rota = volta.
- Direto -> DIRETO.
- 1 conexão -> 1 escala.
- 2 conexões -> 2 escalas.

Regex:

(\d{1,2}:\d{2})\s+([A-Z]{3})\s*[→>-]\s*(\d{1,2}:\d{2})\s+([A-Z]{3})

---

## 17. PARSER LATAM

Exemplo:

Belo Horizonte a Porto Alegre dom., 12 de jul.
7:55 CNF → 10:10 POA
Direto
Operado pela LATAM Airlines Brasil

Porto Alegre a Belo Horizonte sex., 17 de jul.
17:35 POA → 19:45 CNF
Direto

Regras:

- Primeira ocorrência de rota = ida.
- Segunda ocorrência = volta.
- Direto -> DIRETO.
- Datas como 12 de jul. viram 12/07, sem inventar ano.

Regex:

(\d{1,2}:\d{2})\s+([A-Z]{3})\s*[→>-]\s*(\d{1,2}:\d{2})\s+([A-Z]{3})

---

## 18. MAPA IATA

Mapa mínimo para inferência de destino:

CNF: Belo Horizonte
BPS: Porto Seguro
POA: Porto Alegre
MCZ: Maceió
NAT: Natal
REC: Recife ou João Pessoa conforme contexto
JJD: Jericoacoara
AJU: Aracaju
SSA: Salvador
FOR: Fortaleza
GRU: São Paulo
CGH: São Paulo
VCP: Campinas
GIG: Rio de Janeiro
SDU: Rio de Janeiro

Regra:
- Cidade explícita no título, endereço ou hotel vence o mapa IATA.
- Se não houver cidade textual, usar destino da ida.

---

## 19. MÓDULO CHECK-IN

### Objetivo

Ler cartão de embarque e gerar mensagem de pré-embarque para cliente.

### Entradas

- Imagem do cartão de embarque
- PDF do cartão
- Texto complementar, se necessário

### Campos

- passengerName
- airline
- flightNumber
- origin
- destination
- originAirport
- destinationAirport
- flightTime
- boardingStartTime
- boardingEndTime
- baggageDropEndTime
- seat
- flightType: nacional/internacional
- routeType: DIRETO/COM CONEXÃO

### Template final

Olá, [passengerName] 👋

Sua viagem está chegando! 🎉 Estou encaminhando os detalhes do seu voo:

📍Recomendamos chegar às *1h30 antes do embarque* ao aeroporto para evitar imprevistos.

✈️ Voo [routeType]: *[origin] – [originAirport]* ➝ *[destination] – [destinationAirport]*

- Companhia Aérea: [airline]
- Voo: [flightNumber]
- Horário do voo: *[flightTime]*
- Horário do término do despacho de bagagem às *[baggageDropEndTime ou Conforme bilhete]*
- Horário de início de embarque às *[boardingStartTime ou Conforme bilhete]* e término às *[boardingEndTime ou Conforme bilhete]*
- Assento reservado: *[seat ou Conforme bilhete]*

🧳 Bagagem:

- Item pessoal: 1 bolsa ou mochila
- Bagagem de mão: [1 Bagagem de 10kg se nacional; Verifique condições se internacional]
- Bagagem despachada: *Conforme bilhete*

📑 Documentos necessários:

- RG, CNH ou Passaporte válidos.

📞 Contatos de emergências:

- Agência: 37 99967-8786 ou 37 99812-8584

📸 Não se esqueça de nos marcar nas redes sociais! Boa viagem e conte com a MRL Travel! ✈️

---

## 20. MÓDULO HOTEL DO

Nome visual:

HOTEL DO

module_id:

hotel_do

Objetivo:

Criar uma aba específica para orçamentos/propostas de hotel ou pacote com foco em hospedagem, reaproveitando a lógica de orçamento, OCR, parser, formulário editável e template fixo.

Deve aceitar:

- imagem
- PDF
- texto manual
- múltiplos arquivos, se necessário

Campos:

- destino
- período
- passageiros
- voos, se houver
- hotel
- alimentação
- quarto
- translado
- valor total
- parcelas

O módulo pode reaproveitar parte do budget_parser, mas deve ter arquivo próprio hotel_do_parser.py se a lógica divergir.

---

## 21. PROPOSTA VISUAL

Objetivo:

Além da mensagem textual de WhatsApp, o sistema deve gerar uma proposta visual comercial, parecida com um card, para envio ao cliente.

Fluxo:

1. Usuário extrai orçamento.
2. Usuário revisa os campos.
3. Usuário clica em Gerar proposta visual.
4. React monta um preview visual.
5. Usuário baixa PNG.
6. Futuramente baixa PDF.

Componentes:

components/proposal/VisualProposal.tsx
components/proposal/ProposalHeader.tsx
components/proposal/FlightSection.tsx
components/proposal/FlightCard.tsx
components/proposal/IncludedItems.tsx
components/proposal/HotelSummary.tsx
components/proposal/PriceSection.tsx
components/proposal/ExportButtons.tsx

Tipos:

types/proposal.ts

Mapper:

lib/proposal/proposalMapper.ts

Exportação:

lib/proposal/exportProposal.ts

### VisualProposalData

export type VisualProposalFlight = {
  type: "IDA" | "VOLTA";
  airline?: string;
  date: string;
  origin: string;
  originCity?: string;
  originTime: string;
  destination: string;
  destinationCity?: string;
  destinationTime: string;
  stops: string;
  cabin?: string;
};

export type VisualProposalHotel = {
  name: string;
  room: string;
  mealPlan: string;
  nights?: string;
};

export type VisualProposalPrice = {
  total: string;
  installments?: string;
  cashLabel?: string;
  cardLabel?: string;
};

export type VisualProposalData = {
  agencyName: string;
  title: string;
  destination: string;
  period: string;
  passengers: string;
  flights: VisualProposalFlight[];
  hotel?: VisualProposalHotel;
  includedItems: string[];
  price: VisualProposalPrice;
  notes?: string[];
};

### Design

- Topo azul escuro
- Título: PROPOSTA DE VIAGEM
- Blocos com voos inclusos
- Itens inclusos
- Investimento
- Cores da marca MRL Travel
- Visual limpo e premium

Cores sugeridas:

Azul principal: #0B3D91
Azul escuro: #052B63
Laranja: #F97316
Verde preço: #16A34A
Cinza claro: #F8FAFC
Branco: #FFFFFF

Exportação PNG:

Usar html-to-image no frontend.

---

## 22. TEMPLATE DE ORÇAMENTO WHATSAPP

*Destino:* [destination]

*Período:* [period]

👤 [passengers]

Os itens abaixo já estão inclusos

> ✈️ *Taxas de embarque*
> 🛄 *Bagagem de mão (10kg): [carryOnBags]*
> 🎒 *Mochila ou bolsa: [personalItems]*

🛫 *IDA:* [date] | [origin] [originTime] → [destination] [destinationTime] | [stops]
🛬 *VOLTA:* [date] | [origin] [originTime] → [destination] [destinationTime] | [stops]

🏨 *Hospedagem:* [hotel]

☕ *Alimentação:* [mealPlan]

🛌 *Quarto:* [room]

[se transferIncluded true: 🚌 Translado Ida e Volta incluso.]

💰💳 Condição promocional:

Por: ⁠*[totalPrice] em até 10x sem juros no cartão de crédito*

> •⁠ ⁠Parcelamento no boleto sujeito a análise de crédito

❗️Cotação sujeita a alteração
⚠️ Bilhete com tarifa não reembolsável e alterável mediante custo

---

## 23. VALIDAÇÃO GERAL

Nunca gerar mensagem final se campos obrigatórios estiverem ausentes.

Campos obrigatórios para orçamento:

- destination
- period
- passengers
- outboundFlight.origin
- outboundFlight.originTime
- outboundFlight.destination
- outboundFlight.destinationTime
- returnFlight.origin
- returnFlight.originTime
- returnFlight.destination
- returnFlight.destinationTime
- hotel, quando houver hospedagem
- mealPlan, quando houver hospedagem
- room, quando houver hospedagem
- totalPrice

Se faltar:

“Preencha os campos obrigatórios antes de gerar a mensagem.”

---

## 24. SEGURANÇA DE UPLOAD

O sistema aceita upload de arquivos, então deve seguir práticas mínimas de segurança:

- Permitir apenas extensões necessárias: jpg, jpeg, png, webp, pdf.
- Validar MIME type.
- Limitar tamanho por arquivo.
- Limitar quantidade de arquivos por extração.
- Nunca executar arquivo enviado.
- Não salvar permanentemente arquivos sem necessidade.
- Se salvar temporariamente para debug, limpar periodicamente.
- Não confiar no nome original do arquivo.
- Não expor arquivos enviados publicamente.
- Logs não devem conter CPF completo em produção.

---

## 25. TESTES OBRIGATÓRIOS

### Python

python -m unittest discover tests

Testes mínimos:

- test_budget_parser_azul_viagens_porto_seguro
- test_budget_parser_maceio_promocional
- test_budget_parser_gramado
- test_budget_parser_natal
- test_budget_parser_jericoacoara_translado
- test_smiles_gol_parser
- test_azul_airline_parser
- test_latam_parser
- test_multiple_files_reverse_order
- test_checkin_parser_azul
- test_checkin_parser_latam

### Frontend

npm run lint
npm run build

Testar manualmente:

1. Upload único Azul Viagens.
2. Upload múltiplo ida + volta.
3. Upload múltiplo ordem invertida.
4. Print com valor promocional.
5. Print com translado.
6. Check-in.
7. HOTEL DO.
8. Proposta visual PNG.

---

## 26. DEPLOY

### Recomendado

Frontend:

Vercel

Backend Python:

Render, Railway, Fly.io, VPS, DigitalOcean ou Hetzner.

### Por que separar?

O Next.js roda muito bem na Vercel.
O Python com OCR/Tesseract/OpenCV pode ser pesado para funções serverless.
O backend Python precisa de ambiente com dependências nativas e mais controle.

### Produção

Na Vercel:

EXTRACTOR_URL=https://sua-api-python.com

No Python:

Configurar CORS permitindo o domínio da Vercel.

Exemplo:

allow_origins=[
  "http://localhost:3000",
  "https://mrl-travel-ia.vercel.app",
  "https://seudominio.com"
]

### Checklist antes do deploy

- npm run build passa.
- npm run lint passa.
- python -m unittest discover tests passa.
- /health funciona.
- /debug/tesseract funciona no ambiente de produção.
- OCR funciona com imagem real em produção.
- EXTRACTOR_URL configurado na Vercel.
- CORS configurado no Python.
- Upload múltiplo testado em produção.
- Proposta visual exporta PNG.
- Acesso protegido por login ou senha simples.

---

## 27. AUTENTICAÇÃO E ACESSO

Antes de lançar para uso real, implementar proteção de acesso.

Opções:

1. Senha interna simples.
2. Login com e-mail/senha.
3. Clerk/Auth.js/Supabase Auth.
4. Lista de usuários autorizados.

Recomendação inicial:

Começar com autenticação simples para equipe interna e evoluir depois.

Dados sensíveis nos prints:

- CPF
- nomes de passageiros
- datas de nascimento
- dados de reserva

Não deixar site público sem autenticação.

---

## 28. ROADMAP RECOMENDADO

### Fase 1 — Estabilização local

- Orçamentos Azul Viagens 95% assertivo.
- Check-in funcionando.
- HOTEL DO funcionando.
- Upload múltiplo funcionando.
- Parser multisource funcionando.
- Proposta visual preview funcionando.

### Fase 2 — Proposta visual

- Card visual premium.
- Exportar PNG.
- Futuro PDF.
- Múltiplos templates.

### Fase 3 — Deploy beta

- GitHub.
- Vercel frontend.
- Backend Python em Render/Railway/VPS.
- Variáveis configuradas.
- Login simples.
- Teste com equipe.

### Fase 4 — Produção interna

- Logs estruturados.
- Monitoramento.
- Limite de upload.
- Tratamento de erros.
- Documentação interna.
- Treinamento da equipe.

### Fase 5 — Produto robusto

- Banco de dados para histórico.
- Gestão de clientes.
- Modelos de proposta.
- Templates por agência/campanha.
- Auditoria de cotações.
- CRM/WhatsApp integration.

---

## 29. PADRÕES DE RESPOSTA PARA IAs/CODEX

Ao pedir alterações para Codex, sempre informar:

1. Não recriar o projeto do zero.
2. Manter design atual.
3. Manter arquitetura Next.js + Python.
4. Não usar OpenAI/LLM como dependência.
5. Implementar OCR/parser/template fixo.
6. Adicionar testes.
7. Garantir npm run build.
8. Garantir python -m unittest discover tests.
9. Preservar formulário editável.
10. Não gerar saída final sem validação.

---

## 30. CRITÉRIOS GLOBAIS DE QUALIDADE

O sistema estará bom quando:

- Upload único funciona.
- Upload múltiplo funciona.
- OCR retorna texto.
- Texto extraído aparece no frontend.
- Parser preenche campos corretamente.
- Campos ausentes aparecem vazios, não inventados.
- Usuário consegue revisar tudo.
- Mensagem WhatsApp sai perfeita.
- Proposta visual sai bonita.
- PNG baixa corretamente.
- Build passa.
- Testes passam.
- Deploy funciona.
- Site protegido por autenticação.

---

## 31. RESUMO EXECUTIVO PARA QUALQUER IA

Este projeto é uma plataforma interna de automação comercial para a MRL Travel.

Não é um chatbot.
Não é uma LLM livre.
É um sistema modular de extração e geração.

A lógica principal é:

Arquivos/texto
→ OCR/PDF extraction
→ parser Python por fonte
→ JSON estruturado
→ formulário editável
→ template textual ou visual
→ copiar/baixar

O frontend é Next.js/TypeScript.
O backend de extração é Python/FastAPI.
O OCR é Tesseract.
A proposta visual é React + html-to-image.
O deploy recomendado é Vercel para frontend e backend Python separado.

Qualquer IA ou desenvolvedor que continuar o projeto deve respeitar essa arquitetura.

