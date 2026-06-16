# Backlog — ecom-invoice-service

> Registro vivo do progresso do projeto. Atualizado a cada mudanca de estado de uma funcionalidade.
> **Ultima atualizacao:** 2026-06-16

---

## Sobre o Projeto

Microsservico de emissao e gerenciamento de Notas Fiscais eletronicas (NF-e) para plataformas de e-commerce, com suporte a emissao, cancelamento e Carta de Correcao Eletronica. Projeto educacional parte de um ecossistema polyglot de microservicos.

**Versao atual:** `1.0.0`
**Repositorio:** [github.com/odevpedro/ecom-invoice-service](https://github.com/odevpedro/ecom-invoice-service)
**Stack principal:** Python 3.11 / FastAPI / SQLAlchemy / PostgreSQL
**Ecossistema:** Polyglot — cada microservico usa uma linguagem diferente (Python, TypeScript/NestJS, etc.)

---

## Legenda

| Simbolo | Significado |
|---------|-------------|
| `[ ]`   | Pendente |
| `[~]`   | Em andamento |
| `[x]`   | Concluido |
| `P0`    | Critico — bloqueia outras features |
| `P1`    | Alta prioridade |
| `P2`    | Media prioridade |
| `P3`    | Melhoria / nice-to-have |
| `XS` `S` `M` `L` `XL` | Estimativa de complexidade |

---

## Em Andamento

> Features atualmente sendo desenvolvidas. Idealmente, maximo de 2-3 itens simultaneos.

- [~] `P0` `M` — Correcao de bugs criticos: migration invertida, protocolo_cce ausente no model, cancelamento com None, send_cancel com access_key errada

---

## Pendentes

> Ordenadas por prioridade. Itens de P0 e P1 devem entrar em "Em Andamento" primeiro.

### Integracao SEFAZ (stubs intencionais — projeto pessoal)

> SEFAZ real e assinatura digital exigem certificado A1/A3 de ICP-Brasil e credenciamento. Os stubs comprovam o fluxo; a troca para implementacao real e direta via Ports/Adapters.

- [ ] `P0` `XL` — Implementar `SefazClient` real: geracao de XML NF-e conforme layout oficial, envio SOAP/REST a SEFAZ e tratamento de retorno
- [ ] `P0` `L` — Implementar `Signer` real: assinatura digital com certificado A1 (arquivo PFX) ou A3 (token USB) usando xmlsec ou PyKCS11

### Correcao de Bugs

- [ ] `P0` `S` — Inverter `upgrade()` e `downgrade()` na migration `146d52710ce9` — `alembic upgrade head` destroi tabelas atualmente (BUG-00)
- [ ] `P0` `S` — Adicionar campo `protocolo_cce` ao modelo `NotaFiscalModel` e criar migration (BUG-01)
- [ ] `P0` `S` — Refatorar `NotaFiscalCancelamentoAdapter` para nao criar entidade com `None` (BUG-02)
- [ ] `P0` `XS` — Corrigir `SefazClient.send_cancel()` que retorna XML como `access_key`
- [ ] `P1` `XS` — Unificar `items`/`itens` no relacionamento do modelo (BUG-03)
- [ ] `P1` `XS` — Remover duplicacao de classes de exception em arquivos soltos

### Seguranca e Autorizacao

- [ ] `P1` `M` — Implementar autenticacao nos endpoints (atualmente todos publicos sem qualquer autenticacao)
- [ ] `P1` `S` — Adicionar validacao do digito verificador de CNPJ/CPF no value object `CnpjCpf` (TODO deixado no codigo)

### Mensageria

- [ ] `P2` `L` — Implementar `event_publisher.py` e `event_consumer.py` (arquivos criados mas vazios)
- [ ] `P2` `M` — Definir quais eventos de dominio serao publicados (ex: `NotaEmitida`, `NotaCancelada`)

### Infraestrutura e Qualidade

- [ ] `P1` `M` — Configurar CI/CD com GitHub Actions (lint, testes, build Docker)
- [ ] `P1` `S` — Unificar as duas instancias de `declarative_base()` para Alembic autogenerate funcionar
- [ ] `P1` `S` — Remover `create_all()` manual do `main.py` — schema deve ser gerenciado apenas via Alembic
- [ ] `P2` `M` — Adicionar testes para mapper, adapters, SefazClient e Signer (cobertura atual: 0%)
- [ ] `P2` `S` — Paginacao na listagem `GET /invoices`

### Modernizacao (deprecations)

- [ ] `P2` `S` — Migrar `datetime.utcnow()` para `datetime.now(datetime.UTC)`
- [ ] `P2` `S` — Migrar Pydantic `.dict()` para `.model_dump()` e `constr`/`conint` para `Annotated`
- [ ] `P2` `S` — Migrar `@app.on_event` para lifespan context manager

### Melhorias

- [ ] `P3` `M` — Tratamento global de excecoes (atualmente cada rota tem try/except individual)
- [ ] `P3` `S` — Padronizar envelope de erro (`{"statusCode": ..., "error": "...", "message": "..."}`)

### Seguranca e Autorizacao

- [ ] `P1` `M` — Implementar autenticacao nos endpoints (atualmente todos publicos sem qualquer autenticacao)
- [ ] `P1` `S` — Adicionar validacao do digito verificador de CNPJ/CPF no value object `CnpjCpf` (TODO deixado no codigo)

### Mensageria

- [ ] `P2` `L` — Implementar `event_publisher.py` e `event_consumer.py` (arquivos criados mas vazios)
- [ ] `P2` `M` — Definir quais eventos de dominio serao publicados (ex: `NotaEmitida`, `NotaCancelada`)

### Infraestrutura e Qualidade

- [ ] `P1` `M` — Configurar CI/CD com GitHub Actions (lint, testes, build Docker)
- [ ] `P2` `M` — Adicionar testes unitarios de dominio (entidades e value objects isolados de infra)
- [ ] `P2` `S` — Paginacao na listagem `GET /invoices`
- [ ] `P3` `S` — Implementar `repository_impl.py` (arquivo criado mas vazio; logica esta em `nota_fiscal_sqlalchemy.py`)

### Melhorias

- [ ] `P3` `M` — Tratamento global de excecoes (atualmente cada rota tem try/except individual)
- [ ] `P3` `S` — Padronizar envelope de erro (`{"statusCode": ..., "error": "...", "message": "..."}`)

---

## Concluidas

> Features finalizadas com suas respectivas datas de conclusao.

- [x] `P0` `M` — Estrutura base (Clean Architecture: core / application / infrastructure / app) — *(2025-06-14)*
- [x] `P0` `S` — Configuracao Docker + PostgreSQL 15 (Dockerfile + docker-compose.yml) — *(2025-06-14)*
- [x] `P0` `S` — Migrations com Alembic (revisao `146d52710ce9`) — *(2025-06-14)*
- [x] `P0` `M` — Value Objects: `CnpjCpf`, `Endereco` (validacao de UF e CEP), `Imposto` (ICMS, IPI, PIS, COFINS) — *(2025-06-14)*
- [x] `P0` `S` — Entidade de dominio `NotaFiscal` com `ItemDaNota` e enum `StatusNota` — *(2025-06-14)*
- [x] `P0` `M` — Use case `EmitInvoiceUseCase`: emite NF-e via port e persiste resultado — *(2025-06-14)*
- [x] `P0` `M` — Use case `CancelInvoiceUseCase`: cancela NF-e autorizada via port e persiste resultado — *(2025-06-14)*
- [x] `P0` `M` — Use case `CorrectionInvoiceUseCase`: emite CC-e para nota autorizada via port e persiste protocolo — *(2025-06-14)*
- [x] `P1` `M` — API REST com 5 endpoints (POST emitir, GET listar, GET buscar, POST cancelar, POST corrigir) — *(2025-06-14)*
- [x] `P1` `M` — Testes de integracao com FastAPI `TestClient` cobrindo os 5 endpoints e cenarios de erro (11 cenarios) — *(2025-06-14)*
- [x] `P1` `S` — Testes unitarios de entidades e value objects (31 cenarios) — *(2025-06-14)*
- [x] `P1` `S` — Testes unitarios de casos de uso (9 cenarios) — *(2025-06-14)*
- [x] `P1` `S` — Mapper `NotaFiscalMapper`: conversao bidirecional entre modelo SQLAlchemy e entidade de dominio — *(2025-06-14)*
- [x] `P0` `S` — Documentacao tecnica (README, backlog, system-feature-flows, data-model) — *(2026-06-16)*

---

## Bugs Conhecidos

> Problemas identificados que ainda nao foram corrigidos.

| ID | Descricao | Severidade | Reportado em |
|----|-----------|------------|--------------|
| #BUG-00 | Migration `146d52710ce9` tem `upgrade()` e `downgrade()` invertidos — `alembic upgrade head` DESTROI as tabelas | Critica | 2026-06-16 |
| #BUG-01 | Campo `protocolo_cce` usado no `NotaFiscalMapper` mas ausente em `NotaFiscalModel` — persistencia do protocolo da CC-e falha silenciosamente | Alta | 2026-04-16 |
| #BUG-02 | `NotaFiscalCancelamentoAdapter.cancelar()` cria uma `NotaFiscal` temporaria com `cnpj=None` e `endereco=None` para trafegar apenas status e protocolo — viola invariantes da entidade | Media | 2026-04-16 |
| #BUG-03 | `NotaFiscalModel` tem relacionamento mapeado como `items` mas o mapper acessa `itens` com fallback — inconsistencia de nomenclatura | Baixa | 2026-04-16 |
| #BUG-04 | `SefazClient.send_cancel()` retorna o signed XML como `access_key` em vez da chave de acesso real | Media | 2026-06-16 |
| #BUG-05 | Duas classes `Base` diferentes (`core/services/persistence/base.py` e `infrastructure/persistence/db.py`) — Alembic autogenerate nao enxerga os modelos | Alta | 2026-06-16 |
| #BUG-06 | `NotaNaoEncontradaException` e `NotaJaEmitidaException` definidas em dois arquivos cada — risco de `ImportError` | Media | 2026-06-16 |
| #BUG-07 | `CartaCorrecaoPort.corrigir()` declara retorno `NotaFiscal` mas adapter retorna `SefazResponse` — violacao do contrato da porta | Media | 2026-06-16 |

---

## Notas e Decisoes Pendentes

> Pontos em aberto que precisam de decisao antes de serem desenvolvidos.

- [ ] Definir certificado digital padrao (A1 arquivo vs A3 token) e como injetar via variavel de ambiente no `Signer` (apenas quando for implementar integracao real)
- [ ] Decidir se o `SefazClient` apontara para o ambiente de homologacao (hom.nfe.fazenda.gov.br) ou producao por variavel de ambiente (apenas quando for implementar integracao real)
- [ ] Avaliar se `event_publisher` usara RabbitMQ, Kafka ou outro broker — nenhuma dependencia de mensageria esta em `requirements.txt`
- [ ] Definir estrategia de autenticacao: JWT interno, API Key ou integracao com servico de identidade externo

---

## Historico de Versoes

| Versao | Data | Principais entregas |
|--------|------|---------------------|
| `1.0.0` | 2025-06-14 | Estrutura Clean Architecture, 3 use cases (emissao, cancelamento, CC-e), API REST, testes de integracao |
| `1.0.1` | 2026-06-16 | Auditoria de codigo: 66 issues encontradas, documentacao atualizada |
