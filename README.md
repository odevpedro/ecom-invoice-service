# ecom-invoice-service

> Microsservico de emissao e gerenciamento de Notas Fiscais eletronicas (NF-e) para plataformas de e-commerce — emite, consulta, cancela e corrige NF-es via API REST.

[![License](https://img.shields.io/github/license/odevpedro/ecom-invoice-service?style=flat-square)](./LICENSE)
[![Last Commit](https://img.shields.io/github/last-commit/odevpedro/ecom-invoice-service?style=flat-square)](https://github.com/odevpedro/ecom-invoice-service/commits/master)

---

## Sobre o Projeto

Servico responsavel pelo ciclo de vida completo de uma NF-e dentro de um ecossistema de e-commerce educacional. Recebe os dados do emitente, destinatario e itens via HTTP, aplica as regras fiscais de dominio, aciona a integracao com a SEFAZ (via stub) e persiste o resultado em PostgreSQL.

A integracao com a SEFAZ e a assinatura digital sao stubs intencionais — projeto pessoal/educacional sem acesso a certificado digital ICP-Brasil. A arquitetura de Ports/Adapters permite substitui-los sem impacto nas camadas internas.

Este servico faz parte de um ecossistema **polyglot** de microservicos, onde cada servico usa uma linguagem diferente (Python, TypeScript/NestJS, etc.).

---

## Stack & Arquitetura

| Camada        | Tecnologia                      |
|---------------|---------------------------------|
| Runtime       | Python 3.11 (slim)              |
| Framework     | FastAPI 0.115                   |
| Servidor ASGI | Uvicorn 0.23.1                  |
| Banco de dados| PostgreSQL 15                   |
| ORM           | SQLAlchemy 2.0                  |
| Driver DB     | psycopg (v3, binary)            |
| Validacao     | Pydantic v2                     |
| Migrations    | Alembic 1.16                    |
| Mensageria    | Nao implementado (estrutura criada) |
| Infra         | Docker + Docker Compose         |
| Testes        | pytest 8.4                      |

> Padrao arquitetural: **Clean Architecture** com separacao em camadas `core (domain) → application → infrastructure → app (presentation)`.

---

## Estrutura de Pastas

```
ecom-invoice-service/
├── app/
│   ├── main.py                              # Entrypoint: cria app FastAPI, inclui routers
│   └── interfaces/
│       └── controllers/
│           └── invoice_controller.py        # Rotas, schemas Pydantic e injecao de dependencias
├── application/
│   ├── use_cases/
│   │   ├── emit_invoice.py                  # Caso de uso: emissao de NF-e
│   │   ├── cancel_invoice.py                # Caso de uso: cancelamento
│   │   └── correct_invoice.py              # Caso de uso: Carta de Correcao (CC-e)
│   ├── mappers/
│   │   └── nota_fiscal_mapper.py            # Conversao bidirecional Model <-> Entity
│   └── dtos/                                # DTOs (estrutura criada, arquivos vazios)
├── core/
│   ├── entities/nota_fiscal.py              # Entidade NotaFiscal e ItemDaNota
│   ├── enum/status_nota.py                 # StatusNota: EM_PROCESSAMENTO, AUTORIZADA, REJEITADA, CANCELADA
│   ├── value_objects/                       # CnpjCpf, Endereco, Imposto (imutaveis, auto-validados)
│   ├── exceptions/                          # DomainException, NotaJaEmitidaException, NotaNaoEncontradaException
│   ├── events/                              # Domain events (estrutura criada, arquivos vazios)
│   └── services/
│       ├── ports/                           # Interfaces ABC: EmissaoNotaPort, CancelamentoNotaPort, CartaCorrecaoPort, NotaFiscalRepository
│       └── persistence/                     # Modelos SQLAlchemy: NotaFiscalModel, ItemDaNotaModel
├── infrastructure/
│   ├── adapters/                            # Implementacoes dos ports
│   ├── external_services/
│   │   ├── sefaz_client.py                 # Stub do cliente SEFAZ
│   │   └── signer.py                       # Stub de assinatura digital
│   ├── messaging/                           # event_publisher.py e event_consumer.py (estrutura criada)
│   └── persistence/
│       └── db.py                            # Engine SQLAlchemy e SessionLocal
├── alembic/                                 # Migrations do banco (migration atual invertida — BUG-00)
├── tests/
│   ├── test_invoice_api.py                 # Testes de integracao (11 cenarios)
│   ├── core/
│   │   ├── test_entities.py                # Testes de dominio (14)
│   │   └── test_value_objects.py           # Testes de value objects (17)
│   └── application/
│       └── test_use_cases.py               # Testes de casos de uso (9)
├── docs/
│   ├── system-feature-flows.md
│   ├── data-model.md
│   └── backlog.md
├── Dockerfile
├── docker-compose.yml
├── alembic.ini
└── requirements.txt
```

---

## Como Rodar Localmente

### Pre-requisitos

- Docker + Docker Compose

### Setup

```bash
# 1. Clone o repositorio
git clone https://github.com/odevpedro/ecom-invoice-service.git && cd ecom-invoice-service

# 2. Suba os servicos (banco + aplicacao)
docker compose up -d

# 3. Execute as migrations
docker compose exec app alembic upgrade head
```

A API estara disponivel em `http://localhost:8000`.

> A unica variavel de ambiente necessaria e `DATABASE_URL`. O valor padrao ja esta configurado no `docker-compose.yml`.

### Variaveis de Ambiente

| Variavel       | Descricao                       | Valor padrao (dev)                                           |
|----------------|---------------------------------|--------------------------------------------------------------|
| `DATABASE_URL` | URL de conexao com o PostgreSQL | `postgresql+psycopg://user:password@localhost:5432/invoice_db` |

---

## Testes

```bash
# Todos os testes (60 cenarios)
docker compose exec app pytest

# Com verbose
docker compose exec app pytest -v

# Com cobertura
docker compose exec app pytest --cov=. --cov-report=term-missing
```

**Distribuicao dos testes:**
| Suite | Arquivo | Cenarios | Cobertura |
|-------|---------|----------|-----------|
| Unitarios (value objects) | `tests/core/test_value_objects.py` | 17 | CnpjCpf, Endereco, Imposto |
| Unitarios (entidades) | `tests/core/test_entities.py` | 14 | NotaFiscal, ItemDaNota, StatusNota |
| Unitarios (use cases) | `tests/application/test_use_cases.py` | 9 | Emitir, Cancelar, Corrigir |
| Integracao (API) | `tests/test_invoice_api.py` | 11 | 5 endpoints + cenarios de erro |

---

## API — Endpoints

Todos os endpoints sao prefixados com `/invoices`. Autenticacao: **Nao implementada** (publico).

---

### POST /invoices — Emitir NF-e

Cria uma nova NF-e e a submete a SEFAZ (stub).

**Request body:**

| Campo | Tipo | Obrigatorio | Descricao |
|-------|------|-------------|-----------|
| `emitente_cnpj` | `string` (14 chars) | sim | CNPJ do emitente (apenas digitos) |
| `destinatario_cnpj` | `string` (14 chars) | sim | CNPJ do destinatario (apenas digitos) |
| `emitente_endereco` | `object` | sim | Endereco do emitente |
| `destinatario_endereco` | `object` | sim | Endereco do destinatario |
| `itens` | `array` | sim | Minimo 1 item |

**Campos de endereco:** `logradouro`, `numero`, `municipio`, `uf` (2 letras), `cep` (8 digitos), `complemento` (opcional), `bairro` (opcional)

**Campos de item:** `sku` (3-10 chars alfanumericos), `descricao`, `quantidade` (>0), `valor_unitario` (>0), `cfop` (4 digitos), `ncm` (8 digitos), `cst` (3 digitos), `impostos` (objeto com `icms`, `ipi`, `pis`, `cofins`)

**Respostas:**
| Status | Significado |
|--------|-------------|
| `201` | NF-e emitida e autorizada |
| `422` | Dados invalidos (validacao Pydantic) |
| `400` | Erro de dominio (ex: CNPJ invalido) |

**Exemplo:**
```bash
curl -X POST http://localhost:8000/invoices \
  -H "Content-Type: application/json" \
  -d '{
    "emitente_cnpj": "12345678000199",
    "destinatario_cnpj": "98765432000100",
    "emitente_endereco": {
      "logradouro": "Rua das Flores", "numero": "100",
      "municipio": "Sao Paulo", "uf": "SP", "cep": "01001000"
    },
    "destinatario_endereco": {
      "logradouro": "Av Paulista", "numero": "2000",
      "municipio": "Sao Paulo", "uf": "SP", "cep": "01310000"
    },
    "itens": [{
      "sku": "NOTE01", "descricao": "Notebook",
      "quantidade": 1, "valor_unitario": 4500.00,
      "cfop": "5102", "ncm": "84713000", "cst": "102",
      "impostos": { "icms": 18, "ipi": 5, "pis": 1.65, "cofins": 7.6 }
    }]
  }'
```

---

### GET /invoices — Listar NF-es

Retorna todas as NF-es emitidas.

| Status | Significado |
|--------|-------------|
| `200` | Lista de NF-es (pode ser array vazio `[]`) |

---

### GET /invoices/{chave_acesso} — Buscar NF-e

Busca uma NF-especifica pela chave de acesso (44 caracteres).

| Status | Significado |
|--------|-------------|
| `200` | NF-e encontrada |
| `404` | Chave nao encontrada |

---

### POST /invoices/{chave_acesso}/cancel — Cancelar NF-e

Cancela uma NF-e autorizada. Sem body — apenas a chave na URL.

| Status | Significado |
|--------|-------------|
| `200` | NF-e cancelada com sucesso |
| `404` | Chave nao encontrada |

```bash
curl -X POST http://localhost:8000/invoices/{{chave_acesso}}/cancel
```

---

### POST /invoices/{chave_acesso}/correction — Carta de Correcao (CC-e)

Emite uma CC-e para corrigir dados de uma NF-e autorizada.

**Request body:**

| Campo | Tipo | Obrigatorio | Descricao |
|-------|------|-------------|-----------|
| `texto_correcao` | `string` (1-500 chars) | sim | Texto da correcao |

| Status | Significado |
|--------|-------------|
| `200` | CC-e aceita pela SEFAZ (stub) |
| `404` | Chave nao encontrada |
| `400` | NF-e nao esta em status `AUTORIZADA` |

```bash
curl -X POST http://localhost:8000/invoices/{{chave_acesso}}/correction \
  -H "Content-Type: application/json" \
  -d '{"texto_correcao": "Corrigir endereco para Rua X, 123"}'
```

---

> Documentacao interativa (Swagger): `http://localhost:8000/docs`
> Collection Postman: [`docs/ecom-invoice-service.postman_collection.json`](./docs/ecom-invoice-service.postman_collection.json)

---

## Documentacao Tecnica

| Documento | Descricao |
|-----------|-----------|
| [Fluxos de Funcionalidades](./docs/system-feature-flows.md) | Fluxo interno detalhado de cada feature, diagramas de sequencia e ADRs |
| [Modelo de Dados](./docs/data-model.md) | Entidades, relacionamentos, enums e decisoes de modelagem |
| [Backlog](./docs/backlog.md) | Status de desenvolvimento, bugs conhecidos e decisoes pendentes |

---

## Status do Projeto

```
[x] Estrutura base (Clean Architecture)
[x] Configuracao Docker + PostgreSQL 15
[x] Migrations com Alembic
[x] Value Objects: CnpjCpf, Endereco, Imposto
[x] Emissao de NF-e (use case + adapter stub)
[x] Cancelamento de NF-e (use case + adapter stub)
[x] Carta de Correcao Eletronica (use case + adapter stub)
[x] 51 testes automatizados (unitarios + integracao)
[~] Correcao de bugs criticos (migration invertida, protocolo_cce ausente, cancelamento com None)
[ ] Integracao real com SEFAZ (stub intencional — projeto pessoal)
[ ] Assinatura digital de XML (stub intencional — projeto pessoal)
[ ] Autenticacao/autorizacao nos endpoints
[ ] Mensageria (event_publisher e event_consumer)
[ ] CI/CD com GitHub Actions
```

---

## Contribuindo

1. Fork o repositorio
2. Crie uma branch: `git checkout -b feature/minha-feature`
3. Commit suas mudancas: `git commit -m 'feat: adiciona minha feature'`
4. Push: `git push origin feature/minha-feature`
5. Abra um Pull Request descrevendo o que foi feito

> Siga o padrao [Conventional Commits](https://www.conventionalcommits.org/pt-br/).

---

## Licenca

Distribuido sob a licenca MIT. Veja [LICENSE](./LICENSE) para mais informacoes.

---

<p align="center">
  Feito com foco em qualidade por <a href="https://github.com/odevpedro">@odevpedro</a>
</p>
