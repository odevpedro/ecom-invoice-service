import os

os.environ.setdefault("DATABASE_URL", "sqlite://")
os.environ.setdefault("JWT_SECRET", "test-secret")

from typing import Dict, List, Optional

import jwt
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.middleware.auth import JWT_SECRET, JWT_ALGORITHM
from app.interfaces.controllers.invoice_controller import (
    get_cancel_use_case,
    get_correction_use_case,
    get_emit_use_case,
    get_repository,
)
from application.use_cases.cancel_invoice import CancelInvoiceUseCase
from application.use_cases.correct_invoice import CorrectionInvoiceUseCase
from application.use_cases.emit_invoice import EmitInvoiceUseCase
from core.entities.nota_fiscal import NotaFiscal
from core.services.ports.nota_fiscal_repository_port import NotaFiscalRepository
from infrastructure.adapters.cancelamento_nota_adapter import NotaFiscalCancelamentoAdapter
from infrastructure.adapters.carta_correcao_nota_adapter import NotaFiscalCorreccaoAdapter
from infrastructure.adapters.emissao_nota_adapter import NotaFiscalEmissaoAdapter
from infrastructure.external_services.sefaz_client import SefazClient
from infrastructure.external_services.signer import Signer


class InMemoryRepository(NotaFiscalRepository):
    def __init__(self):
        self._store: Dict[str, NotaFiscal] = {}

    def save(self, nota: NotaFiscal) -> None:
        self._store[nota.chave_acesso] = nota

    def get_by_chave(self, chave_acesso: str) -> Optional[NotaFiscal]:
        return self._store.get(chave_acesso)

    def list_all(self) -> List[NotaFiscal]:
        return list(self._store.values())


@pytest.fixture
def repo():
    return InMemoryRepository()


@pytest.fixture
def client(repo):
    app.dependency_overrides[get_emit_use_case] = lambda: EmitInvoiceUseCase(
        NotaFiscalEmissaoAdapter(SefazClient(), Signer()), repo
    )
    app.dependency_overrides[get_cancel_use_case] = lambda: CancelInvoiceUseCase(
        NotaFiscalCancelamentoAdapter(SefazClient(), Signer()), repo
    )
    app.dependency_overrides[get_correction_use_case] = lambda: CorrectionInvoiceUseCase(
        NotaFiscalCorreccaoAdapter(SefazClient()), repo
    )
    app.dependency_overrides[get_repository] = lambda: repo

    token = jwt.encode({"sub": "test-user"}, JWT_SECRET, algorithm=JWT_ALGORITHM)

    with TestClient(app) as c:
        c.headers.update({"Authorization": f"Bearer {token}"})
        yield c

    app.dependency_overrides.clear()


@pytest.fixture
def invoice_payload():
    return {
        "emitente_cnpj": "12345678000199",
        "destinatario_cnpj": "98765432000100",
        "emitente_endereco": {
            "logradouro": "Av. Exemplo",
            "numero": "1000",
            "municipio": "Cidade",
            "uf": "SP",
            "cep": "01001000",
            "complemento": "Sala 1",
            "bairro": "Centro",
        },
        "destinatario_endereco": {
            "logradouro": "Rua Teste",
            "numero": "200",
            "municipio": "Outra",
            "uf": "RJ",
            "cep": "20020000",
            "complemento": "",
            "bairro": "Bairro",
        },
        "itens": [
            {
                "sku": "ABC123",
                "descricao": "Produto Teste",
                "quantidade": 2,
                "valor_unitario": 50.0,
                "cfop": "5102",
                "ncm": "12345678",
                "cst": "102",
                "impostos": {"icms": 10.0, "ipi": 5.0, "pis": 0.0, "cofins": 0.0},
            }
        ],
    }
