# System Architecture Overview — Ecossistema E-Commerce

> Visao geral dos microservicos essenciais de um e-commerce, suas comunicacoes e boundaries.
> **Ultima atualizacao:** 2026-06-16

---

## Diagrama de Microservicos

```mermaid
graph TB
    subgraph "API Gateway"
        GW["API Gateway<br/>(roteamento / auth / rate-limit)"]
    end

    subgraph "Core Commerce"
        PC["Product Catalog<br/>TypeScript / NestJS<br/>Produtos, categorias, SKUs"]
        CT["Cart Service<br/>Linguagem a definir<br/>Carrinho de compras"]
        OR["Order Service<br/>Linguagem a definir<br/>Pedidos, status, historico"]
        PY["Payment Service<br/>Linguagem a definir<br/>Pagamentos, gateway, reembolso"]
        SH["Shipping Service<br/>Linguagem a definir<br/>Frete, calculo, rastreio"]
    end

    subgraph "Fiscal & Legal"
        IV["Invoice Service<br/>Python / FastAPI<br/>NF-e, cancelamento, CC-e"]
    end

    subgraph "Customer Platform"
        US["User Service<br/>Linguagem a definir<br/>Clientes, auth, enderecos"]
        NT["Notification Service<br/>Linguagem a definir<br/>Email, SMS, push"]
    end

    subgraph "Shared Infrastructure"
        DB[("PostgreSQL<br/>(1 banco por servico)")]
        MG["Message Broker<br/>(RabbitMQ / Kafka)"]
    end

    %% Conexoes via API Gateway
    GW --> PC
    GW --> CT
    GW --> OR
    GW --> PY
    GW --> SH
    GW --> IV
    GW --> US
    GW --> NT

    %% Comunicacoes entre servicos
    CT --> PC
    CT --> US
    OR --> CT
    OR --> PC
    OR --> US
    OR --> SH
    OR --> PY
    OR --> IV
    PY --> OR
    PY --> NT
    SH --> OR
    IV --> OR
    US --> NT

    %% Mensageria
    OR -.->|"pedido.criado"| MG
    PC -.->|"produto.atualizado"| MG
    PY -.->|"pagamento.confirmado"| MG
    SH -.->|"frete.atualizado"| MG
    MG -.-> NT
    MG -.-> IV
    MG -.-> OR

    %% Banco
    PC --- DB
    CT --- DB
    OR --- DB
    PY --- DB
    SH --- DB
    IV --- DB
    US --- DB
    NT --- DB
```

---

## Tabela de Servicos

| Servico | Responsabilidade | Stack Sugerida | Depende de |
|---------|-----------------|----------------|------------|
| **Product Catalog** | CRUD de produtos, categorias, SKUs, precos | NestJS / TypeScript (definido) | — |
| **Cart Service** | Carrinho ativo por cliente, validacao de estoque | Node / Go | Product Catalog, User |
| **Order Service** | Ciclo de vida do pedido, orquestracao dos demais servicos | Java / Go | Cart, Product, User, Payment, Shipping, Invoice |
| **Payment Service** | Processar pagamento, comunicar com gateway, emitir reembolso | Python / Node | Order, Notification |
| **Shipping Service** | Calcular frete, integrar com transportadoras, rastreio | Go / Python | Order |
| **Invoice Service** | Emitir NF-e, cancelar, carta de correcao | Python / FastAPI (definido) | Order |
| **User Service** | Clientes, enderecos, autenticacao, tokens JWT | Java / Node | Notification |
| **Notification Service** | Email transacional, SMS, push | Node / Python | — (consume da fila) |

---

## Fluxo de um Pedido (exemplo)

```mermaid
sequenceDiagram
    actor Client
    participant GW as API Gateway
    participant OR as Order Service
    participant PC as Product Catalog
    participant PY as Payment Service
    participant SH as Shipping Service
    participant IV as Invoice Service
    participant NT as Notification Service

    Client->>GW: POST /orders (itens, endereco)
    GW->>OR: repassa payload
    OR->>PC: valida SKUs e precos
    PC-->>OR: ok
    OR->>SH: calcula frete
    SH-->>OR: valor, prazo
    OR->>PY: processa pagamento
    PY-->>OR: confirmado
    OR->>IV: emite NF-e
    IV-->>OR: chave_acesso, protocolo
    OR-->>GW: 201 pedido criado
    GW-->>Client: pedido confirmado
    OR-)NT: email de confirmacao
```

---

## Decisao Arquitetural

### ADR-ECO-001 — Polyglot por servico

| Campo | Detalhe |
|-------|---------|
| **Status** | Aceita |
| **Data** | 2026-06-16 |
| **Contexto** | Projeto educacional para explorar diferentes linguagens e frameworks |
| **Decisao** | Cada microservico pode usar uma linguagem diferente. A comunicacao entre eles e via API REST (sincrona) e Message Broker (assincrona) |
| **Consequencias** | Curva de aprendizado maior, mas exposicao pratica a stacks variadas; exige contratos de API bem definidos entre servicos |
