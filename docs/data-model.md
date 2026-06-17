# Data Model — ecom-invoice-service

> Documento vivo do modelo de dados. Atualizado sempre que uma entidade for criada, alterada ou removida.
> **Ultima atualizacao:** 2026-06-16

---

## Indice

- [Visao Geral](#visao-geral)
- [Diagrama ER](#diagrama-er)
- [Entidades](#entidades)
- [Enums e Dominio de Valores](#enums-e-dominio-de-valores)
- [Indices e Performance](#indices-e-performance)
- [Classificacao de Privacidade](#classificacao-de-privacidade)
- [Decisoes de Modelagem](#decisoes-de-modelagem)

---

## Visao Geral

Duas entidades principais: `nota_fiscal` (raiz do agregado) e `item_da_nota` (itens de linha). O modelo armazena dados fiscais de NF-e brasileiras, com enderecos e impostos em formato JSON.

**Banco de dados:** PostgreSQL 15
**ORM / acesso:** SQLAlchemy 2.0
**Extensoes relevantes:** Nenhuma extensao especifica do PG utilizada (UUID gerado via Python `uuid4()`)

---

## Diagrama ER

```mermaid
erDiagram
    NOTA_FISCAL {
        uuid id PK
        varchar chave_acesso UK
        varchar status
        timestamptz data_emissao
        varchar protocolo_autorizacao
        varchar emitente_cnpj
        varchar destinatario_cnpj
        json emitente_endereco
        json destinatario_endereco
        json impostos_totais
    }

    ITEM_DA_NOTA {
        int id PK
        uuid nota_id FK
        varchar sku
        varchar descricao
        int quantidade
        float valor_unitario
        varchar cfop
        varchar ncm
        varchar cst
        json impostos
    }

    NOTA_FISCAL ||--o{ ITEM_DA_NOTA : "contem"
```

---

## Entidades

---

### NotaFiscal

> Entidade raiz do agregado. Representa uma Nota Fiscal Eletronica (NF-e) com seus dados de emitente, destinatario, status fiscal e protocolos SEFAZ.

**Tabela:** `nota_fiscal`
**Servico responsavel:** ecom-invoice-service

| Campo | Tipo SQL | Nullable | Default | Descricao |
|-------|----------|----------|---------|-----------|
| `id` | UUID | Nao | Gerado via `uuid4()` | Identificador unico da NF-e |
| `chave_acesso` | VARCHAR(44) | Sim | NULL | Chave de acesso de 44 caracteres (preenchida apos autorizacao SEFAZ) |
| `status` | VARCHAR(20) | Nao | `'EM_PROCESSAMENTO'` | Status fiscal da nota (ver enum StatusNota) |
| `data_emissao` | TIMESTAMP | Nao | `datetime.now(timezone.utc)` | Data/hora UTC da criacao |
| `protocolo_autorizacao` | VARCHAR(20) | Sim | NULL | Protocolo de autorizacao devolvido pela SEFAZ |
| `protocolo_cce` | VARCHAR(20) | Sim | NULL | Protocolo da Carta de Correcao Eletronica (BUG-01: ausente no model) |
| `emitente_cnpj` | VARCHAR(14) | Nao | — | CNPJ do emitente (14 digitos) |
| `destinatario_cnpj` | VARCHAR(14) | Nao | — | CNPJ do destinatario (14 digitos) |
| `emitente_endereco` | JSON | Nao | — | Endereco completo do emitente |
| `destinatario_endereco` | JSON | Nao | — | Endereco completo do destinatario |
| `impostos_totais` | JSON | Sim | NULL | Agregado de impostos (ICMS, IPI, PIS, COFINS) |

**Constraints:**
- `PRIMARY KEY (id)`
- `UNIQUE (chave_acesso)` — chave de acesso e unica por NF-e
- `CHECK (status IN ('EM_PROCESSAMENTO', 'AUTORIZADA', 'REJEITADA', 'CANCELADA'))` — dominio fechado de status

**Relacionamentos:**
- Uma `NotaFiscal` tem muitos `ItemDaNota` via `item_da_nota.nota_id`
- Cascade: `ALL, DELETE-ORPHAN` — remover a nota remove seus itens

---

### ItemDaNota

> Item de linha de uma NF-e. Cada item possui seus proprios impostos (ICMS, IPI, PIS, COFINS) e dados fiscais (CFOP, NCM, CST).

**Tabela:** `item_da_nota`
**Servico responsavel:** ecom-invoice-service

| Campo | Tipo SQL | Nullable | Default | Descricao |
|-------|----------|----------|---------|-----------|
| `id` | INTEGER | Nao | Auto-increment | Identificador unico do item |
| `nota_id` | UUID | Nao | — | FK para `nota_fiscal.id` |
| `sku` | VARCHAR(10) | Nao | — | Codigo do produto (3-10 chars alfanumericos maiusculos) |
| `descricao` | VARCHAR(255) | Nao | — | Descricao do produto |
| `quantidade` | INTEGER | Nao | — | Quantidade (maior que 0) |
| `valor_unitario` | FLOAT | Nao | — | Valor unitario (maior que 0.0) |
| `cfop` | VARCHAR(4) | Nao | — | CFOP de 4 digitos |
| `ncm` | VARCHAR(8) | Nao | — | NCM de 8 digitos |
| `cst` | VARCHAR(3) | Nao | — | CST de 3 digitos |
| `impostos` | JSON | Nao | — | Objeto com icms, ipi, pis, cofins |

**Constraints:**
- `PRIMARY KEY (id)`
- `FOREIGN KEY (nota_id) REFERENCES nota_fiscal(id) ON DELETE CASCADE`
- `CHECK (quantidade > 0)`
- `CHECK (valor_unitario > 0.0)`

**Relacionamentos:**
- Muitos `ItemDaNota` pertencem a uma `NotaFiscal` via `item_da_nota.nota_id`

---

## Enums e Dominio de Valores

### StatusNota

Usado em: `nota_fiscal.status`

| Valor | Significado |
|-------|-------------|
| `EM_PROCESSAMENTO` | Estado inicial — nota criada, aguardando processamento |
| `AUTORIZADA` | Nota autorizada pela SEFAZ — uso fiscal permitido |
| `REJEITADA` | Nota rejeitada pela SEFAZ — dados com problema |
| `CANCELADA` | Nota cancelada (dentro do prazo legal) |

### Value Objects (campos JSON)

Os enderecos sao armazenados como JSON com a seguinte estrutura:

| Campo | Tipo | Obrigatorio | Descricao |
|-------|------|-------------|-----------|
| `logradouro` | string | Sim | Nome da rua/avenida |
| `numero` | string | Sim | Numero do endereco |
| `municipio` | string | Sim | Nome do municipio |
| `uf` | string (2) | Sim | Sigla da UF (2 letras maiusculas) |
| `cep` | string (8) | Sim | CEP de 8 digitos |
| `complemento` | string | Nao | Complemento |
| `bairro` | string | Nao | Nome do bairro |

Os impostos sao armazenados como JSON com a seguinte estrutura:

| Campo | Tipo | Descricao |
|-------|------|-----------|
| `icms` | float | ICMS (Imposto sobre Circulacao de Mercadorias) |
| `ipi` | float | IPI (Imposto sobre Produtos Industrializados) |
| `pis` | float | PIS (Programa de Integracao Social) |
| `cofins` | float | COFINS (Contribuicao para Financiamento da Seguridade Social) |

---

## Indices e Performance

| Indice | Tabela | Campos | Tipo | Motivo |
|--------|--------|--------|------|--------|
| `ix_nota_fiscal_chave_acesso` | `nota_fiscal` | `chave_acesso` | UNIQUE | Busca por chave de acesso (endpoint GET e validacao de unicidade) |

---

## Classificacao de Privacidade

> Campos sensiveis nunca devem ser expostos via API publica ou retornados em listagens.

| Campo | Tabela | Classificacao | Justificativa |
|-------|--------|---------------|---------------|
| `emitente_cnpj` | `nota_fiscal` | Pessoal | CNPJ do emitente — dado fiscal, mas identifica pessoa juridica |
| `destinatario_cnpj` | `nota_fiscal` | Pessoal | CNPJ do destinatario — mesmo criterio |
| `emitente_endereco` | `nota_fiscal` | Pessoal | Endereco completo do emitente |
| `destinatario_endereco` | `nota_fiscal` | Pessoal | Endereco completo do destinatario |
| `impostos` | `item_da_nota` | Publico derivado | Valores fiscais — sem dado pessoal |

**Regras gerais:**
- Campos marcados como **Pessoal** so sao retornados ao proprio usuario autenticado
- Campos marcados como **Publico derivado** podem aparecer em respostas de API
- Projeto atual nao possui autenticacao implementada — todos os endpoints sao publicos (TODO)

---

## Decisoes de Modelagem

### ADR-DM-001 — Enderecos e impostos como JSON, nao normalizados

| Campo | Detalhe |
|-------|---------|
| **Status** | Aceita |
| **Data** | 2025-06-14 |
| **Contexto** | Endereco e impostos sao dados aninhados que sempre sao lidos/escritos junto com a entidade principal |
| **Decisao** | Armazenar como colunas JSON no PostgreSQL, sem normalizar em tabelas separadas |
| **Alternativas consideradas** | Tabelas normalizadas `endereco` e `imposto` com FK — descartado por complexidade sem ganho real de consulta |
| **Consequencias** | Consultas simplificadas, sem joins; impossibilidade de indexar campos internos do JSON individualmente |

### ADR-DM-002 — UUID gerado via Python, nao via PostgreSQL

| Campo | Detalhe |
|-------|---------|
| **Status** | Aceita |
| **Data** | 2025-06-14 |
| **Contexto** | Necessidade de identificar a entidade antes da persistencia para construir relacoes e eventos |
| **Decisao** | Gerar UUID via `uuid.uuid4()` no construtor da entidade, nao via `uuid_generate_v4()` no banco |
| **Alternativas consideradas** | PG uuid-ossp extension — descartado por portabilidade e necessidade do ID antes do INSERT |
| **Consequencias** | ID disponivel antes do commit; sem dependencia de extensao PG |
