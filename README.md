# MRL Travel IA

Plataforma interna da MRL Travel para extração de dados de orçamentos e cartões de embarque, com geração de mensagens comerciais para WhatsApp usando templates fixos.

## 🚀 Sobre o Projeto

O MRL Travel IA permite que a equipe da MRL Travel:

- Envie prints, imagens ou PDFs de orçamentos de viagem
- Envie cartões de embarque para geração de mensagens de check-in
- Extraia dados automaticamente via OCR (imagens) ou leitura de PDF
- Revise e corrija os dados em um formulário editável
- Gere mensagens prontas para copiar e colar no WhatsApp

### Como Funciona

```
Upload de arquivo → OCR / Leitura de PDF → Parser por regras → Formulário editável → Template fixo → Mensagem pronta
```

**Não depende de OpenAI, API externa ou LLM.** Toda a lógica de extração e geração é local.

### Módulos Disponíveis

| Módulo | Função |
|--------|--------|
| **Orçamentos** | Extrai dados de orçamentos e gera mensagens comerciais para WhatsApp |
| **Check-in** | Extrai dados de cartões de embarque e gera mensagens pré-embarque |

## 📋 Pré-requisitos

- Node.js 18+
- npm

**Nenhuma chave de API é necessária.**

## 🔧 Instalação

```bash
git clone <url-do-repositorio>
cd mrl-travel-ia
npm install
```

## ▶️ Rodando Localmente

```bash
npm run dev
```

Acesse [http://localhost:3000](http://localhost:3000)

## 📁 Estrutura de Pastas

```
mrl-travel-ia/
├── app/
│   ├── api/
│   │   ├── extract/route.ts      # API: OCR + parsing
│   │   └── generate/route.ts     # API: template → mensagem
│   ├── globals.css
│   ├── layout.tsx
│   └── page.tsx
├── components/
│   ├── AgentTabs.tsx             # Navegação por abas
│   ├── AgentForm.tsx             # Formulário principal (2 etapas)
│   ├── BudgetFieldsForm.tsx      # Campos editáveis para orçamentos
│   ├── CheckinFieldsForm.tsx     # Campos editáveis para check-in
│   ├── ModeSelector.tsx          # Seletor ORÇAMENTO/GRUPO
│   ├── FileUpload.tsx            # Upload de arquivo
│   ├── ResultBox.tsx             # Exibição do resultado
│   ├── CopyButton.tsx            # Botão copiar
│   └── ErrorMessage.tsx          # Mensagem de erro
├── lib/
│   ├── ocr.ts                    # Tesseract.js OCR
│   ├── pdf.ts                    # pdf-parse + router
│   ├── parsers/
│   │   ├── budgetParser.ts       # Regex parser para orçamentos
│   │   └── checkinParser.ts      # Regex parser para check-in
│   ├── templates/
│   │   ├── budgetTemplate.ts     # Template WhatsApp orçamento
│   │   └── checkinTemplate.ts    # Template WhatsApp check-in
│   ├── agents.ts                 # Configuração dos módulos
│   └── validators.ts             # Validações de arquivo
├── types/
│   ├── agent.ts
│   ├── budget.ts
│   └── checkin.ts
├── prompts/                      # Referência histórica (não usado)
└── README.md
```

## ➕ Como Adicionar um Novo Módulo

1. **Crie o tipo** em `types/novo-modulo.ts`
2. **Crie o parser** em `lib/parsers/novoParser.ts`
3. **Crie o template** em `lib/templates/novoTemplate.ts`
4. **Adicione o AgentId** em `types/agent.ts`
5. **Registre** em `lib/agents.ts`
6. **Crie o formulário** em `components/NovoFieldsForm.tsx`
7. **Atualize** `AgentForm.tsx` e as rotas de API

## 🔍 Onde Ficam os Parsers

- `lib/parsers/budgetParser.ts` — Extração regex de dados de orçamento
- `lib/parsers/checkinParser.ts` — Extração regex de dados de cartão de embarque

## 📝 Onde Ficam os Templates

- `lib/templates/budgetTemplate.ts` — Template WhatsApp para orçamento
- `lib/templates/checkinTemplate.ts` — Template WhatsApp para check-in

## ⚠️ Limitações do OCR

- OCR funciona melhor com imagens nítidas e boa resolução
- PDFs baseados em imagem podem não ter texto extraível
- Sempre revise os campos extraídos antes de gerar a mensagem
- O parser usa heurísticas e pode não encontrar todos os campos

## 🛠 Tecnologias

- **Next.js** — Framework React com App Router
- **TypeScript** — Tipagem estática
- **Tailwind CSS** — Estilização
- **Tesseract.js** — OCR para imagens
- **pdf-parse** — Extração de texto de PDFs
