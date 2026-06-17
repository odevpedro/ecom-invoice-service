# Arquitetura do Ecossistema Ecom

> Visao geral, fluxo de ponta a ponta e diagrama de dependencias entre os microservicos da plataforma de e-commerce.

---

## Indice

- [Visao Geral](#visao-geral)
- [Mapa dos Servicos](#mapa-dos-servicos)
- [Fluxo de Criacao de Pedido (End-to-End)](#fluxo-de-criacao-de-pedido-end-to-end)
- [Fluxo de Navegacao e Compra (Usuario)](#fluxo-de-navegacao-e-compra-usuario)
- [Tabela de Dependencias entre Servicos](#tabela-de-dependencias-entre-servicos)
- [API Gateway (Conceitual)](#api-gateway-conceitual)
- [Decisoes Tecnicas (ADRs)](#decisoes-tecnicas-adrs)

---

## Visao Geral

O ecossistema e composto por **8 microservicos independentes**, cada um em sua propria linguagem e banco de dados, comunicando-se via HTTP síncrono. O servico central e o **Order Service**, que atua como orquestrador do fluxo de compra.

O projeto e **educacional/pessoal** — servicos externos (gateway de pagamento, SEFAZ, transportadoras, SMTP) usam stubs intencionais que podem ser substituidos por implementacoes reais sem impacto nas camadas internas.

### Principios Arquiteturais

| Principio | Descricao |
|-----------|-----------|
| **Polyglot** | Cada servico usa a linguagem mais adequada ao seu dominio |
| **Database per Service** | Cada servico tem seu proprio banco PostgreSQL |
| **Comunicacao síncrona** | HTTP entre servicos (futuramente: eventos assincronos via RabbitMQ) |
| **Stub-first** | Dependencias externas comecam como stubs e evoluem para implementacoes reais |
| **Observabilidade** | Todos os servicos expoem `/health`, `/live`, `/ready` e propagam `X-Request-ID` |

---

## Mapa dos Servicos

```
┌─────────────────────────────────────────────────────────────────────┐
│                                                                     │
│   ┌──────────────┐    ┌──────────────┐    ┌──────────────────┐     │
│   │  User Service │    │   Product    │    │  Shipping Service│     │
│   │  (Java/Spring)│    │   Catalog    │    │    (Go/gin)      │     │
│   │  :3007        │    │  (NestJS/TS) │    │    :3005         │     │
│   └──────┬───────┘    └──────┬───────┘    └───────┬──────────┘     │
│          │                   │                     │                │
│          │  GET /users/{id}  │  GET /products      │  POST /calculate│
│          ▼                   ▼                     ▼                │
│   ┌──────────────────────────────────────────────────────────────┐ │
│   │                    Order Service (Java/Spring)                │ │
│   │                    Orchestrator - :3003                       │ │
│   │                                                                │ │
│   │  Flow: validateUser → fetchProducts → calcShipping →          │ │
│   │        processPayment → issueInvoice → saveOrder              │ │
│   └───┬───────┬───────────────┬──────────────┬───────────────────┘ │
│       │       │               │              │                      │
│       │       │               │              │                      │
│       ▼       ▼               ▼              ▼                      │
│  ┌──────────┐ ┌──────────────┐ ┌──────────┐ ┌─────────────────┐   │
│  │  Cart    │ │ Payment      │ │  Invoice │ │  Notification   │   │
│  │  Service │ │ Service      │ │  Service │ │  Service        │   │
│  │ (Express)│ │ (FastAPI/Py) │ │ (FastAPI)│ │ (Express)       │   │
│  │ :3002    │ │ :3004        │ │ :3006    │ │ :3008           │   │
│  └──────────┘ └──────────────┘ └──────────┘ └─────────────────┘   │
│                                                                     │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │                    Message Broker (RabbitMQ)                  │   │
│  │                    :5672 (stub — nao implementado)            │   │
│  └─────────────────────────────────────────────────────────────┘   │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

### Legenda

| Servico | Porta | Stack | Banco | Persistencia |
|---------|-------|-------|-------|--------------|
| **Product Catalog** | 3001 | NestJS + TypeScript | PostgreSQL | TypeORM com migrations |
| **Cart** | 3002 | Express + Node.js | PostgreSQL | Sequelize com migrations |
| **Order** | 3003 | Spring Boot + Java | PostgreSQL | JPA/Hibernate (ddl-auto) |
| **Payment** | 3004 | FastAPI + Python | PostgreSQL | SQLAlchemy + Alembic (opcional) |
| **Shipping** | 3005 | Go + gorilla/mux | PostgreSQL | database/sql + lib/pq (opcional) |
| **Invoice** | 3006 | FastAPI + Python | PostgreSQL | SQLAlchemy + Alembic |
| **User** | 3007 | Spring Boot + Java | PostgreSQL | JPA/Hibernate (ddl-auto) |
| **Notification** | 3008 | Express + Node.js | — | Stateless (sem banco) |

---

## Fluxo de Criacao de Pedido (End-to-End)

Este e o fluxo mais importante do ecossistema — a orquestracao completa de um pedido, envolvendo 6 servicos.

### Diagrama de Sequencia

```mermaid
sequenceDiagram
    participant Client as Cliente (App/Frontend)
    participant Order as Order Service (:3003)
    participant User as User Service (:3007)
    participant Product as Product Catalog (:3001)
    participant Shipping as Shipping Service (:3005)
    participant Payment as Payment Service (:3004)
    participant Invoice as Invoice Service (:3006)

    Client->>Order: POST /api/orders { userId, items[], address }
    activate Order

    Note over Order: Step 1 — Validar Usuario
    Order->>User: GET /api/users/{userId}
    User-->>Order: 200 { id, name, email }
    alt Usuario nao encontrado
        User-->>Order: 404 / timeout
        Order-->>Client: 400 { error: "USER_NOT_FOUND" }
    end

    Note over Order: Step 2 — Buscar Produtos
    loop Para cada item
        Order->>Product: GET /api/products/{productId}
        Product-->>Order: 200 { id, sku, name, priceCents }
    end
    alt Produto nao encontrado
        Product-->>Order: 404 / timeout
        Order-->>Client: 400 { error: "PRODUCT_NOT_FOUND" }
    end

    Note over Order: Step 3 — Calcular Frete
    Order->>Shipping: POST /api/shipping/calculate { from_cep, to_cep, weight_kg }
    Shipping-->>Order: 200 { price_cents, estimated_days, carrier }
    alt Falha no calculo
        Shipping-->>Order: timeout
        Order-->>Client: 400 { error: "SHIPPING_FAILED" }
    end

    Note over Order: Step 4 — Processar Pagamento
    Order->>Payment: POST /api/payments { orderId, amountCents }
    Payment-->>Order: 201 { id, status: "confirmed" }
    alt Pagamento rejeitado
        Payment-->>Order: 422 / timeout
        Order-->>Client: 400 { error: "PAYMENT_FAILED" }
    end

    Note over Order: Step 5 — Emitir Nota Fiscal
    Order->>Invoice: POST /invoices { ... }
    Invoice-->>Order: 201 { chave_acesso, status: "autorizada" }
    alt Falha na emissao
        Invoice-->>Order: 422 / timeout
        Note over Order: COMPENSACAO: estornar pagamento
        Order->>Payment: POST /api/payments/{id}/refund
        Order-->>Client: 400 { error: "INVOICE_FAILED" }
    end

    Note over Order: Step 6 — Salvar e Confirmar
    Order->>Order: Salva Order + OrderItem no banco
    Order->>Order: Status = CONFIRMED
    Order-->>Client: 201 { id, status, items, totalCents }
    deactivate Order
```

### Passo a Passo (Didatico)

1. **Cliente envia pedido** — Um POST com userId, lista de itens e endereco de entrega chega ao Order Service.

2. **Valida usuario** — O Order Service pergunta ao User Service: "Esse usuario existe?". Se nao, para aqui.

3. **Busca produtos** — Para cada item do pedido, consulta o Product Catalog: "Qual o nome, SKU e preco desse produto?". Isso garante que o preco e o mais atual, nao o que estava no carrinho.

4. **Calcula frete** — Pergunta ao Shipping Service: "Quanto custa e em quantos dias chega?" baseado nos CEPs e peso total.

5. **Processa pagamento** — Envia para o Payment Service: "Cobra R$ X,00 desse pedido". O Payment Service aciona o gateway (stub) e retorna confirmacao.

6. **Emite nota fiscal** — Chama o Invoice Service: "Emite a NF-e com esses dados". O Invoice Service valida, gera a chave de acesso de 44 digitos e retorna autorizada.

7. **Se tudo deu certo** — Salva o pedido no banco com status CONFIRMED e devolve pro cliente.

8. **Se algo falhou** — Faz rollback (ex: se a nota fiscal falhou, estorna o pagamento) e retorna erro.

### Mecanismos de Residencia

| Mecanismo | Descricao | Implementado em |
|-----------|-----------|-----------------|
| **Circuit Breaker** | Se um servico downstream esta fora, para de chamar-lo por 10s e usa fallback | Order Service (resilience4j) |
| **Retry com backoff** | Tenta 3 vezes com 2s de intervalo antes de desistir | Order Service (@Retryable) |
| **Stub fallback** | Se o servico nao responde, retorna dados mock | Todos os 5 clients do Order |
| **SAGA Compensation** | Se um passo falha, reverte passos anteriores (estorno, cancelamento NF) | Order Service (SagaCoordinator) |
| **DB Fallback** | Se o banco esta fora, usa dados em memoria | Cart, Payment, Shipping |

---

## Fluxo de Navegacao e Compra (Usuario)

```
                  ┌──────────────────┐
                  │  Navega em       │
                  │  produtos        │
                  │  GET /api/products│
                  │  (?category, ?q, │
                  │   ?page, ?limit) │
                  └────────┬─────────┘
                           │
                           ▼
                  ┌──────────────────┐
                  │  Adiciona ao     │
                  │  carrinho        │
                  │  POST /api/cart  │
                  │  /{userId}/items  │
                  │                  │
                  │  Valida: produto │
                  │  existe? usuario │
                  │  existe?         │
                  └────────┬─────────┘
                           │
                           ▼
                  ┌──────────────────┐
                  │  Finaliza compra │
                  │  POST /api/orders│
                  │                  │
                  │  (fluxo completo │
                  │  de orquestracao)│
                  └────────┬─────────┘
                           │
                           ▼
                  ┌──────────────────┐
                  │  Recebe          │
                  │  notificacao     │
                  │  (RabbitMQ -     │
                  │   futuro)        │
                  └──────────────────┘
```

---

## Tabela de Dependencias entre Servicos

Cada linha indica que o servico da esquerda **consome HTTP** do servico do topo.

| Servico ↓ / Consome → | Catalog | Cart | Order | Payment | Shipping | Invoice | User | Notification |
|------------------------|:-------:|:----:|:-----:|:-------:|:--------:|:-------:|:----:|:------------:|
| **Product Catalog** | — | — | — | — | — | — | — | — |
| **Cart** | ✅ | — | — | — | — | — | ✅ | — |
| **Order** | ✅ | — | — | ✅ | ✅ | ✅ | ✅ | — |
| **Payment** | — | — | ✅ | — | — | — | — | ✅ |
| **Shipping** | — | — | ✅ | — | — | — | — | — |
| **Invoice** | — | — | — | — | — | — | — | — |
| **User** | — | — | — | — | — | — | — | ✅ |
| **Notification** | — | — | — | — | — | — | — | — |

> O **Cart e Invoice** nao dependem do Order. Eles sao consumidos _por_ ele.  
> O **Notification** depende apenas do RabbitMQ (futuro), nenhum servico HTTP.

### Resumo de Dependencias

| Servico | Depende de | E consumido por |
|---------|------------|-----------------|
| **Product Catalog** | Nenhum | Cart, Order |
| **Cart** | Product Catalog, User | Nenhum (cliente final) |
| **Order** | Product, User, Shipping, Payment, Invoice | Nenhum (cliente final) |
| **Payment** | Order (status check) | Order |
| **Shipping** | Order (consulta) | Order |
| **Invoice** | Nenhum | Order |
| **User** | Nenhum | Cart, Order |
| **Notification** | RabbitMQ (futuro) | Order, User (futuro) |

---

## API Gateway (Conceitual)

Atualmente os clientes acessam cada servico diretamente em sua porta. Futuramente, um **API Gateway** unificara o roteamento:

```
                    ┌─────────────────┐
                    │   API Gateway    │
                    │   (porta unica)  │
                    └──┬──┬──┬──┬──┬──┘
                       │  │  │  │  │
         ┌─────────────┘  │  │  │  └──────────────┐
         │                │  │  │                  │
         ▼                ▼  ▼  ▼                  ▼
   Product Catalog    Cart   Order ...      Notification
    (3001)           (3002) (3003)           (3008)
```

Beneficios:
- URL unica (`/api/products`, `/api/cart`, `/api/orders`)
- Autenticacao centralizada (JWT validado uma vez no gateway)
- Rate limiting global
- Versionamento de API

---

## Decisoes Tecnicas (ADRs)

### ADR-001 — Polyglot Microservices

| Campo | Detalhe |
|-------|---------|
| **Status** | Aceita |
| **Data** | 2026-01-15 |
| **Contexto** | Decidir se todos os servicos usam a mesma linguagem ou cada um escolhe a melhor para seu dominio |
| **Decisao** | Cada servico usa a linguagem mais adequada: Java para servicos com regras complexas e equipe familiar, Python para prototipacao rapida, Go para performance, TypeScript para type safety |
| **Consequencias** | Curva de aprendizado maior para manter o ecossistema; cada servico usa as bibliotecas e padroes da sua linguagem |

### ADR-002 — Database per Service

| Campo | Detalhe |
|-------|---------|
| **Status** | Aceita |
| **Data** | 2026-01-15 |
| **Contexto** | Decidir entre banco unico compartilhado ou um banco por servico |
| **Decisao** | Cada servico tem seu proprio banco PostgreSQL, acessado apenas por ele |
| **Consequencias** | Nao ha risco de um servico corromper dados de outro; consultas entre servicos sao via HTTP, nao via JOIN no banco |

### ADR-003 — Comunicacao Sincrona (HTTP) com Stub Fallback

| Campo | Detalhe |
|-------|---------|
| **Status** | Aceita |
| **Data** | 2026-03-01 |
| **Contexto** | Definir como os servicos se comunicam entre si |
| **Decisao** | Comunicacao sincrona via HTTP REST com fallback stub quando o servico destino esta fora |
| **Consequencias** | Simplicidade de implementacao; dependencia de disponibilidade dos servicos (mitigada por circuit breaker + retry + stub) |

### ADR-004 — Stubs Intencionais para Servicos Externos

| Campo | Detalhe |
|-------|---------|
| **Status** | Aceita |
| **Data** | 2026-03-01 |
| **Contexto** | Gateway de pagamento, SEFAZ, transportadoras e SMTP exigem credenciais reais ou certificado digital |
| **Decisao** | Todos os servicos externos comecam como stubs, com interfaces bem definidas para substituicao futura |
| **Consequencias** | Projeto roda 100% local sem dependencias externas; migracao para producao exige implementar cada adapter |

### ADR-005 — Resposta Padronizada (Envelope de Erro)

| Campo | Detalhe |
|-------|---------|
| **Status** | Aceita |
| **Data** | 2026-06-01 |
| **Contexto** | Cada servico implementava erro de forma diferente (texto puro, JSON variado) |
| **Decisao** | Todos os servicos usam o mesmo envelope: `{ data, error: { code, message, details }, meta: { requestId } }` |
| **Consequencias** | Cliente unico de tratamento de erro no frontend; middleware de erro consistente em todas as linguagens |

---

## Testes e Qualidade

| Servico | Testes | Framework | CI |
|---------|--------|-----------|----|
| Product Catalog | 17 | Jest | GitHub Actions |
| Cart | 21 | Jest + Supertest | GitHub Actions |
| Order | 3 | JUnit 5 + Mockito | GitHub Actions |
| Payment | 5 | pytest | GitHub Actions |
| Shipping | 8 | Go testing | GitHub Actions |
| Invoice | 60 | pytest | GitHub Actions |
| User | 11 | JUnit 5 + Mockito | GitHub Actions |
| Notification | 9 | Jest + Supertest | GitHub Actions |
| **Total** | **134** | — | — |

---

## Documentacao Relacionada

| Documento | Descricao |
|-----------|-----------|
| [Invoice: Fluxos de Funcionalidades](./system-feature-flows.md) | Fluxo interno detalhado do Invoice Service |
| [Invoice: Modelo de Dados](./data-model.md) | Entidades, relacionamentos e enums do Invoice |
| [Invoice: Backlog](./backlog.md) | Status do projeto, bugs e planejamento |
| Cada servico | README.md + docs/ no respectivo repositorio |

---

<p align="center">
  Documentacao do ecossistema ecom — 8 microservicos, 4 linguagens, 134 testes.
</p>
