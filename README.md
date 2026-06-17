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
| Runtime       | Python 3.14 (slim)              |
| Framework     | FastAPI 0.115                   |
| Servidor ASGI | Uvicorn 0.23.1                  |
| Banco de dados| PostgreSQL 15                   |
| ORM           | SQLAlchemy 2.0                  |
| Driver DB     | psycopg (v3, binary)            |
| Validacao     | Pydantic v2                     |
| Auth          | JWT (PyJWT)                     |
| Logging       | structlog (JSON estruturado)    |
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
│   ├── config/
│   │   ├── __init__.py
│   │   └── logger.py                        # Logger config (structlog JSON)
│   ├── middleware/
│   │   ├── __init__.py
│   │   └── auth.py                         # JWT auth middleware (Bearer token)
│   └── interfaces/
│       └── controllers/
│           └── invoice_controller.py        # Rotas, schemas Pydantic e injecao de dependencias (schemas inline)
├── application/
│   ├── use_cases/
│   │   ├── emit_invoice.py                  # Caso de uso: emissao de NF-e
│   │   ├── cancel_invoice.py                # Caso de uso: cancelamento
│   │   └── correct_invoice.py              # Caso de uso: Carta de Correcao (CC-e)
│   ├── mappers/
│   │   └── nota_fiscal_mapper.py            # Conversao bidirecional Model <-> Entity
│   └── dtos/                                # DTOs (estrutura criada)
├── core/
│   ├── entities/nota_fiscal.py              # Entidade NotaFiscal e ItemDaNota
│   ├── enum/status_nota.py                 # StatusNota: EM_PROCESSAMENTO, AUTORIZADA, REJEITADA, CANCELADA
│   ├── value_objects/                       # CnpjCpf, Endereco, Imposto (imutaveis, auto-validados)
│   ├── exceptions/                          # DomainException, NotaJaEmitidaException, NotaNaoEncontradaException
│   ├── events/                              # Domain events (estrutura criada)
│   └── services/
│       ├── ports/                           # Interfaces ABC: EmissaoNotaPort, CancelamentoNotaPort, CartaCorrecaoPort, NotaFiscalRepository
│       └── persistence/                     # Modelos SQLAlchemy: NotaFiscalModel, ItemDaNotaModel
├── infrastructure/
│   ├── adapters/                            # Implementacoes dos ports
│   ├── external_services/
│   │   ├── sefaz_client.py                 # Stub do cliente SEFAZ
│   │   └── signer.py                       # Stub de assinatura digital
│   ├── messaging/                           # (estrutura criada)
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
| `JWT_SECRET`   | Chave secreta para assinatura JWT | `change-me-in-production` |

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

Todos os endpoints sao prefixados com `/invoices`. Autenticacao via JWT Bearer token obrigatoria (exceto `/docs`, `/redoc`, `/openapi.json`, `/health`, `/live`, `/ready`).

| Metodo | Rota | Descricao |
|--------|------|-----------|
| POST | `/invoices` | Emite uma nova NF-e |
| GET | `/invoices` | Lista todas as NF-es |
| GET | `/invoices/{chave_acesso}` | Busca NF-e pela chave (44 chars) |
| POST | `/invoices/{chave_acesso}/cancel` | Cancela uma NF-e autorizada |
| POST | `/invoices/{chave_acesso}/correction` | Carta de Correcao Eletronica (CC-e) |

> Documentacao interativa completa com schemas, exemplos e "Try it out":
> - Swagger UI: `http://localhost:8000/docs`
> - ReDoc: `http://localhost:8000/redoc`
> - Collection Postman: [`docs/ecom-invoice-service.postman_collection.json`](./docs/ecom-invoice-service.postman_collection.json)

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
[x] 60 testes automatizados (unitarios + integracao)
[~] Correcao de bugs criticos (migration invertida, protocolo_cce ausente, cancelamento com None)
[x] Fix deprecation warnings: .dict()→model_dump(), datetime.utcnow()→datetime.now(timezone.utc), SQLAlchemy declarative_base import, Pydantic min_items→min_length
[x] Clean up empty stub files (8 files deleted, 2 dirs removed)
[ ] Integracao real com SEFAZ (stub intencional — projeto pessoal)
[ ] Assinatura digital de XML (stub intencional — projeto pessoal)
[x] Autenticacao JWT nos endpoints (middleware Bearer token)
[x] Logging estruturado JSON (structlog)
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
